"""Build deterministic source/review ZIPs; --seal explicitly refreshes manifests."""
from pathlib import Path
import argparse
import hashlib
import io
import json
import re
import zipfile
import tomllib
from publication_io import require, verify_manifest, write_json, write_text

ROOT = Path(__file__).resolve().parents[1]
VERSION = tomllib.loads((ROOT/"pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
FROZEN_EGG = {p for p in json.loads((ROOT/"research/results/metadata/phase6-protocol/source-checksums.json").read_text(encoding="utf-8"))["files"] if ".egg-info/" in p}
FROZEN_ARCHIVES = {
    "research/results/phase7/metadata/"+name for name in
    ("phase7-execution-source.zip", "phase7-complete-source.zip",
     "phase6-verification-evidence.zip", "phase6-parent-source.zip")
}
PATTERNS = [
    rb"(?i)[a-z]:[\\/]+Users[\\/]+",
    rb"(?i)[a-z]%3a[/\\]+Users[/\\]+",
    rb"/(?:home|Users)/[A-Za-z0-9_-]+/",
    rb"(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})",
    rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",
]


def included(p, output):
    rel = p.relative_to(ROOT)
    if not p.is_file() or p.is_symlink() or p.resolve().is_relative_to(output.resolve()):
        return False
    if any(x in (".git", ".venv", "__pycache__", ".pytest_cache", ".ruff_cache",
                 "scratch", "dist", "build", "rendered") or x.startswith(".venv") for x in rel.parts):
        return False
    if any(x.endswith(".egg-info") for x in rel.parts):
        return rel.as_posix().removeprefix("research/") in FROZEN_EGG
    if p.suffix.lower() in (".zip", ".gz", ".tar", ".7z", ".whl") and rel.as_posix() not in FROZEN_ARCHIVES:
        return False
    if p.name == "package-checksums.json":
        return False
    if rel.parts[0] == "report" and p.suffix in (".aux", ".bbl", ".blg", ".log", ".out", ".toc"):
        return False
    return rel.as_posix() not in ("report/main.pdf", "qa/publication-manifest.json")


def scan(name, data, findings):
    if name.endswith((".zip", ".npz")):
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            require(z.testzip() is None, f"Corrupt archive: {name}")
            for entry in z.infolist():
                if not entry.is_dir():
                    scan(name+"!"+entry.filename, z.read(entry), findings)
    elif name == "LICENSE" or name.endswith((".md", ".json", ".txt", ".py", ".toml", ".cfg", ".cff", ".tex", ".bib", ".yml", ".yaml", ".svg")):
        for pattern in PATTERNS:
            if re.search(pattern, data):
                findings.append({"file": name, "category": "credential-or-machine-path pattern"})


def write_archive(target, files):
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in sorted(files, key=lambda p: p.relative_to(ROOT).as_posix()):
            info = zipfile.ZipInfo("market-making-adverse-selection/"+p.relative_to(ROOT).as_posix(),
                                   date_time=(2026, 12, 28, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, p.read_bytes(), compresslevel=9)
    with zipfile.ZipFile(target) as z:
        require(z.testzip() is None, "Archive integrity check failed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="dist")
    parser.add_argument("--seal", action="store_true")
    args = parser.parse_args()
    output = Path(args.output).resolve()
    require(not ROOT.resolve().is_relative_to(output), "Output cannot be the source root or its ancestor")
    output.mkdir(parents=True, exist_ok=True)
    files = sorted((p for p in ROOT.rglob("*") if included(p, output)),
                   key=lambda p: p.relative_to(ROOT).as_posix())
    findings = []
    for p in files:
        scan(p.relative_to(ROOT).as_posix(), p.read_bytes(), findings)
    require(not findings, findings)
    qa = ROOT/"qa"
    if args.seal:
        write_json(qa/"privacy-scan.json", {"status": "passed", "files_scanned": len(files),
                   "nested_archives_scanned": True, "findings": findings,
                   "scope": "Credential signatures and personal machine paths; contextual review separately recorded."})
        write_text(qa/"repository-tree.txt", "\n".join(p.relative_to(ROOT).as_posix() for p in files)+"\n")
        write_json(qa/"publication-manifest.json", {
            "version": VERSION, "release_status": "stable release",
            "files": {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}})
    manifest = verify_manifest(ROOT)
    require(set(manifest["files"]) == {p.relative_to(ROOT).as_posix() for p in files},
            "Distribution member set changed; review and reseal explicitly")
    files.append(qa/"publication-manifest.json")
    records = []
    for name, review in ((f"market-making-adverse-selection-v{VERSION}.zip", False), (f"review-package-v{VERSION}.zip", True)):
        target = output/name
        selected = [p for p in files if not review or p.relative_to(ROOT).parts[0] in ("report", "docs", "qa", "tools", "tests", "third-party")
                    or p.name in ("README.md", "CITATION.cff", "CHANGELOG.md", "LICENSE", "LICENSE-RESEARCH.md", "THIRD-PARTY-NOTICES.md")
                    or "research/results/phase7/tables/" in p.as_posix()
                    or p.relative_to(ROOT).as_posix() == ".github/workflows/tests.yml"]
        write_archive(target, selected)
        records.append({"file": name, "bytes": target.stat().st_size, "entries": len(selected),
                        "sha256": hashlib.sha256(target.read_bytes()).hexdigest(), "integrity": "passed"})
    write_json(output/"package-checksums.json", records)
    print(json.dumps(records, indent=2))


if __name__ == "__main__":
    main()
