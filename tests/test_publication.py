"""Regression protection for publication, not changes to scientific methods."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import zipfile

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"tools"))
from publication_io import json_bytes, verify_manifest, write_json

spec = importlib.util.spec_from_file_location("publication_package", ROOT/"tools/package.py")
package = importlib.util.module_from_spec(spec)
spec.loader.exec_module(package)


def test_serialization_exact_utf8_lf():
    assert json_bytes({"z": "Politécnica\r\n", "a": 1}) == b'{\n  "a": 1,\n  "z": "Polit\\u00e9cnica\\r\\n"\n}\n'
    assert json_bytes({"b": 2, "a": 1}) == json_bytes({"a": 1, "b": 2})


def test_serialization_rejects_nonfinite():
    with pytest.raises(ValueError):
        json_bytes({"value": float("nan")})


@pytest.mark.parametrize("optimized", [False, True])
@pytest.mark.parametrize("defect", ["changed", "missing", "no-manifest", "traversal"])
def test_mandatory_verification_fails_in_all_modes(tmp_path, optimized, defect):
    import hashlib
    (tmp_path/"qa").mkdir()
    (tmp_path/"evidence.txt").write_bytes(b"frozen\n")
    write_json(tmp_path/"qa/publication-manifest.json", {
        "files": {"evidence.txt": hashlib.sha256(b"frozen\n").hexdigest()}})
    if defect == "changed":
        (tmp_path/"evidence.txt").write_bytes(b"changed\n")
    elif defect == "missing":
        (tmp_path/"evidence.txt").unlink()
    elif defect == "no-manifest":
        (tmp_path/"qa/publication-manifest.json").unlink()
    else:
        write_json(tmp_path/"qa/publication-manifest.json", {"files": {"../outside": "0"*64}})
    env = dict(os.environ, PYTHONPATH=str(ROOT/"tools"))
    result = subprocess.run([sys.executable, *(["-O"] if optimized else []), "-c",
                             "from publication_io import verify_manifest; import sys; verify_manifest(sys.argv[1])",
                             str(tmp_path)], env=env, capture_output=True, text=True)
    assert result.returncode != 0
    assert "ValueError" in result.stderr


def test_package_excludes_custom_nested_output_and_old_archives(tmp_path, monkeypatch):
    monkeypatch.setattr(package, "ROOT", tmp_path)
    output = tmp_path/"arbitrary-output"
    output.mkdir()
    old = output/"old.zip"
    old.write_bytes(b"old")
    unrelated = tmp_path/"old-release.zip"
    unrelated.write_bytes(b"old")
    keep = tmp_path/"README.md"
    keep.write_bytes(b"readme\n")
    assert not package.included(old, output)
    assert not package.included(unrelated, output)
    assert package.included(keep, output)


def test_repeated_packaging_is_byte_identical(tmp_path, monkeypatch):
    monkeypatch.setattr(package, "ROOT", tmp_path)
    (tmp_path/"qa").mkdir()
    for name in ("privacy-scan.json", "repository-tree.txt", "publication-manifest.json"):
        (tmp_path/"qa"/name).write_bytes(b"{}\n")
    (tmp_path/"README.md").write_bytes(b"example\n")
    out = tmp_path/"custom"/"packages"
    monkeypatch.setattr(sys, "argv", ["package.py", "--output", str(out), "--seal"])
    package.main()
    first = {p.name: p.read_bytes() for p in out.iterdir()}
    # Incidental timestamps and repeated sealing must not affect archive bytes.
    os.utime(tmp_path/"README.md", (1000000000, 1000000000))
    package.main()
    assert first == {p.name: p.read_bytes() for p in out.iterdir()}
    with zipfile.ZipFile(out/f"market-making-adverse-selection-v{package.VERSION}.zip") as archive:
        assert not any("custom/" in n for n in archive.namelist())
    verify_manifest(tmp_path)


def test_frozen_evidence_is_present_and_git_tracked():
    names = ["research/"+name for name in package.FROZEN_EGG]
    assert len(names) == 4
    assert all((ROOT/name).is_file() for name in names)
    if (ROOT/".git").exists():
        tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode().split("\0")
        assert set(names).issubset(tracked)
        manifest = json.loads((ROOT/"qa/publication-manifest.json").read_text(encoding="utf-8"))
        assert set(manifest["files"]).issubset(tracked)


def test_verification_entrypoints_have_no_assert_statements():
    import ast
    for name in ("publication_io.py", "reproduce.py", "claims.py", "package.py"):
        tree = ast.parse((ROOT/"tools"/name).read_text(encoding="utf-8"))
        assert not any(isinstance(n, ast.Assert) for n in ast.walk(tree)), name
