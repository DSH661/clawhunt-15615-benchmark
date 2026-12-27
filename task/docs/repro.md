# Reproduce / run (`docs/repro.md`)

Environment measured on the build host: Windows 11, Python 3.12.10, pytest 9.2.0, Playwright 1.66.1
(Python driver), Google Chrome 159.0.8154.113 headless with SwiftShader WebGL
(`--use-angle=swiftshader --enable-unsafe-swiftshader --disable-gpu-sandbox`), PlayCanvas 2.25.0
(vendored `vendor/playcanvas.min.js`, MIT). No build step, no network at runtime, no database.
On Linux/macOS any Chrome/Chromium/Edge works (`LV_BROWSER=/path/to/chrome`).

## 1. Run the game (any workspace: `task/initial` or `solution/reference`)

```
cd solution/reference        # or task/initial
python scripts/serve.py --port 15615
# open http://127.0.0.1:15615/  (Enter start · arrows/WASD move · Z undo · Y redo · R reset · H hint · L levels · M audio)
```

Optional paths: `scripts/run_native.ps1` (Windows), `scripts/run_native.sh` (Linux/macOS),
`Dockerfile` + `docker-compose.yml` (container; not built on the build host because Docker is not
installed there — the native path above is what was measured), `Makefile` (`serve`, `test`, `bench`).

Useful URLs: `?level=3` (jump directly to level 3), `?manual=1` (manual clock), `?mute=1`.

## 2. Baseline tests (16, both on initial and reference)

```
cd task/initial
python -m pytest tests -q                                    # against task/initial
LV_TARGET=<abs path>/solution/reference python -m pytest <abs path>/task/initial/tests -q
```

## 2b. Apply the reference patch (optional, verified)

`solution/reference-solution.patch` is a unified git diff of `task/initial` → `solution/reference`
(`README.md`, `js/sim.js`, `js/main.js`). From the package root inside a git repo / clone:

```
git apply --check --directory=task/initial solution/reference-solution.patch
git apply --directory=task/initial solution/reference-solution.patch
# task/initial/js/sim.js, js/main.js and README.md now equal solution/reference byte-for-byte (LF)
```

The root `.gitattributes` (`* text=auto eol=lf`, `*.min.js -text`) keeps line endings LF on Windows
so the patch applies cleanly (`logs/patch-apply.log`).

## 3. Verifier (35 independent checks)

Run from the package root (`pkg/`):

```
python verifier/run_verifier.py --target solution/reference --out verifier/report.json --label reference
python verifier/run_verifier.py --target task/initial       --out verifier/initial-report.json --label initial
python verifier/run_verifier.py --target solution/reference --update-goldens --label reference
```

Expected: reference `overall: PASS (35/35)`; initial `overall: FAIL (15/35)` — the 20 target checks
(G02, G03, F01–F16, U01, U02) fail while G01, U03–U05, P01–P03 and REG01–REG08 pass.
`--update-goldens` recomputes `verifier/goldens.json` (per-level par, BFS-optimal paths and
state digests) from the reference and writes `verifier/evidence/optimal-replays-<label>.json`.

What the verifier does (independent of the implementation under test):
- `verifier/gwmodel.py`: restates the rules and the 5 level maps; BFS finds the optimal solution
  for every level (8/11/26/27/26 moves = par).
- G01 compares the game's level data (grid, player start, crates, cogs, gates, par, name) against
  the independent copy; G02/G03 replay the BFS-optimal paths with real key presses and compare every
  step (player, crates, cogs, moves, gatesOpen, status, event, undo/redo counts) against the model,
  plus golden sha256 digests of the cleared state / progress.
- F01–F16 check input, pushing rules, plates/gates, conveyor, portals, cogs/exit, stars, undo/redo,
  reset, hints, level flow, progress persistence/sanitisation, HUD texts, URL params, full 5-level
  session, edge cases.
- U01–U05 check overlays/screens, PlayCanvas canvas pixels (pure-Python PNG decode of Playwright
  screenshots), accessibility attributes, console cleanliness, static texts.
- P01–P03 check tick counter, rAF pacing on level 5, snapshot & level-rebuild cost.
- REG01–REG08 independently re-check the baseline behaviours.

## 4. Discrimination (7 shortcut variants + 1 ALT implementation)

```
python verifier/check_discrimination.py            # writes verifier/discrimination-report.json
```

Each `verifier/variants/<name>/variant.json` overlays `files/` and/or single-occurrence `edits` on a
temporary copy of `solution/reference`, runs the verifier and asserts: S1–S7 must FAIL and hit every
`must_fail` id; `ALT-functional-reducer` (module-level reducer reimplementation of `js/sim.js`) must
PASS 35/35.

## 5. Benchmark

```
cd task/initial && python scripts/bench.py --out <abs>/logs/bench-initial.json
cd solution/reference && python scripts/bench.py --root . --out <abs>/logs/bench-reference.json
```

Metrics: `start_level_ms`, `ticks_2000_ms`, `snapshot_1000_ms`, `raf` median/p95/max.

## 6. Package self-check

```
python tools/check_package.py            # 4/4 parts present + manifest + report refreshed
python tools/check_package.py --no-write # verify only (used after anonymous GitHub download)
python tools/make_manifest.py            # rebuild MANIFEST.sha256 after intentional edits
```

## 7. Clean-room replay

Copy `pkg/` to a fresh directory and run `tools/check_package.py --no-write`, the baseline suite on
both workspaces and the full verifier against the reference copy (see `logs/clean-repro.log`).

## Notes / caveats

- Headless WebGL requires SwiftShader flags in Chrome 159; the Playwright launch args in
  `verifier/common.py`, `task/initial/tests/conftest.py` and `scripts/bench.py` include them.
- SwiftShader prints occasional GL *warnings* (not errors) in some Chrome versions; the verifier only
  requires zero `console.error` / uncaught exceptions.
- Pixel checks decode Playwright element screenshots in pure Python (`verifier/pngmini.py`); no PIL
  is required.
- The Docker path could not be built on the build host (no Docker); all recorded numbers are from
  the native path.
