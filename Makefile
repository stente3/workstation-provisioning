PYTHON ?= python3
PYTHONPATH := src

.PHONY: test lint fmt typecheck check install dry-run

test:
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) -m unittest discover -s tests -v

lint:
	ruff check src tests

fmt:
	ruff format src tests

typecheck:
	mypy src

check: lint typecheck test

install:
	$(PYTHON) -m pip install --user -e .

dry-run:
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) -m workstation_provisioning install --dry-run
