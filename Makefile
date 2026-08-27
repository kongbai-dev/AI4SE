.PHONY: install lint test demo run build

install:
	python -m pip install -e ".[dev]"

lint:
	python -m ruff check src tests scripts

test:
	python -m pytest --cov=gateloop --cov-report=term-missing

demo:
	python -m gateloop.cli demo

run:
	gateloop serve --host 127.0.0.1 --port 8000

build:
	python -m build
