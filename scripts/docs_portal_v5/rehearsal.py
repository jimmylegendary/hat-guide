"""Assemble a sealed rehearsal repository from the synthetic seven shards.

Creates ``WORKDIR/rehearsal-repo`` (a throw-away Git repository) with the
synthetic shards, the committed canonical bundle, the 60 built pages, fixture
drawings and widget, a version-free ``examples/kernel_costs.py``, ``.nojekyll``
and an absolute-mode ``guide-spec.json``. Absolute repository paths point at
``WORKDIR/core-repos/<name>`` aliases of the pinned repositories so the spec
carries no host home path; Veridraft resolves the aliases and reads the pinned
blobs with ``git show``.

    rehearsal.py --workdir DIR [--repos-root DIR] [--force]
"""
import sys

sys.dont_write_bytecode = True

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess

import build_portal
from fixtures_synthetic import synthetic_shards, write_fixture_assets
from portal_manifest import PINS
from portal_common import REPO_ROOT, dump_json, repos_root

BUNDLE = REPO_ROOT / "data" / "canonical-v5-bundle.json"


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), "-c", "commit.gpgsign=false", *args], text=True).strip()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--workdir", required=True, type=Path)
    parser.add_argument("--repos-root")
    parser.add_argument("--bundle", type=Path, default=BUNDLE)
    parser.add_argument("--force", action="store_true", help="replace an earlier rehearsal repository")
    args = parser.parse_args(argv)
    workdir = args.workdir.resolve()
    repo = workdir / "rehearsal-repo"
    if repo.exists():
        if not (args.force and (repo / ".git").is_dir() and (repo / "guide-spec.json").is_file()):
            raise SystemExit("rehearsal repository exists; pass --force to replace it")
        shutil.rmtree(repo)
    aliases = workdir / "core-repos"
    aliases.mkdir(parents=True, exist_ok=True)
    root = repos_root(args.repos_root)
    for name in PINS:
        link = aliases / name
        if link.is_symlink() or link.exists():
            link.unlink()
        os.symlink(root / name, link)
    shards_dir = repo / "shards"
    shards_dir.mkdir(parents=True)
    for shard_id, shard in synthetic_shards().items():
        (shards_dir / f"{shard_id}.json").write_text(dump_json(shard), encoding="utf-8")
    (repo / "data").mkdir()
    shutil.copyfile(args.bundle, repo / "data" / "canonical-v5-bundle.json")
    site = repo / "docs"
    fixtures = write_fixture_assets(site)
    build_portal.main(["--shards-dir", str(shards_dir), "--out-dir", str(site), "--spec-out", str(repo / "guide-spec.json"),
                   "--repo-map-mode", "absolute", "--repos-root", str(aliases),
                   "--bundle", str(repo / "data" / "canonical-v5-bundle.json")])
    git(repo, "init", "-q", "-b", "main")
    git(repo, "add", "-A")
    git(repo, "-c", "user.name=HAT Guide rehearsal", "-c", "user.email=rehearsal@localhost", "commit", "-q",
        "-m", "Synthetic seven-shard rehearsal of the two-track portal")
    files = git(repo, "ls-files").splitlines()
    print(json.dumps({"rehearsal_repo": str(repo), "head": git(repo, "rev-parse", "HEAD"), "tracked_files": len(files),
                      "html_pages": sum(f.endswith(".html") and not f.startswith("docs/assets/") for f in files),
                      "fixtures": fixtures, "core_repo_aliases": sorted(PINS)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
