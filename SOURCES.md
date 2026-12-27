# Sources & provenance (`SOURCES.md`)

## Summary

Everything in this package — the 5 level maps, rules engine, PlayCanvas scene construction, DOM/UI,
baseline suite, independent rules model + BFS solver, 35-check verifier, shortcut variants and ALT
implementation, docs — was written from scratch for ClawHunt order #15615 ("B2 PlayCanvas·解谜闯关·
专家·#06603") by the delivering agent. The only third-party component is the MIT-licensed PlayCanvas
Engine 2.25.0, vendored unmodified (see `THIRD-PARTY.md`).

## Per artifact

| artifact | source | license | notes |
| --- | --- | --- | --- |
| `task/TASK.md`, `task/docs/*`, `README.md`, `solution/DESIGN.md`, `solution/BENCHMARKS.md`, `PLAYTEST.md`, `rubric.*`, `AI-DEVLOG.md`, `PLAYTEST-FEEDBACK.md`, `DESIGN-CHANGELOG.md`, `SOURCES.md`, `THIRD-PARTY.md`, `UNIQUENESS.md` | original writing | CC-BY-4.0 | describes the original game and its verification |
| `task/initial/**` starter (`index.html`, `css/`, `js/levels.js`, `js/render.js`, `js/audio.js`, initial `js/sim.js` + `js/main.js`, `tests/`, `scripts/`), `solution/reference/**` (complete game), `solution/reference-solution.patch` | original code | MIT | plain ES modules + Canvas-free PlayCanvas renderer; no build step |
| `verifier/**` (`gwmodel.py` rules + BFS, `pngmini.py` PNG decoder, `common.py`, `checks_*.py`, `run_verifier.py`, `check_discrimination.py`, `variants/**`, `goldens.json`, reports) | original code | MIT | independent of the implementation under test (drives contract, real keys, DOM, screenshots) |
| `tools/**` (`check_package.py`, `make_manifest.py`) | original code | MIT | |
| `logs/**` | real command output captured on the build host | CC0 | raw outputs of pytest, benchmarks, verifier, discrimination, clean-room replay, package check |
| procedural 3D geometry (boxes, cylinders, spheres built in `js/render.js`) | original algorithm + constants | CC0 | no external models, textures, images, fonts or sounds exist in the repo |
| procedural sound effects (`js/audio.js`) | original oscillator recipes | CC0 | muted by default, optional WebAudio beeps |
| level maps, pars, hint texts, balance values | original puzzle design | CC0 | documented in `js/levels.js` + `task/docs/rules.md` |
| PlayCanvas Engine 2.25.0 | npm `playcanvas@2.25.0`, MIT | MIT | vendored unmodified in `vendor/` with its license file |

## Data & compliance

- No real production data, no user data, no credentials, no API keys, no personal information, no
  network calls at runtime, no analytics, no tracking.
- No third-party trademarks, characters, music or art. "Gearworks / 齿轮工坊", "First Gear",
  "Clocktower Core" etc. are original names invented for this task.
- `localStorage` is used only for the page's own progress record (`gw.progress.v1`).
- Dependencies needed to run the tests (Python, pytest, Playwright, a local Chrome/Edge/Chromium) are
  listed with licenses in `THIRD-PARTY.md`; they are not redistributed inside the package.

## AI-use grant

`LICENSE` grants MIT for all original code plus an explicit additional permission to use, modify,
rewrite, redistribute and include the material in AI training, fine-tuning, evaluation and benchmark
datasets; docs are CC-BY-4.0 and synthetic assets are CC0. The vendored PlayCanvas engine remains
under its own MIT license (`vendor/playcanvas.LICENSE.txt`).
