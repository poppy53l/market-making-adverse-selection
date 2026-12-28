"""Verify completed outputs, snapshot the reporting implementation and package review evidence."""

import hashlib
import importlib.metadata
from pathlib import Path
import zipfile

from market_making.phase7_runner import (
    ROOT, OUT, PARENT, initialize, verify_parent, read_json, atomic_json, sha, now,
    load_plan, load_cell, freeze_selection,
)
from market_making.research_protocol import source_snapshot, canonical_checksum


def main():
    execution_snapshot = initialize()
    verify_parent()
    frozen = freeze_selection()
    statistical = read_json(OUT/"metadata/statistical-summary.json")
    if statistical["status"]!="complete" or statistical["arm_arrivals"]!=178480000:
        raise ValueError("research suite incomplete")
    for profile in ("quick","full","evaluation"):
        for cell in load_plan(profile)["cells"]:
            load_cell(profile,cell)
    figure_manifest = read_json(OUT/"metadata/figures.json")
    if len(figure_manifest["files"])!=30:
        raise ValueError("missing figure formats")
    for file,digest in figure_manifest["files"].items():
        if sha(OUT/"figures"/file)!=digest:
            raise ValueError("figure integrity failure")
    packages = sorted(f"{d.metadata['Name']}=={d.version}" for d in importlib.metadata.distributions())
    (OUT/"metadata/requirements-environment.txt").write_text("\n".join(packages)+"\n",encoding="utf-8")
    snapshot = source_snapshot(ROOT)
    atomic_json(OUT/"metadata/phase7-reporting-snapshot.json",snapshot|{"parent":PARENT,
        "execution_snapshot":execution_snapshot,"role":"complete reporting and test implementation"})
    archive = OUT/"metadata/phase7-complete-source.zip"
    with zipfile.ZipFile(archive,"w",zipfile.ZIP_DEFLATED) as z:
        for path in snapshot["files"]:
            z.writestr(path,(ROOT/path).read_text(encoding="utf-8").replace("\r\n","\n"))
    with zipfile.ZipFile(OUT/"metadata/phase6-verification-evidence.zip","w",zipfile.ZIP_DEFLATED) as z:
        parent_dir = ROOT/"results/metadata/phase6-protocol"
        for path in parent_dir.iterdir():
            if path.is_file():
                z.write(path,path.relative_to(ROOT).as_posix())
        for path in read_json(parent_dir/"evidence-checksums.json"):
            z.write(ROOT/path,path)
    all_files = [p for p in OUT.rglob("*") if p.is_file() and p.suffix not in (".tmp",)
                 and p.name not in ("output-checksums.json","phase7-review-package.zip","review-package.json")]
    checksums = {p.relative_to(OUT).as_posix():sha(p) for p in sorted(all_files)}
    manifest = {"parent":PARENT,"execution_snapshot":execution_snapshot,
                "reporting_snapshot":snapshot["identifier"],"selection_checksum":frozen["checksum"],
                "files":checksums,"identifier":canonical_checksum(checksums),"verified":now(),
                "persistent_output_bytes":sum(p.stat().st_size for p in all_files)}
    atomic_json(OUT/"metadata/output-checksums.json",manifest)
    review = OUT/"phase7-review-package.zip"
    with zipfile.ZipFile(review,"w",zipfile.ZIP_DEFLATED) as z:
        for folder in ("figures","tables","metadata","validation"):
            for path in sorted((OUT/folder).rglob("*")):
                if path.is_file() and path.name!="review-package.json":
                    z.write(path,path.relative_to(OUT).as_posix())
        for name in ("phase7-results.md","phase7-execution.md","phase7-amendments.md"):
            z.write(ROOT/"docs"/name,"docs/"+name)
        for path in (ROOT/"configs").glob("phase6-*.json"):
            z.write(path,"configs/"+path.name)
    atomic_json(OUT/"metadata/review-package.json",{
        "file":review.name,"bytes":review.stat().st_size,"sha256":sha(review),
        "excludes":"virtual environments, caches, event traces, duplicated raw checkpoints",
        "source_and_protocol_archives_included":True,"generated":now()})
    print(f"Verified outputs {manifest['identifier']}; review package {review.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
