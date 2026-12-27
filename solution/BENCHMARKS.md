# BENCHMARKS — measured on the build host (`solution/BENCHMARKS.md`)

Host: Windows 11, Python 3.12.10, pytest 9.2.0, Playwright 1.66.1 (Python), Google Chrome
159.0.8154.113 headless with SwiftShader WebGL (`--use-angle=swiftshader --enable-unsafe-swiftshader
--disable-gpu-sandbox`), PlayCanvas 2.25.0. No GPU, no Docker, no network at runtime. Raw JSON:
`logs/bench-initial.json`, `logs/bench-reference.json` (same `scripts/bench.py` on both workspaces).

| metric | initial workspace | reference solution | verifier budget |
| --- | --- | --- | --- |
| `start_level_ms` (startLevel + PlayCanvas board rebuild + render, avg of 6 switches) | 2.233 ms | 2.783 ms | ≤ 900 ms (P03) |
| `ticks_2000_ms` (`stepTicks(2000)` — animation tick counter only) | 0 ms | 0 ms | ≤ 800 ms (P01) |
| `snapshot_1000_ms` (1000 × `getState()`) | 0.5 ms | 0.8 ms | ≤ 400 ms (P03) |
| rAF median frame interval on level 5 (120 frames, real-time) | 24.9 ms | 24.9 ms | ≤ 45 ms (P02) |
| rAF p95 frame interval | 25.1 ms | 25.1 ms | ≤ 90 ms (P02) |
| rAF max frame interval | 71.4 ms | 75.6 ms | ≤ 300 ms (P02) |
| console errors | 0 | 0 | 0 |

Notes:
- Headless SwiftShader WebGL renders ~40–50 fps (24.9 ms median) for the full 13×8 level-5 scene
  (~50 scene entities: slab, 40+ walls, gates, plates, portal/conveyor/exit geometry, crates, cogs,
  player); the budgets leave generous headroom for host load (an earlier full-suite run observed
  p95 ≈ 33 ms p95 in 8237's Canvas suite; here the verifier's P02 measures 20–25 ms in isolation).
- `stepTicks(n)` only advances the animation tick counter, so 2000 ticks cost ~0 ms; the real work
  happens synchronously per key press in `sim.move()` (≈ microseconds, not micro-benchmarked separately).
- Gameplay / verification evidence: 5 levels solved optimally in 8 / 11 / 26 / 27 / 26 moves; the
  complete 35-check verifier runs in ≈ 45 s on the reference (of which WebGL rendering + screenshots
  dominate), 35/35 PASS; initial 15/35 (20 target checks fail); discrimination: 7/7 shortcuts
  rejected, ALT 35/35 PASS. See `logs/verifier-reference.log`, `verifier/evidence/`,
  `verifier/discrimination-report.json`.
