"""Stable publication bytes and verification that also runs under python -O."""
import hashlib
import json
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def json_bytes(value):
    return (json.dumps(value, indent=2, ensure_ascii=True, allow_nan=False,
                       sort_keys=True) + "\n").encode("utf-8")


def write_json(path, value):
    Path(path).write_bytes(json_bytes(value))


def write_text(path, value):
    Path(path).write_bytes(value.replace("\r\n", "\n").encode("utf-8"))


def verify_manifest(root):
    root = Path(root).resolve()
    path = root/"qa/publication-manifest.json"
    require(path.is_file(), "Missing required publication manifest")
    manifest = json.loads(path.read_text(encoding="utf-8"))
    for name, digest in manifest["files"].items():
        target = (root/name).resolve()
        require(target.is_relative_to(root), f"Unsafe manifest member: {name}")
        require(target.is_file(), f"Missing publication evidence: {name}")
        require(hashlib.sha256(target.read_bytes()).hexdigest() == digest,
                f"Publication evidence modified: {name}")
    return manifest
