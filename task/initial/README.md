# Gearworks — initial workspace (task/initial)

A runnable PlayCanvas 3D grid-puzzle skeleton: title screen, level loading (5 level maps in
`js/levels.js`), arrow/WASD walking with wall/crate blocking, move counter, HUD text sync, the
`window.Gearworks` deterministic test contract and the PlayCanvas renderer
(`vendor/playcanvas.min.js`, MIT, 2.25.0). Target mechanics are NOT implemented yet — see
`../TASK.md` and `../docs/`.

Run (native, no build step, no network):
    python scripts/serve.py --port 15615
    # open http://127.0.0.1:15615/

Baseline tests (16, must stay green):
    python -m pytest tests -q

Benchmark:
    python scripts/bench.py --out bench.json

Dependencies for tests only: Python 3.12, pytest, Playwright, a local Chrome/Edge/Chromium
(set LV_BROWSER to override). The game itself runs in any WebGL-capable browser (PlayCanvas
2.25.0 is vendored in `vendor/`). Optional container path: Dockerfile / docker-compose.yml.
