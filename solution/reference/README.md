# Gearworks — reference solution (solution/reference)

The complete playable implementation of the task in `../../task/TASK.md`:
5 handcrafted 3D grid-puzzle levels (PlayCanvas 2.25.0 renderer, vendored MIT) with crate
pushing, colored pressure plates and gates, conveyor tiles, paired portals, collectible cogs,
a locked exit, undo/redo, level reset, three hints per level, 1-3 star scoring by par,
progress persistence (`localStorage gw.progress.v1`), level select, title/cleared overlays,
URL parameters and the `window.Gearworks` test contract.

Run (native, no build step):
    python scripts/serve.py --port 15615
    # open http://127.0.0.1:15615/   (Enter start · arrows/WASD move · Z undo · Y redo · R reset · H hint · L levels)

Baseline tests against this reference:
    LV_TARGET=<abs path to this dir> python -m pytest <abs path to task/initial/tests> -q

Benchmark:
    python scripts/bench.py --root . --out bench-reference.json
