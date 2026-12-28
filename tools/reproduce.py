"""Reproduce the preserved research from an editable source installation.

Fresh execution writes to scratch and leaves the published evidence intact.
The numerical implementation and random-address mapping are unchanged.
"""
import argparse
import hashlib
import json
from pathlib import Path
from publication_io import require, verify_manifest

ROOT = Path(__file__).resolve().parents[1]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=["demo", "verify", "integration", "quick", "full",
                                        "E1", "E2", "E3", "E4", "E5", "E6", "E7"])
    args = parser.parse_args()
    from market_making import phase7_runner as r
    if r.ROOT.resolve() != (ROOT / "research").resolve():
        raise RuntimeError('Install this extracted project with pip install -e ".[research,dev]"')
    if args.task == "verify":
        verify_manifest(ROOT)
        r.initialize()
        count = reps = arrivals = 0
        addresses = set()
        groups = set()
        for profile in ("quick", "full", "evaluation"):
            plan = r.load_plan(profile)
            for cell in plan["cells"]:
                data = r.load_cell(profile, cell)
                state = r.read_json(r.OUT/"checkpoints"/profile/cell["id"]/"checkpoint.json")
                require(state["identity"] == r.identity(plan, cell, r.implementation()["identifier"]),
                        f"Checkpoint identity mismatch: {profile}/{cell['id']}")
                count += 1
                reps += len(data)
                arrivals += len(data)*cell["horizon"]
                addresses.update((plan["seed"], int(x)) for x in data[:, 0])
                groups.add((plan["seed"], cell["group"]))
        r.freeze_selection()
        require((count, reps, arrivals, len(addresses), len(groups)) == (233, 748000, 178480000, 93000, 34),
                "Frozen workload mismatch")
        verify_manifest(ROOT)
        print("Verified 233 cells; 748000 arm replications; 178480000 arm-arrivals; 93000 addresses; 34 groups.")
    elif args.task == "demo":
        plan = r.load_plan("integration")
        cell = plan["cells"][0]
        data = r.observations(plan, cell, 0, 3, integration=True)
        print(json.dumps({"paths": len(data), "horizon": cell["horizon"],
                          "mean_markout_accounting_units": float(data[:,1].mean()),
                          "engine_trace_agreement": True}, indent=2))
    else:
        out = ROOT/"scratch"/args.task
        out.mkdir(parents=True, exist_ok=True)
        snapshot = r.initialize()
        profiles = ("quick", "full", "evaluation") if args.task == "full" else (
            ("quick", "evaluation") if args.task == "E4" else
            ("integration",) if args.task == "integration" else
            ("quick",) if args.task == "quick" else ("full",))
        for profile in profiles:
            if profile == "evaluation":
                r.freeze_selection(out)
            plan = r.load_plan(profile)
            cells = [c for c in plan["cells"] if not args.task.startswith("E") or c["experiment"] == args.task]
            for cell in cells:
                r.run_cell(plan, cell, snapshot, batch=500, out=out)
            if profile == "quick":
                r.freeze_selection(out)
            print(f"{profile}: completed {len(cells)} cells in scratch/{args.task}")

if __name__ == "__main__":
    main()
