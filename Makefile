PYTHON ?= python3
VENV_PYTHON ?= .venv/bin/python

.PHONY: setup build test

setup:
	$(PYTHON) -m venv .venv
	$(VENV_PYTHON) -m pip install -r requirements.txt

build:
	$(VENV_PYTHON) -m compileall -q src
	PYTHONPATH=src $(VENV_PYTHON) -c 'from config_translator.parser import make_parser; make_parser()'

test:
	PYTHONPATH=src $(VENV_PYTHON) -m unittest discover -s tests -v

.PHONY: lint demo

lint:
	$(VENV_PYTHON) -m ruff check src tests scripts
	$(VENV_PYTHON) scripts/check_rules.py

demo:
	./run.sh < examples/http.conf
	./run.sh < examples/greenhouse.conf
	./run.sh < examples/library.conf
