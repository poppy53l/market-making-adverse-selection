"""Generate and validate the Phase 6 plan; does not execute final experiments."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import subprocess

import numpy as np

from market_making.config import MarketConfig
from market_making.controlled import calibrate_control
from market_making.execution import MandatoryExecution, ReservationValueExecution, SmoothExecution
from market_making.randomness import STREAM_NAMES
from market_making.simulation_config import SimulationConfig

SEEDS = {"quick": 610001, "full": 620001, "pilot": 630001,
         "evaluation": 640001, "integration": 650001, "bootstrap": 660001}
OLD_SEEDS = set(range(20261220, 20261228))
BASE = dict(alpha=.3, spread=".05", movement=".10", cost=".005",
            k_u=20, k_i=20, model="reservation", arm="C")
SPREADS = [f"{i/100:.2f}" for i in range(1,21)]
ALPHAS = [i/20 for i in range(21)]
SCENARIOS = [
    dict(name="reservation_below"), dict(name="reservation_threshold", spread=".10"),
    dict(name="negative_baseline", alpha=.7),
    dict(name="smooth_adverse", model="smooth", k_u=80, k_i=20, spread=".02"),
    dict(name="smooth_favorable", model="smooth", k_u=20, k_i=60),
    dict(name="smooth_equal", model="smooth", k_u=20, k_i=20),
]
MODELS = [dict(model="mandatory"), dict(model="reservation"),
          dict(model="smooth", k_u=80, k_i=20)]
SENSITIVITIES = (
    [dict(name=f"movement_{d}", movement=d) for d in (".05", ".10", ".20")]
    + [dict(name=f"cost_{c}", cost=c) for c in ("0", ".005", ".01")]
    + [dict(name=f"ku_{k}", k_u=k) for k in (5,10,20,40,80)]
    + [dict(name=f"smooth_{u}_{i}", model="smooth", k_u=u, k_i=i)
       for u,i in ((80,20),(20,20),(20,60))]
)


def execution(cell):
    source = (MandatoryExecution() if cell["model"] == "mandatory" else
              ReservationValueExecution(cell["k_u"]) if cell["model"] == "reservation" else
              SmoothExecution(cell["k_u"], cell["k_i"]))
    if cell["arm"] == "A":
        return MandatoryExecution()
    if cell["arm"] == "B":
        return calibrate_control(source, cell["alpha"], cell["spread"], cell["movement"])
    return source


def simulation_config(cell):
    return SimulationConfig(
        market=MarketConfig(initial_price=cell["reference"], movement=float(cell["movement"]),
                            informed_fraction=cell["alpha"]),
        half_spread=cell["spread"], cost=cell["cost"])


def make_plan(profile):
    if profile not in SEEDS or profile == "bootstrap":
        raise ValueError("unknown configuration profile")
    cells = []

    def add(experiment, group, r=2000, t=100, **changes):
        parameters = BASE | changes
        # A finite-horizon worst-case bound; no path rejection or resampling.
        reference = max(100., float(parameters["movement"])*t+1.)
        cells.append(parameters | dict(id=f"{experiment}-{len(cells):04d}", experiment=experiment,
                     group=group, replications=r, horizon=t, reference=reference,
                     engine="event_and_vectorized" if profile == "integration" else "vectorized"))

    if profile == "full":
        for alpha in ALPHAS:
            add("E1", 1, alpha=alpha, model="mandatory")
        for m, model in enumerate(MODELS[1:]+[dict(model="smooth",k_u=20,k_i=20),
                                             dict(model="smooth",k_u=20,k_i=60)]):
            for spread in (".02",".05",".09",".10",".12",".20"):
                add("E2", 10+m, spread=spread, **model)
        for j, scenario in enumerate(SCENARIOS):
            for arm in "ABC":
                add("E3", 20+j, r=4000, arm=arm, **scenario)
        for j, model in enumerate(MODELS[1:]):
            for alpha in (.1,.5,.9):
                for spread in (".03",".10",".18"):
                    add("E5", 30+j, alpha=alpha, spread=spread, **model)
        for t in (10,30,100,300,1000,3000):
            for arm in "ABC":
                add("E6", 40, r=9000, t=t, arm=arm)
        for j, scenario in enumerate(SENSITIVITIES):
            add("E7", 50+j, **scenario)
    elif profile in ("quick", "evaluation"):
        for j, model in enumerate(MODELS):
            for spread in SPREADS:
                add("E4", 70+j, r=2000 if profile == "quick" else 4000, spread=spread, **model)
    elif profile == "pilot":
        for t in (100,1000,3000):
            for arm in "ABC":
                add("P-risk", 80, r=200, t=t, arm=arm)
        for j, scenario in enumerate(SCENARIOS):
            for arm in "ABC":
                add("P-effects", 81+j, r=200, arm=arm, **scenario)
    else:
        for j, scenario in enumerate(SCENARIOS):
            for arm in "ABC":
                add("I", 90+j, r=3, t=30, arm=arm, **scenario)
        for alpha in (0.,1.):
            for arm in "ABC":
                add("I", 100+int(alpha), r=3, t=30, alpha=alpha, spread=".10", arm=arm)
    return {
        "protocol": "phase6-v1", "status": "frozen_for_review_not_authorized_for_phase7",
        "profile": profile, "seed": SEEDS[profile], "bootstrap_seed": SEEDS["bootstrap"],
        "rng": {"generator": "PCG64", "streams": list(STREAM_NAMES),
                "replication_address": "group * 100000 + replication_index",
                "coupling": "identical addresses within group, prefix tapes across horizons"},
        "statistics": {"primary": "net_markout_per_potential_arrival_currency",
                       "confidence": .95, "E3_family_size": 18, "bootstrap_draws": 2000,
                       "method": "docs/statistical-methodology.md"},
        "initial_inventory": 0, "initial_cash": "0", "tick": ".01", "accounting_unit": ".001",
        "output": f"results/phase7/{profile}",
        "analytic_plan": {
            "E1": {"alphas": ALPHAS, "model": "mandatory"},
            "E4_E5": {"alphas": ALPHAS, "spreads": SPREADS, "models": MODELS},
            "E7": {"spreads": SPREADS, "scenarios": SENSITIVITIES},
        },
        "cells": cells,
    }


def validate_plan(plan):
    profile = plan["profile"]
    if (profile not in SEEDS or profile == "bootstrap" or plan["seed"] != SEEDS[profile]
            or plan["seed"] in OLD_SEEDS or plan["bootstrap_seed"] != SEEDS["bootstrap"]
            or len(set(SEEDS.values())) != len(SEEDS)):
        raise ValueError("invalid or overlapping seed namespace")
    if (plan["rng"]["streams"] != list(STREAM_NAMES)
            or plan["rng"]["generator"] != "PCG64"
            or plan["rng"]["replication_address"] != "group * 100000 + replication_index"
            or plan["initial_inventory"] != 0 or plan["initial_cash"] != "0"
            or plan["tick"] != ".01" or plan["accounting_unit"] != ".001"):
        raise ValueError("unsupported stream or accounting specification")
    if (not plan["cells"] or len({c["id"] for c in plan["cells"]}) != len(plan["cells"])
            or plan["statistics"]["E3_family_size"] != 18
            or plan["statistics"]["confidence"] != .95):
        raise ValueError("invalid experiment identities or statistics")
    output = Path(plan["output"])
    if output.is_absolute() or ".." in output.parts or output.parts[:2] != ("results", "phase7"):
        raise ValueError("output must be inside results/phase7")
    groups = {}
    for cell in plan["cells"]:
        for key in ("replications","horizon","group"):
            if type(cell[key]) is not int or cell[key] < 1:
                raise ValueError("positive integer budget and group required")
        if cell["replications"] > 10000 or cell["horizon"] > 3000:
            raise ValueError("budget exceeds protocol cap")
        if cell["model"] not in ("mandatory","reservation","smooth") or cell["arm"] not in "ABC" or len(cell["arm"]) != 1:
            raise ValueError("unsupported model or arm")
        required_engine = "event_and_vectorized" if profile == "integration" else "vectorized"
        if cell["engine"] != required_engine:
            raise ValueError("incorrect engine")
        config = simulation_config(cell)
        config.check_int64_capacity(cell["horizon"])
        if cell["reference"]-cell["horizon"]*float(cell["movement"])-float(cell["spread"]) <= 0:
            raise ValueError("reference does not protect all finite-horizon paths")
        execution(cell)
        old = groups.setdefault(cell["group"], cell["replications"])
        if old != cell["replications"]:
            raise ValueError("paired group must have equal replication counts")
    return plan


def canonical_checksum(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",",":"),
                                     allow_nan=False).encode()).hexdigest()


def source_snapshot(root):
    root = Path(root)
    paths = []
    for directory in ("src","tests","docs","configs"):
        paths.extend(p for p in (root/directory).rglob("*")
                     if p.is_file() and "__pycache__" not in p.parts
                     and p.suffix in (".py",".md",".json",".toml",".txt"))
    paths.extend(p for p in (root/"README.md",root/"pyproject.toml") if p.exists())
    # Normalize text line endings, so the identifier is reproducible on Windows/Linux.
    checksums = {p.relative_to(root).as_posix(): hashlib.sha256(
        p.read_text(encoding="utf-8").replace("\r\n","\n").encode()).hexdigest()
        for p in sorted(paths)}
    return {"algorithm": "SHA256 UTF-8 LF-normalized text", "files": checksums,
            "identifier": canonical_checksum(checksums)}


def git_provenance(root):
    try:
        result = subprocess.run(["git","rev-parse","HEAD"], cwd=root, text=True, capture_output=True)
    except OSError as error:
        return {"commit": None, "status": "unavailable", "detail": str(error)}
    return {"commit": result.stdout.strip() if result.returncode == 0 else None,
            "status": "available" if result.returncode == 0 else "unavailable",
            "detail": result.stderr.strip() if result.returncode else ""}


def make_manifest(plan, root, snapshot):
    validate_plan(plan)
    runs = [c | {"seed": plan["seed"], "replication_start": c["group"]*100000,
                 "output": f'{plan["output"]}/{c["id"]}.npz',
                 "statistics": plan["statistics"]} for c in plan["cells"]]
    return {"protocol": plan["protocol"], "profile": plan["profile"], "kind": "prospective_not_executed",
            "configuration_checksum": canonical_checksum(plan), "source_snapshot": snapshot["identifier"],
            "software": {"python": platform.python_version(), "numpy": np.__version__,
                         "platform": platform.platform()},
            "git": git_provenance(root), "rng": plan["rng"], "runs": runs}


def validate_manifest(plan, manifest, snapshot):
    validate_plan(plan)
    if (manifest["configuration_checksum"] != canonical_checksum(plan)
            or manifest["source_snapshot"] != snapshot["identifier"]
            or snapshot["identifier"] != canonical_checksum(snapshot["files"])
            or manifest["rng"] != plan["rng"] or manifest["profile"] != plan["profile"]
            or len(manifest["runs"]) != len(plan["cells"])):
        raise ValueError("manifest checksum or scope mismatch")
    for cell, run in zip(plan["cells"], manifest["runs"]):
        if (any(run[k] != v for k,v in cell.items()) or run["seed"] != plan["seed"]
                or run["replication_start"] != cell["group"]*100000
                or run["output"] != f'{plan["output"]}/{cell["id"]}.npz'
                or run["statistics"] != plan["statistics"]):
            raise ValueError("manifest run differs from configuration")


def workload(plan):
    groups = {}
    for c in plan["cells"]:
        groups[c["group"]] = c["replications"]
    return {"arm_replications": sum(c["replications"] for c in plan["cells"]),
            "independent_tape_replications": sum(groups.values()),
            "arm_arrivals": sum(c["replications"]*c["horizon"] for c in plan["cells"]),
            "cells": len(plan["cells"]),
            "summary_storage_bytes_uncompressed": sum(c["replications"] for c in plan["cells"])*12*8}


def evidence_index(root):
    root = Path(root)
    files = sorted(p for p in (root/"results"/"metadata").glob("phase6-*")
                   if p.is_file())
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare","freeze","verify"))
    args = parser.parse_args()
    root = Path.cwd()
    if args.action == "prepare":
        (root/"configs").mkdir(exist_ok=True)
        for profile in SEEDS:
            if profile != "bootstrap":
                plan = validate_plan(make_plan(profile))
                (root/"configs"/f"phase6-{profile}.json").write_text(json.dumps(plan,indent=2)+"\n")
        return
    directory = root/"results"/"metadata"/"phase6-protocol"
    if args.action == "freeze" and directory.exists():
        raise ValueError("snapshot already exists; preserve it and document a versioned amendment")
    snapshot = source_snapshot(root)
    if args.action == "freeze":
        directory.mkdir(parents=True)
        (directory/"source-checksums.json").write_text(json.dumps(snapshot,indent=2)+"\n")
        (directory/"evidence-checksums.json").write_text(json.dumps(evidence_index(root),indent=2)+"\n")
        for path in sorted((root/"configs").glob("phase6-*.json")):
            plan = json.loads(path.read_text())
            manifest = make_manifest(plan,root,snapshot)
            validate_manifest(plan,manifest,snapshot)
            (directory/f'{plan["profile"]}-manifest.json').write_text(json.dumps(manifest,indent=2)+"\n")
        (directory/"freeze.json").write_text(json.dumps({
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "status": "frozen_for_user_review; Phase7 requires approval",
            "source_snapshot": snapshot["identifier"]},indent=2)+"\n")
    else:
        saved = json.loads((directory/"source-checksums.json").read_text())
        if saved != snapshot:
            raise ValueError("source changed after freeze; amendment required")
        if json.loads((directory/"evidence-checksums.json").read_text()) != evidence_index(root):
            raise ValueError("planning evidence changed after freeze")
        for path in sorted((root/"configs").glob("phase6-*.json")):
            plan = json.loads(path.read_text())
            manifest = json.loads((directory/f'{plan["profile"]}-manifest.json').read_text())
            validate_manifest(plan,manifest,snapshot)
    print(json.dumps({"snapshot": snapshot["identifier"], "action": args.action}))


if __name__ == "__main__":
    main()
