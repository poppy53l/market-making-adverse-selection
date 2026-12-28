"""Checkpointed execution of the unchanged Phase 6 experiment configurations."""

import argparse
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import time
import traceback
import zipfile

import numpy as np
import psutil

from market_making.monte_carlo import run_vectorized
from market_making.randomness import RandomStreams
from market_making.research_protocol import (
    canonical_checksum, execution, simulation_config, validate_plan, validate_manifest,
)
from market_making.simulation import run_event_driven

TITLE = ("Market Making Under Adverse Selection: Disentangling Execution "
         "Volume, Information Asymmetry and Inventory Risk")
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/"results/phase7"
PARENT = "30de0240832daf35f30f37c74912c3fa3520dbac1197b1301894bc3374a5d690"
COLUMNS = ["replication_id","markout_units","wealth_units","inventory","fills",
           "informed_fills","informed_arrivals","drawdown_units","time_rms_inventory",
           "max_inventory","cost_units"]


def now():
    return datetime.now(timezone.utc).isoformat()


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def replace_file(temporary,path):
    """Bounded backoff for transient Windows/OneDrive sharing violations."""
    for attempt in range(12):
        try:
            os.replace(temporary,path)
            return
        except PermissionError:
            if attempt == 11:
                raise
            time.sleep(min(.05*2**attempt,2.))


def atomic_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    temporary = path.with_suffix(path.suffix+".tmp")
    temporary.write_text(json.dumps(value,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    replace_file(temporary,path)


def atomic_array(path, data, identity):
    path = Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    temporary = path.with_suffix(".tmp")
    with temporary.open("wb") as file:
        np.savez_compressed(file,data=data,identity=np.array(identity))
    replace_file(temporary,path)


def verify_parent(root=ROOT):
    folder = root/"results/metadata/phase6-protocol"
    snapshot = read_json(folder/"source-checksums.json")
    if snapshot["identifier"] != PARENT or canonical_checksum(snapshot["files"]) != PARENT:
        raise ValueError("unexpected parent snapshot")
    for path,digest in snapshot["files"].items():
        content = (root/path).read_text(encoding="utf-8").replace("\r\n","\n").encode()
        if hashlib.sha256(content).hexdigest() != digest:
            raise ValueError(f"frozen parent modified: {path}")
    for path,digest in read_json(folder/"evidence-checksums.json").items():
        if sha(root/path) != digest:
            raise ValueError(f"frozen evidence modified: {path}")
    for profile in ("quick","full","evaluation","pilot","integration"):
        plan = read_json(root/f"configs/phase6-{profile}.json")
        validate_manifest(plan,read_json(folder/f"{profile}-manifest.json"),snapshot)
    return snapshot


def load_plan(profile):
    plan = read_json(ROOT/f"configs/phase6-{profile}.json")
    validate_plan(plan)
    return plan


def implementation():
    parent = verify_parent()
    files = {p:d for p,d in parent["files"].items() if p.startswith("src/")}
    path = "src/market_making/phase7_runner.py"
    files[path] = hashlib.sha256((ROOT/path).read_text(encoding="utf-8").replace("\r\n","\n").encode()).hexdigest()
    return {"role":"execution_dependency_snapshot","parent":PARENT,"files":files,
            "identifier":canonical_checksum(files)}


def initialize():
    snapshot = implementation()
    target = OUT/"metadata/execution-snapshot.json"
    if target.exists():
        if read_json(target) != snapshot:
            raise ValueError("execution implementation changed; preserve and version affected results")
    else:
        atomic_json(target,snapshot)
        with zipfile.ZipFile(OUT/"metadata/phase7-execution-source.zip","w",zipfile.ZIP_DEFLATED) as archive:
            for path in snapshot["files"]:
                archive.writestr(path,(ROOT/path).read_text(encoding="utf-8").replace("\r\n","\n"))
        atomic_json(OUT/"metadata/environment.json",{
            "title":TITLE,"created":now(),"python":platform.python_version(),
            "packages":{name:importlib.metadata.version(name) for name in ("numpy","matplotlib","psutil","pytest")},
            "os":platform.platform(),"processor":platform.processor(),"logical_cpus":psutil.cpu_count(),
            "physical_cpus":psutil.cpu_count(logical=False),"system_memory_bytes":psutil.virtual_memory().total,
            "git_commit":None,"git_status":"unavailable; verified Phase6 checksum provenance",
            "columns":COLUMNS,"parent_protocol":PARENT,"execution_snapshot":snapshot["identifier"]})
    return snapshot["identifier"]


def identity(plan,cell,snapshot):
    return canonical_checksum({"config":canonical_checksum(plan),"cell":cell,"implementation":snapshot})


def observations(plan,cell,start,stop,*,integration=False):
    config, model = simulation_config(cell), execution(cell)
    data = np.empty((stop-start,len(COLUMNS)))
    for j,r in enumerate(range(start,stop)):
        address = cell["group"]*100000+r
        tape = RandomStreams.from_seed(plan["seed"],address).draw(cell["horizon"])
        result = run_vectorized(config,tape,execution=model,detailed=integration)
        if integration:
            actual = run_event_driven(config,tape,execution=model,detailed=True)
            if result.summary != actual.summary or result.research != actual.research:
                raise AssertionError("independent engine discrepancy")
            for key in actual.trace:
                np.testing.assert_array_equal(result.trace[key],actual.trace[key],err_msg=key)
        s = result.summary
        data[j] = [address,s["markout"],s["pnl"],s["terminal_inventory"],s["volume"],
                   result.research["informed_executions"],result.research["informed_arrivals"],
                   s["max_drawdown"],s["time_rms_inventory"],s["max_absolute_inventory"],s["cost"]]
    return data


def checked_array(path,token,start,stop,group):
    with np.load(path,allow_pickle=False) as archive:
        if str(archive["identity"]) != token:
            raise ValueError("incompatible array identity")
        data = archive["data"]
    if (data.shape != (stop-start,len(COLUMNS)) or not np.isfinite(data).all()
            or not np.array_equal(data[:,0],group*100000+np.arange(start,stop))):
        raise ValueError("missing, duplicated or misaligned replication identifiers")
    return data


def run_cell(plan,cell,snapshot,*,batch=250,out=OUT,stop_after_batches=None):
    """Atomic prefix checkpoint; orphan chunks are recomputed, never double-counted."""
    if type(batch) is not int or batch < 1:
        raise ValueError("positive batch required")
    token = identity(plan,cell,snapshot)
    folder = out/"checkpoints"/plan["profile"]/cell["id"]
    checkpoint = folder/"checkpoint.json"
    final = out/plan["profile"]/f'{cell["id"]}.npz'
    state = read_json(checkpoint) if checkpoint.exists() else {
        "identity":token,"cell":cell,"profile":plan["profile"],"config_checksum":canonical_checksum(plan),
        "snapshot":snapshot,"seed":plan["seed"],"start":now(),"completed":0,"chunks":[],
        "compute_seconds":0.,"peak_rss_bytes":0,"status":"running"}
    if state["identity"] != token:
        raise ValueError("checkpoint belongs to incompatible configuration/implementation")
    expected = 0
    for chunk in state["chunks"]:
        path = folder/chunk["file"]
        if chunk["start"] != expected or sha(path) != chunk["sha256"]:
            raise ValueError("checkpoint integrity failure")
        checked_array(path,token,chunk["start"],chunk["stop"],cell["group"])
        expected = chunk["stop"]
    if expected != state["completed"] or expected > cell["replications"]:
        raise ValueError("incomplete checkpoint prefix")
    if state["status"] == "complete":
        if sha(final) != state["output_sha256"]:
            raise ValueError("final output integrity failure")
        checked_array(final,token,0,cell["replications"],cell["group"])
        return state
    process = psutil.Process()
    batches = 0
    for start in range(expected,cell["replications"],batch):
        stop = min(start+batch,cell["replications"])
        began = time.perf_counter()
        data = observations(plan,cell,start,stop,integration=plan["profile"] == "integration")
        elapsed = time.perf_counter()-began
        name = f"{start:06d}-{stop:06d}.npz"
        atomic_array(folder/name,data,token)
        rss = process.memory_info()
        state["chunks"].append({"start":start,"stop":stop,"file":name,"sha256":sha(folder/name)})
        state.update(completed=stop,compute_seconds=state["compute_seconds"]+elapsed,
                     peak_rss_bytes=max(state["peak_rss_bytes"],getattr(rss,"peak_wset",rss.rss)),
                     memory_method="Windows process peak working set" if hasattr(rss,"peak_wset") else "RSS sampled at batch boundaries")
        atomic_json(checkpoint,state)
        batches += 1
        if stop_after_batches is not None and batches >= stop_after_batches:
            return state
    merged = np.concatenate([checked_array(folder/c["file"],token,c["start"],c["stop"],cell["group"])
                             for c in state["chunks"]])
    atomic_array(final,merged,token)
    state.update(status="complete",finish=now(),output=str(final.relative_to(out)),output_sha256=sha(final),
                 arrivals=cell["replications"]*cell["horizon"])
    atomic_json(checkpoint,state)
    return state


def load_cell(profile,cell,out=OUT):
    state = read_json(out/"checkpoints"/profile/cell["id"]/"checkpoint.json")
    path = out/profile/f'{cell["id"]}.npz'
    if (state["status"] != "complete" or state["completed"] != cell["replications"]
            or state["cell"] != cell or sha(path) != state["output_sha256"]):
        raise ValueError("incomplete or corrupt cell")
    return checked_array(path,state["identity"],0,cell["replications"],cell["group"])


def freeze_selection(out=OUT):
    plan = load_plan("quick")
    records = []
    for group in sorted({c["group"] for c in plan["cells"]}):
        cells = sorted([c for c in plan["cells"] if c["group"] == group],key=lambda c:float(c["spread"]))
        # Integer markout sums give exact sample ties; all horizons and R are equal.
        scores = [int(load_cell("quick",c,out)[:,1].sum()) for c in cells]
        selected = cells[scores.index(max(scores))]
        records.append({"group":group,"model":selected["model"],"spread":selected["spread"],
                        "development_cell":selected["id"],"integer_score":max(scores),
                        "development_outputs":{c["id"]:sha(out/"quick"/f'{c["id"]}.npz') for c in cells}})
    value = {"parent":PARENT,"development_configuration":canonical_checksum(plan),
             "rule":"maximum integer total markout, smallest executable spread on ties","choices":records}
    path = out/"metadata/frozen-selection.json"
    if path.exists():
        existing = read_json(path)
        if existing["selection"] != value or existing["checksum"] != canonical_checksum(value):
            raise ValueError("frozen development selection changed")
        return existing
    # Evaluation cannot precede the selection artifact.
    if (out/"evaluation").exists():
        raise ValueError("evaluation outputs exist before selection freeze")
    result = {"timestamp":now(),"selection":value,"checksum":canonical_checksum(value)}
    atomic_json(path,result)
    return result


def run_suite(experiment="all",batch=250):
    snapshot = initialize()
    started = now()
    profiles = ("quick","full","evaluation") if experiment == "all" else (
        ("quick","evaluation") if experiment == "E4" else ("integration",) if experiment == "integration" else ("full",))
    selected_cells = []
    for profile in profiles:
        if profile == "evaluation":
            freeze_selection()
        plan = load_plan(profile)
        cells = [c for c in plan["cells"] if experiment in ("all","integration") or c["experiment"] == experiment]
        for n,cell in enumerate(cells,1):
            result = run_cell(plan,cell,snapshot,batch=batch)
            selected_cells.append(result)
            print(f"{profile} {n}/{len(cells)} {cell['id']} complete R={result['completed']} "
                  f"compute={result['compute_seconds']:.2f}s",flush=True)
        if profile == "quick":
            freeze_selection()
    atomic_json(OUT/"metadata"/f"execution-{experiment}.json",{
        "start":started,"finish":now(),"status":"complete","snapshot":snapshot,
        "cells":len(selected_cells),"arm_arrivals":sum(c["arrivals"] for c in selected_cells),
        "arm_replications":sum(c["completed"] for c in selected_cells),
        "compute_seconds":sum(c["compute_seconds"] for c in selected_cells),
        "peak_rss_bytes":max(c["peak_rss_bytes"] for c in selected_cells),
        "includes_previously_completed_cells":True})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("experiment",choices=("all","E1","E2","E3","E4","E5","E6","E7","integration","verify","quick"))
    parser.add_argument("--batch",type=int,default=250)
    args = parser.parse_args()
    try:
        if args.experiment == "verify":
            snapshot = initialize()
            count = arrivals = 0
            for profile in ("quick","full","evaluation"):
                plan = load_plan(profile)
                for cell in plan["cells"]:
                    data = load_cell(profile,cell)
                    state = read_json(OUT/"checkpoints"/profile/cell["id"]/"checkpoint.json")
                    if state["identity"] != identity(plan,cell,snapshot):
                        raise ValueError("implementation/configuration mismatch")
                    count += 1
                    arrivals += len(data)*cell["horizon"]
            freeze_selection()
            if count != 233 or arrivals != 178480000:
                raise ValueError("frozen workload mismatch")
            print(f"Verified {count} cells, {arrivals} arm-arrivals.")
        elif args.experiment in ("quick","integration"):
            run_suite("integration",args.batch)
        else:
            run_suite(args.experiment,args.batch)
    except Exception:
        atomic_json(OUT/"metadata"/f"failure-{time.time_ns()}.json",
                    {"timestamp":now(),"command":vars(args),"traceback":traceback.format_exc()})
        raise


if __name__ == "__main__":
    main()
