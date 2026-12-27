# Baseline behaviours of `task/initial` (`docs/baseline.md`)

These 16 behaviours already work in the starting workspace and are locked by
`task/initial/tests/test_baseline.py` (B01–B16). They must keep working after R1–R16
(the verifier re-checks them independently as REG01–REG08 + U03/U05).

| # | behaviour |
| --- | --- |
| B-01 | Static page loads `index.html`, `#game` canvas 960×540, `<title>` starts with `Gearworks`, `#screen-title h1` contains `Gearworks`, `#title-progress` = `CLEARED 0/5 · STARS 0`, no console errors |
| B-02 | `window.Gearworks` exists with `version === "1.0"` and the contract methods; `Enter` starts level 1 at `(2,2)`, moves 0, title overlay hidden |
| B-03 | Six HUD elements exist with exact initial texts (`LEVEL 1/5`, `MOVES 0`, `PAR 8`, `COGS 0/1`, `HINTS 3`, `READY`) and `#level-name` = `First Gear` |
| B-04 | Arrow keys move the player on floor (`ArrowRight` → (3,2), moves 1, `MOVED`, HUD updates) |
| B-05 | WASD keys work the same (KeyD/KeyS/KeyW on floor cells) |
| B-06 | Walls block movement (left from (1,2) into wall col 0 → stays, moves unchanged, `BLOCKED`) |
| B-07 | Walls block upward too (`ArrowUp` from (2,1) into wall row 0 → `lastEvent='blocked'`) |
| B-08 | Snapshot shape: all documented keys present; level 1 `cols=9 rows=6`, `grid[2]='#.@.#.E.#'`, `crates=[[2,3]]`, `cogsRemaining=[[5,4]]`, `cogTotal=1`, `par=8`, `progress` length 5 |
| B-09 | Clock contract: `stepTicks(60)` adds 60 ticks, `isManualClock()` toggles with `resumeClock()`, `stepTicks(5)` adds 5 |
| B-10 | PlayCanvas canvas renders a non-empty 3D frame (lit fraction > 10 %, ≥ 8 distinct colours) and repaints when the player moves |
| B-11 | `#hud[aria-live=polite]`, `#game[role=img]` with `aria-label`, all buttons (`#btn-start`, `#btn-levels`, `#btn-next`, `#btn-replay`, `#btn-close-levels`, `#lvl-btn-1..5`) exist |
| B-12 | `<title>` starts with `Gearworks`, title screen mentions `Press Enter to start`, `#level-name` is `Gearworks` on title |
| B-13 | `toTitle()` returns to title, HUD resets to `LEVEL 0/5`, `MOVES 0`, `PAR 0`, `COGS 0/0`, `HINTS 0`, `READY`, `player=null` |
| B-14 | `startLevel(2)` loads level 2 (`Conveyor`, 11×7, par 11, player (2,2), crates `[[2,3]]`, cogs `[[3,5]]`, `#level-name` = `Conveyor`) |
| B-15 | Unknown keys (`KeyQ`, `KeyP`, `KeyT`, `Digit9`, `BracketLeft`) are ignored without console errors |
| B-16 | `Enter` after `toTitle()` starts level 1 again with moves 0 |

## Known gaps in the initial workspace (target checks fail in the verifier)

- `js/sim.js` (initial): crates cannot be pushed (block like walls); gates always closed; no plates,
  no conveyor, no portals, no cog collection, no exit handling, no clearing, no undo/redo/reset/hints
  (`undo()/redo()/resetLevel()/hint()/nextAfterClear()` are stubs), no progress updates or persistence.
- `js/main.js` (initial): only Enter/click start on title, movement keys, level select open/close;
  no `KeyZ/KeyY/KeyR/KeyH`, no `KeyL` from cleared, no `Enter` on cleared, no level button handlers,
  no URL `level`/`mute` handling, no `localStorage` progress load/save, no `resetProgress` clearing.
- `index.html`, `css/style.css`, `js/levels.js`, `js/render.js`, `js/audio.js`, `vendor/` are shared
  with the reference (the whole DOM already exists; target work is logic/state/flow).
