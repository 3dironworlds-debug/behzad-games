"""Distribution helpers independent of Qt."""
import hashlib, json, os, sys
from pathlib import Path

def executable_dir():
    return Path(sys.executable).resolve().parent if getattr(sys,'frozen',False) else Path(__file__).resolve().parents[2]

def portable_data_dir(base=None):
    base=Path(base) if base is not None else executable_dir()
    return base/'data' if (base/'portable.mode').is_file() else None

def resource_manifest(root):
    root=Path(root)
    return {p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(root.rglob('*')) if p.is_file()}

def verify_manifest(root, manifest):
    actual=resource_manifest(root)
    return sorted(k for k in set(actual)|set(manifest) if actual.get(k)!=manifest.get(k))
