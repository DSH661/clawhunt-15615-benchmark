#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Discrimination harness for the Gearworks verifier.

Every directory under verifier/variants/ has a variant.json manifest:
  * base: "reference" (solution/reference) or "initial" (task/initial)
  * files/: optional overlay copied over the base workspace
  * edits: optional list of {"file","find","replace"} single-occurrence edits
Shortcut variants (S1-S7) must end in overall FAIL and fail every id in must_fail;
the second correct implementation (ALT) overlays a structurally different sim.js
and must pass every check (overall PASS, 35/35).

Usage: python verifier/check_discrimination.py [--only S1,ALT] [--out verifier/discrimination-report.json]
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
PKG_ROOT = os.path.dirname(HERE)
VARIANTS_DIR = os.path.join(HERE, "variants")
REPORT = os.path.join(HERE, "discrimination-report.json")
IGNORE = shutil.ignore_patterns("__pycache__", ".pytest_cache", "*.pyc", "node_modules", ".git")
BY_ID = {}


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_variants(only):
    found = []
    for name in sorted(os.listdir(VARIANTS_DIR)):
        vdir = os.path.join(VARIANTS_DIR, name)
        mf = os.path.join(vdir, "variant.json")
        if not os.path.isfile(mf):
            continue
        with open(mf, encoding="utf-8") as fh:
            m = json.load(fh)
        if only and m["id"] not in only and name not in only:
            continue
        found.append((name, vdir, m))
    order = {"S1": 1, "S2": 2, "S3": 3, "S4": 4, "S5": 5, "S6": 6, "S7": 7, "ALT": 8}
    found.sort(key=lambda x: (order.get(x[2]["id"], 99), x[0]))
    return found


def prepare_workspace(vdir, m, tmp):
    base = m["base"]
    base_dir = os.path.join(PKG_ROOT, "solution", "reference") if base == "reference" else os.path.join(PKG_ROOT, "task", "initial")
    work = os.path.join(tmp, "workspace")
    shutil.copytree(base_dir, work, ignore=IGNORE)
    overlay = os.path.join(vdir, "files")
    if os.path.isdir(overlay):
        shutil.copytree(overlay, work, dirs_exist_ok=True, ignore=IGNORE)
    applied = []
    for ed in m.get("edits", []):
        path = os.path.join(work, ed["file"].replace("/", os.sep))
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        cnt = text.count(ed["find"])
        if cnt != 1:
            raise SystemExit(f"variant {m['id']}: edit target found {cnt} times in {ed['file']}: {ed['find'][:60]!r}")
        text = text.replace(ed["find"], ed["replace"])
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        applied.append({"file": ed["file"], "find": ed["find"][:90], "replace": ed["replace"][:90]})
    return work, applied


def run_variant(name, vdir, m, args, tmp):
    t0 = time.time()
    work, applied = prepare_workspace(vdir, m, tmp)
    report_path = os.path.join(tmp, "report.json")
    only = sorted(set(m.get("must_fail", [])) | set(m.get("must_pass", [])))
    cmd = [sys.executable, "-X", "utf8", os.path.join(HERE, "run_verifier.py"), "--target", work, "--out", report_path]
    if only and m["kind"] == "shortcut":
        cmd += ["--only", ",".join(only)]
    proc = subprocess.run(cmd, cwd=PKG_ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    rep = None
    if os.path.exists(report_path):
        with open(report_path, encoding="utf-8") as fh:
            rep = json.load(fh)
    entry = {
        "id": m["id"], "kind": m.get("kind", "shortcut"), "title": m.get("title", ""), "description": m.get("description", ""),
        "base": m["base"], "variant_dir": os.path.relpath(vdir, PKG_ROOT).replace("\\", "/"), "edits_applied": applied,
        "files_overlay": sorted(os.listdir(os.path.join(vdir, "files"))) if os.path.isdir(os.path.join(vdir, "files")) else [],
        "expected_overall": m.get("expected_overall", "FAIL"), "why": m.get("why", ""),
        "scope": only if (only and m["kind"] == "shortcut") else "full_suite",
    }
    if rep is None:
        entry.update({"actual_overall": "ERROR", "as_expected": False, "error": (proc.stderr or proc.stdout)[-400:], "elapsed_ms": int((time.time() - t0) * 1000)})
        return entry
    by_id = {c["id"]: c for c in rep["checks"]}
    failed = [c["id"] for c in rep["checks"] if not c["passed"]]
    passed = [c["id"] for c in rep["checks"] if c["passed"]]
    must_fail = m.get("must_fail", [])
    must_pass = m.get("must_pass", [])
    mf_ok = {cid: (by_id.get(cid, {}).get("passed") is False) for cid in must_fail}
    mp_ok = {cid: (by_id.get(cid, {}).get("passed") is True) for cid in must_pass}
    if m["kind"] == "alt":
        ok = rep["summary"]["overall"] == "PASS" and rep["summary"]["failed"] == 0 and rep["summary"]["total"] == 35
    else:
        ok = rep["summary"]["overall"] == "FAIL" and all(mf_ok.values()) and all(mp_ok.values())
    entry.update({
        "actual_overall": rep["summary"]["overall"], "as_expected": ok,
        "total_checks": rep["summary"]["total"], "passed_checks": rep["summary"]["passed"], "failed_checks": rep["summary"]["failed"],
        "failed_ids": failed, "passed_ids_sample": passed[:10],
        "must_fail": {cid: {"expected": "FAIL", "actual": "PASS" if by_id.get(cid, {}).get("passed") else "FAIL", "ok": mf_ok[cid],
                            "detail": (by_id.get(cid, {}).get("detail") or "")[:200]} for cid in must_fail},
        "must_pass": {cid: {"expected": "PASS", "actual": "PASS" if by_id.get(cid, {}).get("passed") else "FAIL", "ok": mp_ok[cid],
                            "detail": (by_id.get(cid, {}).get("detail") or "")[:200]} for cid in must_pass},
        "elapsed_ms": int((time.time() - t0) * 1000),
    })
    return entry


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--out", default=REPORT)
    args = ap.parse_args(argv)
    only = {x.strip() for x in args.only.split(",") if x.strip()}
    variants = load_variants(only)
    if not variants:
        print("no variants found")
        return 2
    entries = []
    t_all = time.time()
    for name, vdir, m in variants:
        tmp = tempfile.mkdtemp(prefix=f"lv-discrim-{m['id']}-")
        try:
            e = run_variant(name, vdir, m, args, tmp)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        entries.append(e)
        if m["kind"] == "alt":
            print(f"[{'OK' if e.get('as_expected') else 'BAD'}] {e['id']} {e['title']} -> {e.get('actual_overall')} ({e.get('passed_checks')}/{e.get('total_checks')}) {e.get('elapsed_ms')} ms")
        else:
            print(f"[{'OK' if e.get('as_expected') else 'BAD'}] {e['id']} {e['title']} -> {e.get('actual_overall')} failed={e.get('failed_ids')} ({e.get('elapsed_ms')} ms)")
            if not e.get("as_expected"):
                print("      must_fail:", e.get("must_fail"), "must_pass:", e.get("must_pass"), e.get("error", ""))
    shortcuts = [e for e in entries if e.get("kind") != "alt"]
    alts = [e for e in entries if e.get("kind") == "alt"]
    report = {
        "tool": "lighthouse-vigil-discrimination", "generated_at": now(),
        "expected_verifier_checks": 35,
        "summary": {
            "variants": len(entries), "shortcut_variants": len(shortcuts), "alt_implementations": len(alts),
            "shortcuts_rejected": sum(1 for e in shortcuts if e.get("as_expected")),
            "alt_passed": sum(1 for e in alts if e.get("as_expected")),
            "all_ok": all(e.get("as_expected") for e in entries), "elapsed_ms": int((time.time() - t_all) * 1000),
        },
        "variants": entries,
    }
    with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    print(f"discrimination report: {args.out}")
    print(f"overall ok: {report['summary']['all_ok']} ({report['summary']['shortcuts_rejected']}/{len(shortcuts)} shortcuts rejected, {report['summary']['alt_passed']}/{len(alts)} ALT passed)")
    return 0 if report["summary"]["all_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
