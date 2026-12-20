PY := .venv/bin/python -W ignore

.PHONY: setup build refresh check

setup:
	python3 -m venv .venv && .venv/bin/pip install -q -r requirements.txt

## Build data/ from the cached downloads in raw/ (downloads them if absent).
build:
	$(PY) -m hot100.build

## Download both sources again, then build. Use this to pick up new chart weeks.
refresh:
	$(PY) -m hot100.build --force

check:
	$(PY) -m hot100.check
