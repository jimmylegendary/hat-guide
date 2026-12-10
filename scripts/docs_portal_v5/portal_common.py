"""Shared helpers for the HAT Guide portal tools.

Every tool in this directory is read-only towards the pinned HAT repositories:
blobs are read with ``git --no-optional-locks show <commit>:<path>`` and never
through a checkout, worktree or index operation.
"""
import sys

sys.dont_write_bytecode = True

import hashlib
import json
import os
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[1]


def repos_root(value=None):
    """Directory holding the sibling HAT repositories (derived, never hard-coded)."""
    if value:
        return Path(value).expanduser().resolve()
    env = os.environ.get("HAT_REPOS_ROOT")
    return Path(env).expanduser().resolve() if env else REPO_ROOT.parent


def ensure_veridraft():
    """Make the sibling Veridraft checkout importable without installing it."""
    try:
        import veridraft  # noqa: F401
        return
    except ImportError:
        pass
    candidate = Path(os.environ.get("VERIDRAFT_ROOT") or REPO_ROOT.parent / "veridraft")
    if not (candidate / "veridraft" / "__init__.py").is_file():
        raise SystemExit("veridraft is not importable; set VERIDRAFT_ROOT")
    sys.path.insert(0, str(candidate))


def git(repo, *args, text=False):
    return subprocess.check_output(["git", "-C", str(repo), "--no-optional-locks", *args], text=text)


def git_blob(repo, commit, path):
    """Return (bytes, blob_oid) for ``commit:path`` using read-only plumbing."""
    data = git(repo, "show", f"{commit}:{path}")
    oid = git(repo, "rev-parse", "--verify", f"{commit}:{path}", text=True).strip()
    header = f"blob {len(data)}\0".encode()
    if hashlib.sha1(header + data).hexdigest() != oid:
        raise ValueError(f"blob identity mismatch: {path}")
    return data, oid


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def provenance(repo_name, commit, oid, data):
    """Version-free provenance record: exactly repo, commit, blob_oid and sha256."""
    return {"repo": repo_name, "commit": commit, "blob_oid": oid, "sha256": sha256(data)}


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_text(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def dump_json(value, indent=1):
    return json.dumps(value, ensure_ascii=False, indent=indent, sort_keys=False) + "\n"
