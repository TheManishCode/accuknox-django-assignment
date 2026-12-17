PYTHON ?= python3
VENV ?= .venv
BIN := $(VENV)/bin

.PHONY: install test test-pytest run migrate clean

install:
	$(PYTHON) -m venv $(VENV)
	$(BIN)/pip install --upgrade pip
	$(BIN)/pip install -r requirements.txt

# Django's own runner: no extra tooling needed beyond requirements.txt.
test:
	$(BIN)/python manage.py test -v 2

# Same suite through pytest-django.
test-pytest:
	$(BIN)/pytest -q

migrate:
	$(BIN)/python manage.py migrate

run:
	$(BIN)/python manage.py runserver

clean:
	rm -rf $(VENV) .pytest_cache
	find . -name '__pycache__' -type d -prune -exec rm -rf {} +
