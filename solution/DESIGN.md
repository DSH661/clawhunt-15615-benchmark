# DESIGN — Gearworks reference solution (`solution/DESIGN.md`)

## 1. Architecture

```
index.html              canvas #game (960x540) + HUD + overlays + level-list + vendor script
css/style.css           dark clockwork theme, responsive 960:540 stage, overlays, buttons
vendor/playcanvas.min.js  PlayCanvas 2.25.0 engine (MIT, vendored, no network) + license text
js/levels.js            5 level maps (legend) + names + par + 3 hint lines each  [do not edit data]
js/sim.js               PURE deterministic rules: 5 parsed levels, state machine, snapshot contract
js/render.js            PlayCanvas 3D renderer: buildBoard(snapshot), sync(snapshot), frame(dt)
js/audio.js             optional WebAudio oscillator beeps (off by default, M toggles, never throws)
js/main.js              DOM sync, keyboard/button input, progress persistence, rAF loop, window.Gearworks
tests/                  baseline suite (16 tests, task/initial only)
scripts/serve.py        zero-dependency static server (loopback, no-cache)
scripts/bench.py        headless benchmark (start level cost, tick counter, snapshots, rAF)
```

`js/sim.js` exposes `parseLevels(LEVELS)` and `createSim({levels, progress, hooks})`. The simulation
is synchronous and turn-based: every non-repeat keydown calls `sim.move(dir)` / `undo()` / `redo()` /
`resetLevel()` / `hint()` which mutates the state immediately; `tick` (incremented by the rAF clock or
`stepTicks(n)`) only drives animations. `getState()` builds a fresh JSON snapshot from the internal
state (no shared references) — see `task/docs/contract.md`.

`js/render.js` creates one `pc.Application` on `#game` with
`graphicsDeviceOptions: {preserveDrawingBuffer: true, antialias: true, alpha: false}` and
`FILLMODE_NONE` / `RESOLUTION_FIXED 960x540`. A board is built from the snapshot's `grid`:
one slab, a box per wall, cylinder plates (color 1–3), box gates (color 1–3, lowered + dimmed when
open), conveyor arrows, portal discs (a purple / b teal), an exit disc (gold when unlocked, dim when
cogs remain), pooled crate boxes with lids, pooled cog cylinders that spin, and a two-part player
(teal cylinder + white sphere). `sync(snapshot)` only rebuilds the board when the level/grid key
changes; otherwise it updates positions, gate/plate materials and visibility. `frame(dt)` calls
`app.update(dt); app.render()` — the PlayCanvas engine is driven by our own rAF loop so manual-clock
tests and real-time play share one code path.

`js/main.js` handles `window` keydown with `event.code`, synchronously applies the action, paints
immediately (`renderer.sync + renderer.frame(0) + syncDomFrom`) and lets the rAF loop keep animating.
Progress is sanitised on load, persisted by the `onProgress` hook (`localStorage['gw.progress.v1']`),
and `resetProgress()` clears memory + storage. URL params: `level=1..5`, `manual=1`, `mute=1`.

## 2. Rules (exact)

Documented in `task/docs/rules.md` and mirrored independently in `verifier/gwmodel.py`:
push rules (target free, not wall/closed gate/crate/exit/portal/gate cell), plates/gates by color
(gate open iff all plates of that color hold a crate; color without plates → gate closed; no gate → true),
conveyor one-step shift (player only, blocked by wall/closed gate/crate), paired portals (player only,
once, after conveyor), cogs collected on entering a cell (move/conveyor/portal), exit locked until
`cogsRemaining` is empty (`NEED COGS`), stars `3 / 2 / 1` at `≤ par`, `≤ par+4`, else; undo/redo full
snapshots; reset restores level keeping progress; 3 hints per run; status strings
`READY/MOVED/PUSHED/BLOCKED/NEED COGS/CLEARED/UNDONE/REDONE/HINT: …/NO HINTS LEFT`.

## 3. Level design

| # | name | size | par | teaches / combines |
| --- | --- | --- | --- | --- |
| 1 | First Gear | 9×6 | 8 | push crate onto plate 1, gate A opens, collect 1 cog, exit |
| 2 | Conveyor | 11×7 | 11 | conveyor `>` carries the player into the exit in one move |
| 3 | Twin Colors | 11×7 | 26 | two crates onto two colored plates; gates A and B; push-off closes a gate |
| 4 | Portal Loop | 12×8 | 27 | wall splits chambers; portals a↔b move the player (crates cannot enter portals); conveyor in the right shaft |
| 5 | Clocktower Core | 13×8 | 26 | two crates on two plates + portal + conveyor + B-then-A gate shaft + 2 cogs |

Pars are the true BFS optima computed by the independent model (`verifier/gwmodel.py`); G02/G03
replay those optimal move sequences with real key presses and verify every intermediate state.

## 4. Persistence & robustness

`localStorage['gw.progress.v1'] = {version: 1, levels: [{cleared, bestMoves, stars} × 5], updatedAt}`.
`bestMoves = min`, `stars = max`; worse runs never downgrade the saved best. Loading sanitises bad
JSON, missing entries, non-boolean `cleared`, negative/NaN `bestMoves`, out-of-range/string `stars`
(clamped 0..3, truncated), clearing `cleared:false` rows to zeros — without throwing or logging.

## 5. Verification & discrimination

`verifier/` = independent `gwmodel.py` (rules + spec copy of the 5 maps + BFS solver) + 35 checks:
G01–G03 (spec data, optimal L1–L2 replay, optimal L3–L5 replay + full session), F01–F16 (input,
push, plates/gates, conveyor, portals, cogs/exit, stars, undo/redo, reset, hints, level flow,
persistence, HUD, URL params, full session, edge cases), U01–U05 (overlays, WebGL canvas pixels via
pure-Python PNG decode of Playwright screenshots, a11y, console, static texts), P01–P03, REG01–REG08.
7 shortcut variants (S1 no push, S2 gates always open, S3 no conveyor, S4 no portals, S5 exit ignores
cogs, S6 always 3 stars, S7 no persistence) fail their targeted checks; the ALT implementation
(`ALT-functional-reducer`: module-level reducer functions over one flat state object + controller)
passes 35/35 and reproduces every golden digest. See `verifier/discrimination-report.json`.
