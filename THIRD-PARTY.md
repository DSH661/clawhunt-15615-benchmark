# Third-party components (`THIRD-PARTY.md`)

| component | version | license | where | notes |
| --- | --- | --- | --- | --- |
| PlayCanvas Engine | 2.25.0 | MIT | `vendor/playcanvas.min.js` (2,985,713 bytes, unmodified npm `playcanvas@2.25.0` build) + `vendor/playcanvas.LICENSE.txt` | 3D WebGL engine used by `js/render.js`; vendored so the game runs offline with no build step |
| Python | 3.12.10 | PSF License 2.0 | build/test host only | runs the static server, benchmark and verifier; not shipped |
| pytest | 9.2.0 | MIT | build/test host only | baseline suite (`task/initial/tests`) |
| Playwright (Python) | 1.66.1 | Apache-2.0 | build/test host only | drives the local browser for tests + verifier |
| Google Chrome (or Edge/Chromium) | 159.0.8154.113 headless | Proprietary (Chrome) / BSD-style (Chromium) | build/test host only | executes the WebGL game under test; not shipped (`LV_BROWSER` overrides the path) |

Everything else — all game code, level maps, 3D geometry construction, HUD/overlays, verifier,
BFS model, docs, procedural colors — is original to this package. No images, fonts, sounds, models
or code were taken from any third-party game, asset pack or AI generator.
