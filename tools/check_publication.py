"""Run lightweight publication checks and record actual results."""
from pathlib import Path
import ast
import hashlib
import importlib.metadata
import json
import os
import platform
import re
import subprocess
import sys
import time
import zipfile
import yaml
from publication_io import require, write_json, write_text

ROOT = Path(__file__).resolve().parents[1]

def main():
    qa = ROOT/"scratch/check-publication"
    qa.mkdir(parents=True, exist_ok=True)
    checks = []
    commands = [
        ("tests",["-m","pytest","-q"]),
        ("demo",["tools/reproduce.py","demo"]),
        ("verify",["tools/reproduce.py","verify"]),
        ("integration",["tools/reproduce.py","integration"]),
        ("claims",["tools/claims.py"]),
        ("analytical-revision",["tools/revision_analysis.py","--check"]),
        ("reading-editions",["tools/verify_reading_editions.py"]),
        ("claims-optimized",["-O","tools/claims.py"]),
        ("verify-optimized",["-O","tools/reproduce.py","verify"]),
        ("verify-repeated",["tools/reproduce.py","verify"]),
        ("citation",["-c","from cffconvert import Citation; Citation(open('CITATION.cff', encoding='utf-8').read()).validate()"]),
    ]
    for label,cmd in commands:
        start = time.perf_counter()
        p = subprocess.run([sys.executable,*cmd],cwd=ROOT,text=True,encoding="utf-8",errors="replace",capture_output=True)
        output = p.stdout+p.stderr
        # Redact locations in any diagnostics without hiding the failure.
        for value in (str(ROOT),ROOT.as_posix(),str(Path(sys.executable).parent)):
            output = output.replace(value,"<local-path>")
        write_text(qa/f"{label}.txt", output)
        checks.append({"check":label,"command":"python "+" ".join(cmd),
                       "status":"passed" if p.returncode==0 else "failed",
                       "returncode":p.returncode,"elapsed_seconds":round(time.perf_counter()-start,3)})
        print(label,checks[-1]["status"],flush=True)
    source_files = list((ROOT/"research/src").rglob("*.py"))+list((ROOT/"src").rglob("*.py"))+list((ROOT/"tools").glob("*.py"))
    imports = set()
    for p in source_files:
        tree = ast.parse(p.read_text(encoding="utf-8"),filename=p.relative_to(ROOT).as_posix())
        for node in ast.walk(tree):
            if isinstance(node,ast.Import):
                imports.update(n.name.split(".")[0] for n in node.names)
            elif isinstance(node,ast.ImportFrom) and node.module:
                imports.add(node.module.split(".")[0])
    workflow = yaml.load((ROOT/".github/workflows/tests.yml").read_text(),Loader=yaml.BaseLoader)
    require(set(workflow["on"])=={"push","pull_request"}, "Workflow triggers")
    require(workflow["permissions"]=={"contents":"read"}, "Workflow permissions")
    require(set(workflow["jobs"]["tests"]["strategy"]["matrix"]["os"])=={"ubuntu-latest","windows-latest","macos-latest"}, "Workflow matrix")
    broken = []
    for p in [ROOT/"README.md",*list((ROOT/"docs").rglob("*.md"))]:
        for link in re.findall(r"\]\(([^)]+)\)",p.read_text(encoding="utf-8")):
            if "://" not in link and not link.startswith("#"):
                if not (p.parent/link.split("#")[0]).exists():
                    broken.append({"file":p.relative_to(ROOT).as_posix(),"link":link})
    checks.extend([{"check":"workflow structural YAML validation","status":"passed",
                    "scope":"Parse triggers, permissions and OS matrix; no remote workflow execution"},
                   {"check":"publication documentation links","status":"failed" if broken else "passed","broken":broken},
                   {"check":"Python AST parsing","status":"passed","files":len(source_files),"imports":sorted(imports)}])
    result = {"platform":platform.platform(),"python":platform.python_version(),
              "packages":{n:importlib.metadata.version(n) for n in ("numpy","matplotlib","psutil","pytest","pymupdf","cffconvert")},
              "checks":checks,"full_experiments_rerun":False,"remote_CI":"pending"}
    write_json(qa/"checks.json", result)
    require(all(c["status"]=="passed" for c in checks), "One or more checks failed; inspect scratch/check-publication/checks.json")

if __name__=="__main__":
    main()
