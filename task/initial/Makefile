# Gearworks — convenience targets (make is optional; see scripts/ for native runs)
PY ?= python
PORT ?= 15615

.PHONY: serve test bench native

serve:
	$(PY) scripts/serve.py --port $(PORT)

test:
	$(PY) -m pytest tests -q

bench:
	$(PY) scripts/bench.py

native:
	pwsh -NoProfile -File scripts/run_native.ps1
