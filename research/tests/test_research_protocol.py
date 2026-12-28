"""Counterfactual economics, independent laws, inference and protocol integrity."""

from copy import deepcopy
from decimal import Decimal, localcontext
from fractions import Fraction
from itertools import product
from collections import defaultdict

import numpy as np
import pytest

from market_making.controlled import calibrate_control, decomposition, paired_markout_variance
from market_making.execution import MatchedVolumeExecution, ReservationValueExecution, SmoothExecution
from market_making.execution_analytical import derivatives, horizon_moments, predict, probabilities
from market_making.execution_enumeration import enumerate_optional
from market_making.monte_carlo import run_vectorized
from market_making.phase6_pilot import execute_limited
from market_making.randomness import PrimitiveEvent, RandomStreams
from market_making.research_protocol import (
    SEEDS, canonical_checksum, make_manifest, make_plan, source_snapshot, validate_manifest, validate_plan,
)
from market_making.research_statistics import (
    bootstrap_paired_curves, break_even_grid, conditional_statistics, mean_interval,
    paired, variance_difference, variance_interval, wilson,
)
from market_making.simulation import run_event_driven
from market_making.simulation_config import SimulationConfig


def test_requested_example_high_precision_and_exact_share_algebra():
    with localcontext() as context:
        context.prec = 60
        result = decomposition(".30",".05",".10",".005",
                               *probabilities(ReservationValueExecution(20),".05",".10"))
        for key, value in (("volume",-.0066372658677),("selection",-.0132745317354),
                           ("total",-.0199117976031)):
            assert float(result[key]) == pytest.approx(value,abs=1e-12)
        assert result["A"].per_arrival == Decimal(".015")
        assert float(result["B"].per_arrival) == pytest.approx(.0083627341323)
        assert float(result["C"].per_arrival) == pytest.approx(-.0049117976031)
        assert abs(2*result["volume"]-result["selection"]) < Decimal("1e-58")
        assert abs(result["volume"]+result["selection"]-result["total"]) < Decimal("1e-58")


@pytest.mark.parametrize("alpha,d,u,i", [
    (".3",".1",".4",".4"),("0",".1",".2",".9"),("1",".1",".2",".9"),
    (".3",".1","1","1"),(".3","0",".2",".9"),(".3",".1","0","0"),
    (".3",".1",".2",".9"),(".3",".1",".9",".2"),(".9",".1",".2",".9"),
])
def test_boundary_attributions(alpha,d,u,i):
    with localcontext() as context:
        context.prec = 60
        x = decomposition(alpha,".05",d,".005",u,i)
        assert abs(x["B"].per_arrival-x["A"].per_arrival-x["volume"]) < Decimal("1e-55")
        assert abs(x["C"].per_arrival-x["B"].per_arrival-x["selection"]) < Decimal("1e-55")
        assert abs(x["volume"]+x["selection"]-x["total"]) < Decimal("1e-55")
        if x["A"].per_arrival < 0:
            assert x["volume"] >= 0
        if x["C"].fill == 0:
            assert x["C"].beta is None and x["selection"] == 0
        for T in (1,10,3000):
            B, C = [horizon_moments(x[k],d,T) for k in ("B","C")]
            assert B["inventory_variance"] == C["inventory_variance"]
            assert abs(C["wealth_variance"]-B["wealth_variance"]
                       -T*x["wealth_variance_difference_per_step"]) < Decimal("1e-50")


def test_inventory_law_and_wealth_difference_independent_exact_enumeration():
    # Independent joint primitive enumeration including shared uniforms.
    laws = {"B":defaultdict(Fraction),"C":defaultdict(Fraction)}
    differences = []
    increments = []
    for informed, direction, private, uniform in product(
            (False,True),(-1,1),(-1,1),(Fraction(1,8),Fraction(3,8),Fraction(5,8),Fraction(7,8))):
        sign = direction if informed else private
        fb = uniform < Fraction(1,2)
        fc = uniform < (Fraction(3,4) if informed else Fraction(1,4))
        for name,filled in (("B",fb),("C",fc)):
            laws[name][-sign*filled] += Fraction(1,32)
        increments.append((-sign*fb,-sign*fc))
        differences.append((fc-fb)*Fraction(45-sign*direction*100,1000))
    assert laws["B"] == laws["C"] == {-1:Fraction(1,4),0:Fraction(1,2),1:Fraction(1,4)}
    terminal = [defaultdict(Fraction),defaultdict(Fraction)]
    for first,second in product(increments,repeat=2):
        for arm in (0,1):
            terminal[arm][first[arm]+second[arm]] += Fraction(1,1024)
    assert terminal[0] == terminal[1] == {
        -2:Fraction(1,16),-1:Fraction(1,4),0:Fraction(3,8),1:Fraction(1,4),2:Fraction(1,16)}
    mean = sum(differences)/32
    variance = sum((x-mean)**2 for x in differences)/32
    analytical = paired_markout_variance(".5",".1",(".05",".005",".25",".75"),
                                        (".05",".005",".5",".5"))
    assert float(analytical) == pytest.approx(float(variance))
    B = enumerate_optional(Fraction(1,2),Fraction(1,2),Fraction(1,2),50,100,5,3)
    C = enumerate_optional(Fraction(1,2),Fraction(1,4),Fraction(3,4),50,100,5,3)
    x = decomposition(".5",".05",".1",".005",".25",".75")
    assert B["moments"]["inventory"] == C["moments"]["inventory"]
    difference = C["moments"]["wealth"]["variance"]-B["moments"]["wealth"]["variance"]
    assert float(difference)/1e6 == pytest.approx(float(3*x["wealth_variance_difference_per_step"]))


def test_control_tape_replay_independence_and_no_forced_counts(monkeypatch):
    config = SimulationConfig()
    control = calibrate_control(ReservationValueExecution(),".3",".05",".1")
    tape = (PrimitiveEvent(1,.1,-1,.7), PrimitiveEvent(-1,.9,1,.4))
    a = run_event_driven(config,tape,detailed=True,execution=control)
    monkeypatch.setattr(MatchedVolumeExecution,"log_probabilities",
                        lambda *args: (_ for _ in ()).throw(AssertionError("not independent")))
    b = run_vectorized(config,tape,detailed=True,execution=control)
    assert a.summary == b.summary
    for key in a.trace:
        np.testing.assert_array_equal(a.trace[key],b.trace[key])
    selective = run_vectorized(config,tape,detailed=True,execution=ReservationValueExecution())
    assert not np.array_equal(b.trace["filled"],selective.trace["filled"])
    # A single informed potential arrival fills selectively, declines in the control.
    assert run_vectorized(config,tape[:1],execution=control).summary["volume"] == 0
    assert run_vectorized(config,tape[:1],execution=ReservationValueExecution()).summary["volume"] == 1


def test_control_zero_full_tiny_and_stale_calibration():
    for probability in ("0","1","1e-1000"):
        model = MatchedVolumeExecution(Decimal(probability),Decimal(".05"),Decimal(".1"))
        assert model.willing(True,.05,.1,0) == (probability != "0")
        assert model.willing(False,.05,.1,.99) == (probability == "1")
        assert predict(model,.3,.05,.1,.005).fill == Decimal(probability)
    model = calibrate_control(SmoothExecution(80,20),.3,.05,.1)
    with pytest.raises(ValueError):
        model.log_probabilities(.06,.1)
    with pytest.raises(ValueError):
        run_vectorized(SimulationConfig(half_spread=".06"),(),execution=model)
    with pytest.raises(ValueError):
        derivatives(model,.3,.05,.1,.005)
    for probability in (-1,2,True,float("nan")):
        with pytest.raises(ValueError):
            MatchedVolumeExecution(probability,.05,.1)


def test_paired_statistics_use_covariance_and_alignment():
    ids = [12,13,14,15]
    x = np.array([1.,2.,4.,8.])
    result = paired(ids,x,ids,x+3)
    assert result["estimate"] == -3 and result["se"] == 0
    assert result["CRN_variance_ratio"] == 0
    assert paired(ids,x,ids,-x)["CRN_variance_ratio"] == pytest.approx(2)
    with pytest.raises(ValueError):
        paired(ids,x,ids[::-1],x)
    with pytest.raises(ValueError):
        paired([1,1,2,3],x,[1,1,2,3],x)
    assert variance_difference(ids,x,ids,x+3)["estimate"] == 0
    assert variance_interval(x)["estimate"] == pytest.approx(np.var(x,ddof=1))
    assert mean_interval(x,family=18)["half_width"] > mean_interval(x)["half_width"]


def test_sparse_counts_precision_and_undefined_policy():
    kwargs = dict(horizon=100,expected_fill=.01,spread=.05,cost=.005,movement=.1)
    empty = conditional_statistics([0,0],[0,0],[0,0],**kwargs)
    assert empty["h"] is None and empty["beta_status"] == "undefined"
    sparse = conditional_statistics([5,5],[2,3],[-.075,-.275],**kwargs)
    assert sparse["beta"] == .5 and sparse["h"] == pytest.approx(-.035)
    assert sparse["beta_status"] == sparse["h_status"] == "inconclusive"
    assert sparse["beta_interval"] is not None
    dense = conditional_statistics([100]*1000,[30]*1000,[1.5]*1000,**kwargs)
    assert dense["beta_status"] == dense["h_status"] == "adequate"
    assert wilson(0,10)[1] > 0 and wilson(10,10)[0] < 1
    with pytest.raises(ValueError):
        conditional_statistics([0,0],[1,0],[0,0],**kwargs)


def test_break_even_classification_and_paired_bootstrap():
    x = break_even_grid([.01,.02,.1,.2],[-1,1,-1,0],[1,1,1,0],discontinuities=[.1])
    assert [r["kind"] for r in x] == [
        "sign_change_bracket","discontinuity_bracket","zero_volume_boundary"]
    assert break_even_grid([.01],[0],[1])[0]["kind"] == "exact_grid_zero"
    assert break_even_grid([.01],[1],[1])[0]["kind"] == "no_grid_root_or_bracket"
    curve = np.array([[1,4],[2,5],[8,11]])
    a = bootstrap_paired_curves(curve,seed=SEEDS["bootstrap"],draws=30)
    np.testing.assert_allclose(a[:,1]-a[:,0],3)
    np.testing.assert_array_equal(a,bootstrap_paired_curves(curve,seed=SEEDS["bootstrap"],draws=30))


def test_configuration_manifest_checksum_and_seed_separation(tmp_path):
    for profile in ("quick","full","pilot","evaluation","integration"):
        validate_plan(make_plan(profile))
    seeds = [make_plan(p)["seed"] for p in ("quick","full","pilot","evaluation","integration")]
    assert len(set(seeds)) == 5
    plan = make_plan("integration")
    snapshot = source_snapshot(tmp_path)
    manifest = make_manifest(plan,tmp_path,snapshot)
    validate_manifest(plan,manifest,snapshot)
    changed = deepcopy(manifest)
    changed["runs"][0]["seed"] += 1
    with pytest.raises(ValueError):
        validate_manifest(plan,changed,snapshot)
    for key,value in (("seed",20261227),("output","../bad")):
        changed = deepcopy(plan)
        changed[key] = value
        with pytest.raises(ValueError):
            validate_plan(changed)
    changed = deepcopy(plan)
    changed["cells"][0]["reference"] = 1
    with pytest.raises(ValueError):
        validate_plan(changed)
    with pytest.raises(ValueError):
        execute_limited(make_plan("full"))
    (tmp_path/"README.md").write_text("a\n")
    before = source_snapshot(tmp_path)
    (tmp_path/"README.md").write_bytes(b"a\r\n")
    assert before == source_snapshot(tmp_path)
    assert canonical_checksum(plan) == canonical_checksum(deepcopy(plan))
    tape = RandomStreams.from_seed(seeds[0],10).draw(10)
    assert tape == RandomStreams.from_seed(seeds[0],10).draw(10)
    assert tape != RandomStreams.from_seed(seeds[1],10).draw(10)
