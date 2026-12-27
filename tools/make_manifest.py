#!/usr/bin/env python3
"""Regenerate MANIFEST.sha256 for the #8237 Lighthouse Vigil benchmark package.

Covers every regular file in the package except MANIFEST.sha256 itself and build
junk (__pycache__/, .pytest_cache/, node_modules/, .git/, *.pyc, *.pyo, .DS_Store,
Thumbs.db). package-report.json and logs/ ARE covered, so the intended order is:

    1. python verifier/run_verifier.py ... (final reports + evidence)
    2. python verifier/check_discrimination.py (discrimination report)
    3. python tools/check_package.py            (writes package-report.json)
    4. python tools/make_manifest.py            (writes MANIFEST.sha256)
    5. python tools/check_package.py --no-write (prints 4/4 parts present + manifest: ok)

Line format: "<sha256>  <posix-relative-path>\\n", sorted by relative path.

Usage (from anywhere):
    python tools/make_manifest.py            # write MANIFEST.sha256
    python tools/make_manifest.py --check    # verify existing MANIFEST.sha256, exit 1 on mismatch
"""
from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST_NAME = "MANIFEST.sha256"
EXCLUDED_DIRS = {"node_modules", "__pycache__", ".pytest_cache", ".git", ".venv", "venv"}
EXCLUDED_FILES = {MANIFEST_NAME, ".DS_Store", "Thumbs.db"}
EXCLUDED_SUFFIXES = {".pyc", ".pyo"}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def is_excluded(rel: Path) -> bool:
    if any(part in EXCLUDED_DIRS for part in rel.parts[:-1]):
        return True
    if rel.name in EXCLUDED_FILES or rel.suffix in EXCLUDED_SUFFIXES:
        return True
    return False


def package_files():
    out = []
    for p in ROOT.rglob("*"):
        if not p.is_file():
            continue
        rel = p.relative_to(ROOT)
        if is_excluded(rel):
            continue
        out.append(rel)
    out.sort(key=lambda r: r.as_posix())
    return out


def build_lines():
    return [f"{sha256_file(ROOT / rel)}  {rel.as_posix()}" for rel in package_files()]


def main(argv=None):
    ap = argparse.ArgumentParser(description="Generate or check MANIFEST.sha256")
    ap.add_argument("--check", action="store_true", help="verify MANIFEST.sha256 instead of writing it")
    args = ap.parse_args(argv)
    mp = ROOT / MANIFEST_NAME
    if args.check:
        if not mp.is_file():
            print("manifest: MISSING")
            return 1
        expected = build_lines()
        actual = [ln for ln in mp.read_text(encoding="utf-8").splitlines() if ln.strip()]
        if expected == actual:
            print(f"manifest: ok ({len(expected)} files)")
            return 0
        missing = [x for x in expected if x not in set(actual)]
        extra = [x for x in actual if x not in set(expected)]
        print(f"manifest: MISMATCH (expected {len(expected)} entries, found {len(actual)})")
        for x in missing[:5]:
            print("  missing/changed:", x[:120])
        for x in extra[:5]:
            print("  extra/stale:", x[:120])
        return 1
    lines = build_lines()
    with open(mp, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")
    print(f"manifest: wrote {len(lines)} entries -> {mp}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
