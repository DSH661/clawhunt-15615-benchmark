#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Independent verifier for the Gearworks benchmark task (PlayCanvas 3D grid puzzle).

Usage:
    python verifier/run_verifier.py --target solution/reference --out verifier/report.json --label reference
    python verifier/run_verifier.py --target task/initial       --out verifier/initial-report.json --label initial
    python verifier/run_verifier.py --target solution/reference --update-goldens
    python verifier/run_verifier.py --target solution/reference --only G02,F01

Exit code 0 iff every selected check passed (in --update-goldens mode: 0 on success).
"""
import argparse
import json
import os
import sys
import time
import traceback
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
PKG_ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import common as C  # noqa: E402
from common import CheckFail, VerifierContext, GOLDENS_PATH  # noqa: E402
import gwmodel as GM  # noqa: E402
import checks_goldens as CG  # noqa: E402
import checks_functional as CF  # noqa: E402
import checks_ui as CU  # noqa: E402
import checks_perf as CP  # noqa: E402
import checks_regression as CR  # noqa: E402

ALL_CHECKS = CG.CHECKS + CF.CHECKS + CU.CHECKS + CP.CHECKS + CR.CHECKS


def group_of(cid):
    if cid.startswith("G"):
        return "golden"
    if cid.startswith("F"):
        return "functional"
    if cid.startswith("U"):
        return "ui"
    if cid.startswith("P"):
        return "performance"
    if cid.startswith("REG"):
        return "regression"
    return "other"


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def update_goldens(ctx, path=GOLDENS_PATH):
    pars = {}
    paths = {}
    for n in range(1, 6):
        lv = GM.get_level(n)
        p = GM.optimal_path(n)
        assert len(p) == lv.par, f"level {n}: par {lv.par} != BFS optimum {len(p)}"
        pars[str(n)] = lv.par
        paths[str(n)] = p
    g = {
        "generated_at": now(),
        "target": os.path.relpath(ctx.target_dir, PKG_ROOT).replace("\\", "/"),
        "notes": "BFS-optimal paths from the independent rules model (verifier/gwmodel.py); golden digests over final cleared state + progress.",
        "pars": pars,
        "paths": paths,
        "G02": CG.build_g02(ctx),
        "G03": CG.build_g03(ctx),
    }
    ctx.close_transient()
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(g, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    print("goldens written:", path)
    print("  pars:", pars)
    print("  G02:", {k: {"moves": v["moves"], "stars": v["stars"], "digest": v["digest"][:16]} for k, v in g["G02"].items()})
    print("  G03:", {k: {"moves": v["moves"], "stars": v["stars"], "digest": v["digest"][:16]} for k, v in g["G03"].items() if k != "session_end"}, "end:", g["G03"]["session_end"])
    return g


def compact_evidence(g):
    return {
        "pars": g.get("pars"),
        "paths": g.get("paths"),
        "G02": {k: {"moves": v["moves"], "stars": v["stars"], "digest": v["digest"], "path": v["path"]} for k, v in g.get("G02", {}).items()},
        "G03": {k: ({"moves": v["moves"], "stars": v["stars"], "digest": v["digest"], "path": v["path"]} if k != "session_end" else v) for k, v in g.get("G03", {}).items()},
    }


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", default=os.path.join(PKG_ROOT, "solution", "reference"))
    ap.add_argument("--out", default="")
    ap.add_argument("--evidence-dir", default=os.path.join(HERE, "evidence"))
    ap.add_argument("--label", default="")
    ap.add_argument("--only", default="")
    ap.add_argument("--goldens", default=GOLDENS_PATH)
    ap.add_argument("--update-goldens", action="store_true")
    args = ap.parse_args(argv)

    target = os.path.abspath(args.target)
    if not os.path.isdir(target):
        print("target dir missing:", target)
        return 2
    only = {x.strip() for x in args.only.split(",") if x.strip()}

    with VerifierContext(target) as ctx:
        if args.update_goldens:
            g = update_goldens(ctx, args.goldens)
            if args.label:
                os.makedirs(args.evidence_dir, exist_ok=True)
                with open(os.path.join(args.evidence_dir, f"optimal-replays-{args.label}.json"), "w", encoding="utf-8", newline="\n") as fh:
                    json.dump(compact_evidence(g), fh, ensure_ascii=False, indent=2)
                    fh.write("\n")
            return 0

        goldens = C.load_goldens(args.goldens) if os.path.exists(args.goldens) else None
        selected = [(cid, title, fn) for cid, title, fn in ALL_CHECKS if not only or cid in only]
        if goldens is None and any(cid in ("G02", "G03") for cid, _, _ in selected):
            print("goldens.json missing; run with --update-goldens against the reference first")
            return 2
        results = []
        t_all = time.time()
        for cid, title, fn in selected:
            t0 = time.time()
            entry = {"id": cid, "group": group_of(cid), "title": title, "passed": False, "ms": 0, "detail": "", "data": None}
            try:
                data = fn(ctx, goldens)
                entry["passed"] = True
                entry["detail"] = "ok"
                entry["data"] = data
            except CheckFail as e:
                entry["detail"] = str(e)
            except Exception as e:  # noqa: BLE001
                entry["detail"] = f"EXC {type(e).__name__}: {str(e)[:300]}"
                entry["trace"] = traceback.format_exc(limit=4)[-900:]
            finally:
                try:
                    ctx.close_transient()
                except Exception:
                    pass
            entry["ms"] = int((time.time() - t0) * 1000)
            results.append(entry)
            print(f"[{'PASS' if entry['passed'] else 'FAIL'}] {cid} {title} ({entry['ms']} ms)" + ("" if entry["passed"] else " :: " + entry["detail"][:280]))
            if not entry["passed"] and entry.get("trace") and os.environ.get("LV_TRACE"):
                print(entry["trace"])

        passed = sum(1 for r in results if r["passed"])
        total = len(results)
        overall = "PASS" if passed == total else "FAIL"
        report = {
            "tool": "gearworks-verifier",
            "version": "1.0",
            "generated_at": now(),
            "target": target,
            "target_rel": os.path.relpath(target, PKG_ROOT).replace("\\", "/"),
            "env": ctx.env,
            "goldens_file": os.path.relpath(args.goldens, PKG_ROOT).replace("\\", "/") if os.path.exists(args.goldens) else None,
            "summary": {"total": total, "passed": passed, "failed": total - passed, "overall": overall, "elapsed_ms": int((time.time() - t_all) * 1000)},
            "groups": {},
            "checks": results,
        }
        for r in results:
            gstat = report["groups"].setdefault(r["group"], {"total": 0, "passed": 0, "failed": 0})
            gstat["total"] += 1
            gstat["passed" if r["passed"] else "failed"] += 1
        if args.out:
            os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
            with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
                json.dump(report, fh, ensure_ascii=False, indent=1)
                fh.write("\n")
        if args.label:
            os.makedirs(args.evidence_dir, exist_ok=True)
            ev = {"label": args.label, "generated_at": report["generated_at"], "target_rel": report["target_rel"], "env": report["env"],
                  "summary": report["summary"], "groups": report["groups"],
                  "checks": [{"id": r["id"], "group": r["group"], "title": r["title"], "passed": r["passed"], "ms": r["ms"], "detail": r["detail"], "data": r["data"]} for r in results]}
            with open(os.path.join(args.evidence_dir, f"checks-{args.label}.json"), "w", encoding="utf-8", newline="\n") as fh:
                json.dump(ev, fh, ensure_ascii=False, indent=1)
                fh.write("\n")
        print(f"overall: {overall} ({passed}/{total}) in {report['summary']['elapsed_ms']} ms")
        return 0 if overall == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
