PY := .venv/bin/python
UV ?= uv
WORKERS ?= 12

.PHONY: setup test test-all smoke full sizing verify report model-tables

setup:
	@test -d .venv || $(UV) venv --python 3.12
	$(UV) pip install numpy matplotlib pytest

test:
	PYTHONPATH=src $(PY) -m pytest -q -m "not slow"

test-all:
	PYTHONPATH=src $(PY) -m pytest -q

smoke:
	PYTHONPATH=src $(PY) scripts/reproduce.py --smoke --workers 1

full:
	PYTHONPATH=src $(PY) scripts/reproduce.py --full --workers $(WORKERS)

sizing:
	PYTHONPATH=src $(PY) scripts/reproduce.py --sizing --workers $(WORKERS)

verify:
	PYTHONPATH=src $(PY) scripts/verify.py

report:
	PYTHONPATH=src $(PY) scripts/report.py

model-tables:
	PYTHONPATH=src $(PY) scripts/build_model_tables.py
