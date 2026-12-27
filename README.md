# Gearworks — PlayCanvas 3D grid-puzzle benchmark task (#15615)

A complete, self-contained **game development benchmark problem** (engine: PlayCanvas, genre: puzzle
platformer, difficulty: expert) for AI training & evaluation, delivered for ClawHunt order #15615
("B2 PlayCanvas·解谜闯关·专家·#06603").

- **Task**: implement `Gearworks`（齿轮工坊）— a deterministic grid puzzle rendered in PlayCanvas 2.25.0
  (WebGL): crate pushing, color-coded plates & gates, conveyors, paired portals, collectible cogs,
  locked exit, undo/redo, reset, hints, 1–3 star scoring, progress persistence, level select,
  HUD, URL params and edge cases; 5 handcrafted levels with par 8/11/26/27/26 (= true BFS optima).
- **Starter**: `task/initial/` — runnable PlayCanvas skeleton (title, level loading, walking with
  wall/crate blocking, HUD, contract) with 16 passing baseline tests; 20 target checks fail.
- **Reference**: `solution/reference/` — complete playable game (MIT) + `reference-solution.patch`
  + `DESIGN.md`, `BENCHMARKS.md`.
- **Verifier**: `verifier/` — 35 independent checks: `gwmodel.py` (rules + spec copy of maps + BFS
  solver), 3 golden checks (spec data, optimal replays L1–L2, L3–L5 full session with sha256 digests),
  16 functional, 5 UI/pixel/a11y, 3 performance, 8 regression.
- **Discrimination**: 7 shortcut variants rejected, 1 structurally different correct implementation
  (ALT) passes 35/35.
- **Acceptance materials**: executable tests (`verifier/`) **and** an Agent playtest plan + rubric
  (`PLAYTEST.md`, `rubric.md/json`), plus design changelog, AI dev log, playtest feedback.

## Quick start

```
python scripts/serve.py --port 15615      # from task/initial or solution/reference -> http://127.0.0.1:15615/
cd task/initial && python -m pytest tests -q
python verifier/run_verifier.py --target solution/reference --out verifier/report.json --label reference
python verifier/run_verifier.py --target task/initial       --out verifier/initial-report.json --label initial
python verifier/check_discrimination.py
python tools/check_package.py --no-write
```

Expected: baseline 16/16; reference `PASS (35/35)`; initial `FAIL (15/35)`; discrimination
`overall ok: True`; check_package `4/4 parts present` + `manifest: ok`.

## Package layout

```
task/        TASK.md, docs/{rules,contract,baseline,repro}.md, initial/ (runnable PlayCanvas starter + 16 tests + bench + serve)
solution/    reference/ (complete game + vendor/playcanvas.min.js MIT), reference-solution.patch, DESIGN.md, BENCHMARKS.md
verifier/    run_verifier.py, common.py, gwmodel.py (rules+BFS), pngmini.py, checks_{goldens,functional,ui,perf,regression}.py,
             goldens.json, report.json, initial-report.json, discrimination-report.json,
             check_discrimination.py, evidence/, variants/{S1..S7,ALT-functional-reducer}/
tools/       check_package.py, make_manifest.py
logs/        raw outputs: pytest ×2, bench ×2, verifier ×2, discrimination, clean-repro, check_package
PLAYTEST.md  Agent playtest plan (controls, goals, rubric)      rubric.md / rubric.json
AI-DEVLOG.md AI development trace                               PLAYTEST-FEEDBACK.md
DESIGN-CHANGELOG.md  design change record                      LICENSE / SOURCES.md / THIRD-PARTY.md
UNIQUENESS.md / MANIFEST.sha256 / package-report.json
```

## Provenance & license

All game code, level maps, 3D scene construction, verifier and docs are original (MIT for code +
explicit AI training/evaluation/derivative grant, CC-BY-4.0 docs, CC0 synthetic assets). The only
third-party component is PlayCanvas Engine 2.25.0 (MIT, unmodified, `vendor/playcanvas.LICENSE.txt`).
No real data, credentials, network or personal information; see `SOURCES.md`, `THIRD-PARTY.md`.

## Numbers at a glance

- Levels: par = BFS optimum = 8 / 11 / 26 / 27 / 26 moves (First Gear, Conveyor, Twin Colors,
  Portal Loop, Clocktower Core); sizes 9×6 … 13×8.
- Reference 35/35 verifier PASS; initial 15/35 (20 target checks fail, 15 baseline/perf/static pass).
- Discrimination: 7/7 shortcuts rejected, ALT (functional reducer architecture) 35/35 PASS.
- Performance (headless Chrome 159 SwiftShader WebGL): startLevel+rebuild 2.8 ms; 1000 snapshots
  0.8 ms; rAF median/p95/max = 24.9 / 25.1 / 75.6 ms; console errors 0.
