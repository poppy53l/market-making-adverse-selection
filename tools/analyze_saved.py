"""Recompute saved-result analysis in an isolated evidence copy."""
from pathlib import Path
import os
import shutil
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
target = root/"scratch/analysis/research"
if target.exists():
    raise SystemExit("scratch/analysis exists; move it before another isolated analysis.")
shutil.copytree(root/"research", target, ignore=shutil.ignore_patterns("__pycache__"))
# Start derived outputs empty. The frozen renderer's timestamp-based archive
# names can collide on Windows when existing tables are replaced rapidly.
# Preserve copied inputs separately instead of changing frozen analysis code.
shutil.move(target/"results/phase7/tables", target.parent/"input-tables")
env = dict(os.environ, PYTHONPATH=str(target/"src"))
subprocess.run([sys.executable, "-m", "market_making.phase7_analysis"], cwd=target, env=env, check=True)
print("Recomputed tables in scratch/analysis/research/results/phase7/tables")
