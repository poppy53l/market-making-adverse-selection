"""Compile the report with a separately installed Tectonic executable."""
import argparse
from pathlib import Path
import shutil
import subprocess

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--tectonic", default="tectonic")
args = parser.parse_args()
subprocess.run([args.tectonic, "--keep-logs", "--keep-intermediates", "main.tex"],
               cwd=root/"report", check=True)
shutil.copy2(root/"report/main.pdf", root/"report/market-making-adverse-selection.pdf")
print("Built report/market-making-adverse-selection.pdf")
