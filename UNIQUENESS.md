# Uniqueness & originality (`UNIQUENESS.md`)

## What makes this task distinct

1. **PlayCanvas 3D grid-puzzle benchmark task (WebGL)** — the examinee implements deterministic
   turn-based puzzle rules behind a real PlayCanvas 2.25.0 3D scene (procedural boxes, cylinders,
   spheres, lights, camera framing) and is verified in headless Chrome with SwiftShader WebGL;
   pixel checks decode Playwright screenshots in pure Python (no PIL dependency).
2. **Rules model + optimal solver in the verifier** — `verifier/gwmodel.py` restates the complete
   specification and the five level maps independently, then BFS-solves every level: pars
   8 / 11 / 26 / 27 / 26 are the true optimal move counts. The verifier replays the optimal paths
   with real key presses and compares every intermediate snapshot field-by-field against the model,
   then compares sha256 digests of the cleared state and progress (goldens).
3. **Three rounds of review-style requirements in one task**: v1 mechanics (pushing, colored plates
   & gates, conveyor, paired portals, cogs & locked exit), v2 tooling (undo/redo stacks, reset,
   3 hints per level, star thresholds, 5-level flow with title/level-select/cleared overlays, best
   progress persistence with sanitisation), v3 productisation (URL params, edge cases, zero console
   errors, accessibility attributes, WebGL pixel budgets, performance budgets).
4. **Expert puzzle set**: 5 handcrafted maps (9×6 → 13×8, up to 27-move optimal solutions) that
   combine pushing crates onto color-coded plates (gates open only when all plates of a color are
   covered; pushing a crate off closes them again), one-step conveyors, paired portals that move the
   player only (crates cannot enter them), collectible cogs gating the exit and a double-gate shaft.
5. **Discrimination harness**: 7 shortcut variants (no push, gates always open, no conveyor, no
   portals, exit ignores cogs, always 3 stars, no persistence) each fail their targeted checks, and
   a structurally different correct implementation (`ALT-functional-reducer`: module-level reducers
   over one flat state object + controller) passes 35/35 and reproduces every golden digest.

## Originality safeguards

- All code written for this order; `solution/reference-solution.patch` is ~22 KB over `js/sim.js`,
  `js/main.js`, `README.md`.
- Zero binary assets created by us; only `vendor/playcanvas.min.js` (MIT, unmodified) is third-party.
- No network at runtime; no external fonts/images/audio/models.
- The 5 level maps, hint texts, pars and all docs are self-contained in `task/` + `js/levels.js`.
