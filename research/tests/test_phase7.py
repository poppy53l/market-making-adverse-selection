"""Phase 7 checkpoints, exact replay, selection isolation and result integrity."""

from copy import deepcopy
from pathlib import Path

import numpy as np
import pytest

from market_making import phase7_runner as runner
from market_making.phase7_analysis import metric, roots, bootstrap_roots, summarize, serial


def small_plan():
    plan = runner.load_plan("integration")
    cell = deepcopy(plan["cells"][0])
    cell["replications"] = 7
    return plan,cell


def test_parent_and_authoritative_matrix():
    assert runner.verify_parent()["identifier"] == runner.PARENT
    plans = [runner.load_plan(p) for p in ("quick","full","evaluation")]
    assert sum(len(p["cells"]) for p in plans) == 233
    assert sum(c["replications"]*c["horizon"] for p in plans for c in p["cells"]) == 178480000
    assert len({p["seed"] for p in plans}) == 3


def test_checkpoint_interruption_batch_independence_and_integrity(tmp_path):
    plan,cell = small_plan()
    paused = runner.run_cell(plan,cell,"test",batch=2,out=tmp_path,stop_after_batches=1)
    assert paused["completed"] == 2 and paused["status"] == "running"
    resumed = runner.run_cell(plan,cell,"test",batch=3,out=tmp_path)
    assert resumed["completed"] == 7 and resumed["status"] == "complete"
    data = runner.load_cell("integration",cell,tmp_path)
    np.testing.assert_array_equal(data,runner.observations(plan,cell,0,7,integration=True))
    repeated = runner.run_cell(plan,cell,"test",batch=1,out=tmp_path)
    assert repeated == resumed
    with pytest.raises(ValueError):
        runner.run_cell(plan,cell,"changed-implementation",out=tmp_path)
    output = tmp_path/"integration"/f'{cell["id"]}.npz'
    output.write_bytes(output.read_bytes()+b"corruption")
    with pytest.raises(ValueError):
        runner.load_cell("integration",cell,tmp_path)


def test_replication_ids_cannot_be_duplicated(tmp_path):
    data = np.zeros((2,len(runner.COLUMNS)))
    path = tmp_path/"bad.npz"
    runner.atomic_array(path,data,"token")
    with pytest.raises(ValueError):
        runner.checked_array(path,"token",0,2,1)
    with pytest.raises(ValueError):
        runner.checked_array(path,"different",0,2,1)


def test_selection_freeze_requires_completed_development(tmp_path):
    with pytest.raises(FileNotFoundError):
        runner.freeze_selection(tmp_path)


def test_transient_replace_retries_without_changing_content(tmp_path,monkeypatch):
    original = runner.os.replace
    calls = []
    def transient(source,target):
        calls.append(1)
        if len(calls)<3:
            raise PermissionError("sharing violation")
        original(source,target)
    monkeypatch.setattr(runner.os,"replace",transient)
    monkeypatch.setattr(runner.time,"sleep",lambda delay:None)
    runner.atomic_json(tmp_path/"record.json",{"value":3})
    assert runner.read_json(tmp_path/"record.json")=={"value":3} and len(calls)==3


def test_selection_tie_rule_and_evaluation_isolation(tmp_path,monkeypatch):
    plan = runner.load_plan("quick")
    plan["cells"] = [c for c in plan["cells"] if c["group"] == 70][:3]
    monkeypatch.setattr(runner,"load_plan",lambda profile:plan)
    monkeypatch.setattr(runner,"load_cell",lambda *args:np.zeros((2,len(runner.COLUMNS))))
    for cell in plan["cells"]:
        path = tmp_path/"quick"/f'{cell["id"]}.npz'
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(b"fixture")
    frozen = runner.freeze_selection(tmp_path)
    assert frozen["selection"]["choices"][0]["spread"] == ".01" or frozen["selection"]["choices"][0]["spread"] == "0.01"
    assert runner.freeze_selection(tmp_path) == frozen
    path = tmp_path/"quick"/f'{plan["cells"][0]["id"]}.npz'
    path.write_bytes(b"modified")
    with pytest.raises(ValueError):
        runner.freeze_selection(tmp_path)


def test_break_even_bootstrap_retains_discontinuity_and_no_root():
    curve = np.array([[-1.,1.],[-1.,1.],[-1.,1.]])
    jump = bootstrap_roots("jump",[.09,.1],curve,[1,1],123,threshold=.1)
    assert jump["topology_counts"]=={"discontinuity_bracket":2000}
    assert jump["root_percentile_interval"] is None
    absent = bootstrap_roots("absent",[.1,.2],abs(curve),[1,1],123)
    assert absent["topology_counts"]=={"no_root":2000}
    affine = bootstrap_roots("affine",[.4,.5],curve,[1,1],123,interpolate=True)
    np.testing.assert_allclose(affine["root_percentile_interval"],[.45,.45])
    assert roots([.1,.2],[-1,0],[1,0])==[]


def test_primary_statistical_serialization_and_precision():
    result = metric([.01,.02,.03],".02")
    assert result["empirical_estimate"]==pytest.approx(.02)
    assert result["theory_in_interval"] and result["precision_status"]=="missed"
    assert metric([0,0],None)["theoretical_value"] is None


def test_full_aggregation_handles_structural_zero_execution():
    import json
    plan = runner.load_plan("integration")
    cell = next(c for c in plan["cells"] if c["alpha"]==1 and c["arm"]=="C")
    data = runner.observations(plan,cell,0,cell["replications"],integration=True)
    row = summarize("integration",cell,data)
    assert row["total_executions"]==0
    assert row["conditional"]["beta"] is None and row["conditional"]["h"] is None
    assert row["conditional"]["h_status"]=="undefined"
    assert row["empirical_estimate"]==0 and row["loss_probability"]==0
    assert json.loads(json.dumps(row,default=serial,allow_nan=False))["conditional"]["h"] is None


def test_figure_helpers_use_saved_data_and_preserve_threshold(tmp_path):
    import matplotlib.pyplot as plt
    from market_making.phase7_figures import table, segmented, save, style
    runner.atomic_json(tmp_path/"tables"/"fixture.json",[{"x":1}])
    assert table("fixture",tmp_path)==[{"x":1}]
    style()
    fig,ax = plt.subplots(layout="constrained")
    segmented(ax,[.09,.1,.11],[1,0,0],"reservation",label="theory")
    assert len(ax.lines)==2
    assert list(ax.lines[0].get_xdata())==[.09]
    assert ax.get_legend_handles_labels()[1]==["theory"]
    save(fig,1,"Test export",tmp_path)
    assert {p.suffix for p in (tmp_path/"figures").iterdir()}=={".png",".pdf",".svg"}
