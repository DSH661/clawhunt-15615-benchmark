#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Self-check for the #15615 Gearworks (PlayCanvas 3D puzzle) benchmark package.

Verifies the 4 delivery parts (task / solution / verifier / provenance), the verification
evidence (35-check reference PASS, initial 15/35 FAIL with the 20 target checks failing,
7 shortcut variants rejected + 1 ALT implementation passing 35/35) and MANIFEST.sha256,
then (unless --no-write) refreshes package-report.json.

Prints the canonical lines:
    4/4 parts present
    manifest: ok (N files)
    package check: OK
Exit code 0 iff everything passes.
"""
import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST_NAME = "MANIFEST.sha256"
REPORT_NAME = "package-report.json"
EXCLUDED_DIRS = {"node_modules", "__pycache__", ".pytest_cache", ".git", ".venv", "venv"}
EXCLUDED_FILES = {MANIFEST_NAME, ".DS_Store", "Thumbs.db"}
EXCLUDED_SUFFIXES = {".pyc", ".pyo"}

EXPECTED_CHECKS = {
    "golden": ["G01", "G02", "G03"],
    "functional": ["F%02d" % i for i in range(1, 17)],
    "ui": ["U%02d" % i for i in range(1, 6)],
    "performance": ["P01", "P02", "P03"],
    "regression": ["REG%02d" % i for i in range(1, 9)],
}
ALL_CHECK_IDS = [cid for ids in EXPECTED_CHECKS.values() for cid in ids]
EXPECTED_TOTAL = 35
INITIAL_PASS = ["G01", "U03", "U04", "U05", "P01", "P02", "P03"] + EXPECTED_CHECKS["regression"]
EXPECTED_INITIAL_FAILS = sorted(set(ALL_CHECK_IDS) - set(INITIAL_PASS))
EXPECTED_PARS = {"1": 8, "2": 11, "3": 26, "4": 27, "5": 26}

REQUIRED_LOGS = [
    "pytest-initial.log", "pytest-reference.log", "bench-initial.json", "bench-reference.json",
    "verifier-initial.log", "verifier-reference.log", "discrimination.log",
]
# clean-repro.log and check_package.log are produced after the first manifest pass and are
# covered by MANIFEST.sha256 instead of being hard-required here.


def sha256_file(path: Path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_json(rel):
    p = ROOT / rel
    if not p.is_file():
        return None
    try:
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return None


def package_files():
    out = []
    for p in ROOT.rglob("*"):
        if not p.is_file():
            continue
        rel = p.relative_to(ROOT)
        if any(part in EXCLUDED_DIRS for part in rel.parts[:-1]) or rel.name in EXCLUDED_FILES or rel.suffix in EXCLUDED_SUFFIXES:
            continue
        out.append(rel)
    out.sort(key=lambda r: r.as_posix())
    return out


def nonempty(rel, min_bytes=1):
    p = ROOT / rel
    return p.is_file() and p.stat().st_size >= min_bytes


def check_task(part):
    need = [
        "task/TASK.md", "task/docs/rules.md", "task/docs/contract.md", "task/docs/baseline.md", "task/docs/repro.md",
        "task/initial/index.html", "task/initial/css/style.css", "task/initial/js/levels.js", "task/initial/js/sim.js",
        "task/initial/js/main.js", "task/initial/js/render.js", "task/initial/js/audio.js",
        "task/initial/vendor/playcanvas.min.js", "task/initial/vendor/playcanvas.LICENSE.txt",
        "task/initial/scripts/serve.py", "task/initial/scripts/bench.py", "task/initial/tests/conftest.py",
        "task/initial/tests/test_baseline.py", "task/initial/Makefile", "task/initial/Dockerfile",
        "task/initial/docker-compose.yml", "task/initial/pytest.ini", "task/initial/requirements.txt", "task/initial/README.md",
    ]
    for rel in need:
        ok = nonempty(rel)
        part["checks"].append({"item": rel, "ok": ok, "detail": f"{(ROOT / rel).stat().st_size if (ROOT / rel).exists() else 0} bytes"})
    t = (ROOT / "task/initial/tests/test_baseline.py").read_text(encoding="utf-8") if nonempty("task/initial/tests/test_baseline.py") else ""
    n_tests = t.count("def test_b")
    part["checks"].append({"item": "baseline_test_count", "ok": n_tests == 16, "detail": f"{n_tests} baseline tests (need 16)"})
    simtxt = (ROOT / "task/initial/js/sim.js").read_text(encoding="utf-8") if nonempty("task/initial/js/sim.js") else ""
    stub = ("TODO R8" in simtxt) and ("gates never open in the initial shell" in simtxt)
    part["checks"].append({"item": "initial_is_starter_only", "ok": stub, "detail": "initial sim.js keeps crates/gates blocking and stub actions"})
    taskmd = (ROOT / "task/TASK.md").read_text(encoding="utf-8") if nonempty("task/TASK.md") else ""
    missing_r = [f"R{i}" for i in range(1, 17) if f"R{i} " not in taskmd and f"R{i}**" not in taskmd]
    part["checks"].append({"item": "requirements_R1_R16", "ok": not missing_r, "detail": f"missing: {missing_r}" if missing_r else "R1..R16 present"})
    vdir = ROOT / "task/initial/vendor/playcanvas.min.js"
    vsize = vdir.stat().st_size if vdir.exists() else 0
    part["checks"].append({"item": "playcanvas_vendored_2_25_0", "ok": vsize > 2500000, "detail": f"vendor/playcanvas.min.js {vsize} bytes"})
    return all(c["ok"] for c in part["checks"])


def check_solution(part):
    need = [
        "solution/reference/index.html", "solution/reference/css/style.css", "solution/reference/js/levels.js",
        "solution/reference/js/sim.js", "solution/reference/js/main.js", "solution/reference/js/render.js",
        "solution/reference/js/audio.js", "solution/reference/vendor/playcanvas.min.js",
        "solution/reference/scripts/serve.py", "solution/reference/scripts/bench.py",
    ]
    for rel in need:
        ok = nonempty(rel)
        part["checks"].append({"item": rel, "ok": ok, "detail": f"{(ROOT / rel).stat().st_size if (ROOT / rel).exists() else 0} bytes"})
    for rel in ("solution/reference-solution.patch", "solution/DESIGN.md", "solution/BENCHMARKS.md"):
        ok = nonempty(rel, 1000)
        part["checks"].append({"item": rel, "ok": ok, "detail": f"{(ROOT / rel).stat().st_size if (ROOT / rel).exists() else 0} bytes"})
    sim = (ROOT / "solution/reference/js/sim.js").read_text(encoding="utf-8") if nonempty("solution/reference/js/sim.js") else ""
    main = (ROOT / "solution/reference/js/main.js").read_text(encoding="utf-8") if nonempty("solution/reference/js/main.js") else ""
    render = (ROOT / "solution/reference/js/render.js").read_text(encoding="utf-8") if nonempty("solution/reference/js/render.js") else ""
    initial_sim = (ROOT / "task/initial/js/sim.js").read_text(encoding="utf-8") if nonempty("task/initial/js/sim.js") else ""
    initial_main = (ROOT / "task/initial/js/main.js").read_text(encoding="utf-8") if nonempty("task/initial/js/main.js") else ""
    feats = [
        ("push", "event = 'push'" in sim and "hasCrate(crates, tc, tr)" in sim),
        ("plates_gates", "gatesOpenFor" in sim and "gateClosedAt" in sim),
        ("conveyor", "lv.conveyors.get" in sim),
        ("portals", "lv.portalCells.get" in sim and "lv.portals.b" in sim),
        ("cogs_exit", "NEED COGS" in sim and "lv.exit" in sim),
        ("stars", "lv.par + 4" in sim),
        ("undo_redo", "sim.redoStack" in sim and "function undo()" in sim),
        ("hints", "NO HINTS LEFT" in sim and "function hint()" in sim),
        ("progress_hook", "onProgress" in sim and "PROGRESS_KEY" in main and "gw.progress.v1" in sim),
        ("url_params", "params.get('level')" in main and "params.get('manual')" in main),
        ("playcanvas_render", "new pc.Application" in render and "app.update(dt)" in render and "app.render()" in render),
    ]
    for name, ok in feats:
        part["checks"].append({"item": f"reference_feature_{name}", "ok": bool(ok), "detail": "present" if ok else "missing"})
    part["checks"].append({"item": "reference_differs_from_initial", "ok": sim != initial_sim and main != initial_main, "detail": "sim.js and main.js changed"})
    patch = (ROOT / "solution/reference-solution.patch").read_text(encoding="utf-8") if nonempty("solution/reference-solution.patch") else ""
    pok = ("js/sim.js" in patch) and ("js/main.js" in patch) and ("+" in patch)
    part["checks"].append({"item": "reference_solution_patch", "ok": pok, "detail": f"{len(patch)} chars"})
    return all(c["ok"] for c in part["checks"])


def check_verifier(part):
    need = [
        "verifier/run_verifier.py", "verifier/common.py", "verifier/gwmodel.py", "verifier/pngmini.py",
        "verifier/checks_goldens.py", "verifier/checks_functional.py", "verifier/checks_ui.py",
        "verifier/checks_perf.py", "verifier/checks_regression.py", "verifier/check_discrimination.py",
        "verifier/goldens.json", "verifier/report.json", "verifier/initial-report.json",
        "verifier/discrimination-report.json", "verifier/evidence/checks-reference.json",
        "verifier/evidence/checks-initial.json", "verifier/evidence/optimal-replays-reference.json",
    ]
    for rel in need:
        ok = nonempty(rel)
        part["checks"].append({"item": rel, "ok": ok, "detail": f"{(ROOT / rel).stat().st_size if (ROOT / rel).exists() else 0} bytes"})

    rep = read_json("verifier/report.json") or {}
    s = rep.get("summary") or {}
    ids_ref = sorted(c.get("id") for c in rep.get("checks", []))
    ok_ref = (s.get("overall") == "PASS" and s.get("total") == EXPECTED_TOTAL and s.get("passed") == EXPECTED_TOTAL and ids_ref == sorted(ALL_CHECK_IDS))
    part["checks"].append({"item": "reference_report_35_of_35_pass", "ok": ok_ref, "detail": f"{s.get('passed')}/{s.get('total')} {s.get('overall')}"})

    ini = read_json("verifier/initial-report.json") or {}
    si = ini.get("summary") or {}
    failed_ids = sorted(c.get("id") for c in ini.get("checks", []) if not c.get("passed"))
    ok_init = (si.get("overall") == "FAIL" and si.get("total") == EXPECTED_TOTAL and si.get("passed") == len(INITIAL_PASS)
               and si.get("failed") == len(EXPECTED_INITIAL_FAILS) and failed_ids == EXPECTED_INITIAL_FAILS)
    part["checks"].append({"item": "initial_report_15_of_35_fail_20_target", "ok": ok_init,
                           "detail": f"{si.get('passed')}/{si.get('total')} {si.get('overall')}, failed {len(failed_ids)}"})

    disc = read_json("verifier/discrimination-report.json") or {}
    ds = disc.get("summary") or {}
    ok_disc = (ds.get("all_ok") is True and ds.get("shortcut_variants") == 7 and ds.get("shortcuts_rejected") == 7
               and ds.get("alt_implementations") == 1 and ds.get("alt_passed") == 1)
    if ok_disc:
        for v in disc.get("variants", []):
            if v.get("kind") == "alt":
                ok_disc = ok_disc and v.get("actual_overall") == "PASS" and v.get("total_checks") == EXPECTED_TOTAL and v.get("passed_checks") == EXPECTED_TOTAL
            else:
                ok_disc = ok_disc and v.get("actual_overall") == "FAIL" and v.get("as_expected") is True and len(v.get("failed_ids") or []) > 0
    part["checks"].append({"item": "discrimination_7_shortcuts_rejected_1_alt_passed", "ok": bool(ok_disc),
                           "detail": f"shortcuts {ds.get('shortcuts_rejected')}/{ds.get('shortcut_variants')}, alt {ds.get('alt_passed')}/{ds.get('alt_implementations')}"})

    g = read_json("verifier/goldens.json") or {}
    paths = g.get("paths") or {}
    ok_g = (g.get("pars") == EXPECTED_PARS and sorted(paths.keys()) == ["1", "2", "3", "4", "5"]
            and all(len(paths[k]) == EXPECTED_PARS[k] for k in paths) and "G02" in g and "G03" in g
            and all(k in g["G02"] for k in ("L1", "L2")) and all(k in g["G03"] for k in ("L3", "L4", "L5", "session_end")))
    part["checks"].append({"item": "goldens_pars_optimal_paths_digests", "ok": bool(ok_g), "detail": f"pars {g.get('pars')}"})

    variants = sorted(p.name for p in (ROOT / "verifier/variants").iterdir() if p.is_dir()) if (ROOT / "verifier/variants").is_dir() else []
    ok_v = len([v for v in variants if v.startswith("S")]) == 7 and len([v for v in variants if v.startswith("ALT")]) == 1
    part["checks"].append({"item": "variant_dirs", "ok": ok_v, "detail": f"{len(variants)} variants"})
    return all(c["ok"] for c in part["checks"])


def check_provenance(part):
    need = [
        "README.md", "LICENSE", "SOURCES.md", "THIRD-PARTY.md", "UNIQUENESS.md", "rubric.md", "rubric.json",
        "PLAYTEST.md", "AI-DEVLOG.md", "PLAYTEST-FEEDBACK.md", "DESIGN-CHANGELOG.md",
        "tools/check_package.py", "tools/make_manifest.py",
    ]
    for rel in need:
        ok = nonempty(rel, 40)
        part["checks"].append({"item": rel, "ok": ok, "detail": f"{(ROOT / rel).stat().st_size if (ROOT / rel).exists() else 0} bytes"})
    lic = (ROOT / "LICENSE").read_text(encoding="utf-8") if nonempty("LICENSE") else ""
    ok_l = ("MIT" in lic) and ("train" in lic.lower() or "训练" in lic) and ("evaluat" in lic.lower() or "评测" in lic)
    part["checks"].append({"item": "license_mit_ai_training_clause", "ok": ok_l, "detail": "MIT + explicit AI training/evaluation/derivative permission"})
    tp = (ROOT / "THIRD-PARTY.md").read_text(encoding="utf-8") if nonempty("THIRD-PARTY.md") else ""
    ok_tp = ("PlayCanvas" in tp) and ("2.25.0" in tp) and ("MIT" in tp) and nonempty("solution/reference/vendor/playcanvas.LICENSE.txt", 200)
    part["checks"].append({"item": "third_party_playcanvas_mit_license", "ok": bool(ok_tp), "detail": "PlayCanvas 2.25.0 MIT listed; license text vendored"})
    rub = read_json("rubric.json") or {}
    ok_r = isinstance(rub.get("requirements"), list) and len(rub["requirements"]) == 16 and all(("requirement" in x and "checks" in x and "rubric" in x) for x in rub.get("requirements", []))
    part["checks"].append({"item": "rubric_json_requirement_check_mapping", "ok": ok_r, "detail": f"{len(rub.get('requirements', []))} requirements mapped"})
    missing_logs = [l for l in REQUIRED_LOGS if not nonempty("logs/" + l, 20)]
    part["checks"].append({"item": "logs_raw_outputs", "ok": not missing_logs, "detail": f"missing: {missing_logs}" if missing_logs else f"{len(REQUIRED_LOGS)} logs present"})
    ok_b = True
    for name in ("bench-initial.json", "bench-reference.json"):
        j = read_json("logs/" + name)
        ok_b = ok_b and isinstance(j, dict) and "metrics" in j and j["metrics"].get("start_level_ms") is not None and j["metrics"].get("raf") and j["metrics"].get("ticks_2000_ms") is not None
    part["checks"].append({"item": "bench_logs_valid", "ok": bool(ok_b), "detail": "bench-initial/reference have metrics"})
    return all(c["ok"] for c in part["checks"])


def manifest_status():
    mp = ROOT / MANIFEST_NAME
    if not mp.is_file():
        return False, 0, ["MANIFEST.sha256 missing"], {"missing": 0, "extra": 0, "mismatched": 0}
    entries = {}
    bad_lines = 0
    for ln in mp.read_text(encoding="utf-8").splitlines():
        if not ln.strip():
            continue
        if "  " not in ln:
            bad_lines += 1
            continue
        h, rel = ln.split("  ", 1)
        entries[rel] = h
    expected = {}
    for rel in package_files():
        pos = rel.as_posix()
        if pos == REPORT_NAME:
            continue
        expected[pos] = sha256_file(ROOT / rel)
    missing = sorted(set(expected) - set(entries))
    extra = sorted(set(entries) - set(expected) - {REPORT_NAME})
    mismatched = sorted(r for r in set(expected) & set(entries) if expected[r] != entries[r])
    counts = {"missing": len(missing), "extra": len(extra), "mismatched": len(mismatched) + bad_lines}
    problems = ["missing: " + r for r in missing[:6]] + ["extra: " + r for r in extra[:6]] + ["mismatched: " + r for r in mismatched[:6]]
    ok = (counts["missing"] == 0 and counts["extra"] == 0 and counts["mismatched"] == 0)
    return ok, len(entries), problems, counts


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-write", action="store_true", help="verify only; do not refresh package-report.json")
    args = ap.parse_args(argv)

    parts = {"task": {"checks": []}, "solution": {"checks": []}, "verifier": {"checks": []}, "provenance": {"checks": []}}
    ok_map = {
        "task": check_task(parts["task"]),
        "solution": check_solution(parts["solution"]),
        "verifier": check_verifier(parts["verifier"]),
        "provenance": check_provenance(parts["provenance"]),
    }
    present = sum(1 for v in ok_map.values() if v)
    for name, part in parts.items():
        part["present"] = ok_map[name]
        bad = [c for c in part["checks"] if not c["ok"]]
        part["failed_checks"] = [{"item": c["item"], "detail": c["detail"]} for c in bad]
        print(f"part {name}: {'ok' if ok_map[name] else 'FAIL'} ({len(part['checks']) - len(bad)}/{len(part['checks'])} checks)")
        for c in bad[:8]:
            print(f"    - {c['item']}: {c['detail']}")
    print(f"{present}/4 parts present")

    mok, mcount, mproblems, mcounts = manifest_status()
    if mok:
        print(f"manifest: ok (files={mcount}, missing=0, extra=0, mismatched=0)")
    else:
        print(f"manifest: MISMATCH (files={mcount}, missing={mcounts['missing']}, extra={mcounts['extra']}, mismatched={mcounts['mismatched']})")
        for p in mproblems[:6]:
            print("    " + p)

    top = {}
    total_files = total_bytes = 0
    for rel in package_files():
        if rel.as_posix() == REPORT_NAME:
            continue
        size = (ROOT / rel).stat().st_size
        key = rel.parts[0] if len(rel.parts) > 1 else "(root)"
        d = top.setdefault(key, {"files": 0, "bytes": 0})
        d["files"] += 1
        d["bytes"] += size
        total_files += 1
        total_bytes += size

    rep = read_json("verifier/report.json") or {}
    ini = read_json("verifier/initial-report.json") or {}
    disc = read_json("verifier/discrimination-report.json") or {}
    g = read_json("verifier/goldens.json") or {}

    def fhash(rel):
        p = ROOT / rel
        return sha256_file(p) if p.is_file() else None

    report = {
        "schema": "clawhunt-benchmark-package-report/v1",
        "checker": "tools/check_package.py",
        "task": "Gearworks — PlayCanvas 3D grid-puzzle benchmark game (#15615)",
        "seed_note": "deterministic puzzle rules; no PRNG",
        "ok": bool(present == 4 and mok),
        "parts_expected": 4,
        "parts_present": present,
        "parts_summary": f"{present}/4 parts present",
        "manifest": {"file": MANIFEST_NAME, "entries": mcount, "ok": mok, **mcounts},
        "parts": {k: {"present": v["present"], "checks": len(v["checks"]), "failed_checks": v["failed_checks"]} for k, v in parts.items()},
        "artifact_hashes": {
            "task/TASK.md": fhash("task/TASK.md"),
            "task/docs/rules.md": fhash("task/docs/rules.md"),
            "task/docs/contract.md": fhash("task/docs/contract.md"),
            "task/initial/js/levels.js": fhash("task/initial/js/levels.js"),
            "solution/reference/js/sim.js": fhash("solution/reference/js/sim.js"),
            "solution/reference-solution.patch": fhash("solution/reference-solution.patch"),
            "solution/DESIGN.md": fhash("solution/DESIGN.md"),
            "solution/BENCHMARKS.md": fhash("solution/BENCHMARKS.md"),
            "verifier/gwmodel.py": fhash("verifier/gwmodel.py"),
            "verifier/goldens.json": fhash("verifier/goldens.json"),
            "verifier/report.json": fhash("verifier/report.json"),
            "verifier/initial-report.json": fhash("verifier/initial-report.json"),
            "verifier/discrimination-report.json": fhash("verifier/discrimination-report.json"),
            "rubric.json": fhash("rubric.json"),
            "PLAYTEST.md": fhash("PLAYTEST.md"),
        },
        "stats": {"files": total_files, "bytes": total_bytes, "by_top_level": dict(sorted(top.items()))},
        "verification_evidence": {
            "reference_report": {"overall": (rep.get("summary") or {}).get("overall"), "passed": (rep.get("summary") or {}).get("passed"),
                                 "total": (rep.get("summary") or {}).get("total"), "groups": rep.get("groups")},
            "initial_report": {"overall": (ini.get("summary") or {}).get("overall"), "passed": (ini.get("summary") or {}).get("passed"),
                               "failed": (ini.get("summary") or {}).get("failed"),
                               "failed_ids": sorted(c["id"] for c in ini.get("checks", []) if not c.get("passed"))},
            "discrimination_report": {"summary": disc.get("summary"),
                                      "variants": [{"id": v.get("id"), "actual_overall": v.get("actual_overall"), "as_expected": v.get("as_expected"), "failed_ids": v.get("failed_ids")} for v in disc.get("variants", [])]},
            "goldens": {"pars": g.get("pars"), "path_lengths": {k: len(v) for k, v in (g.get("paths") or {}).items()}},
        },
    }
    if not args.no_write:
        with open(ROOT / REPORT_NAME, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(report, fh, ensure_ascii=False, indent=1)
            fh.write("\n")
        print(f"package-report.json: written ({total_files} files, {total_bytes} bytes)")
    else:
        existing = read_json(REPORT_NAME)
        if existing is not None and existing.get("ok") is not True:
            print("package-report.json: existing report says ok=false")
            print("package check: FAIL")
            return 1
        print("package-report.json: no-write mode (left untouched)")

    ok = present == 4 and mok
    print("package check: OK" if ok else "package check: FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
