SHELL := /bin/sh
.DEFAULT_GOAL := help

-include $(wildcard .env)
export

PYTHON ?= python3.13
PORT ?= 8041
DATABASE_HOST := 127.0.0.1
DATABASE_PORT ?= 55441
DATABASE_NAME := quantic_rag
APP_ENV := local
DC = docker compose --env-file .env -p quantic-rag-local -f compose.local.yaml

.PHONY: help db run ingest stop
help:
	@printf '%s\n' 'First: cp .env.example .env (set GEMINI_API_KEY).' \
	  'make ingest  - prepare the database and index the corpus with Gemini' \
	  'make run     - prepare the database and serve http://127.0.0.1:$(PORT)' \
	  'make stop    - stop the local database, keeping its data'

.env:
	@printf '%s\n' 'Missing .env: run cp .env.example .env and set GEMINI_API_KEY.'
	@exit 1

.venv/.installed: requirements.txt | .env
	$(PYTHON) -m venv .venv
	.venv/bin/python -m pip install -r requirements.txt
	@touch $@

db: .env .venv/.installed
	@chmod 600 .env
	$(DC) up -d --wait postgres
	$(DC) run --rm -T --no-deps database_bootstrap
	.venv/bin/python -m quantic.migrate

run: db
	@printf 'Open http://127.0.0.1:%s (Ctrl+C stops the app; make stop stops the database).\n' '$(PORT)'
	.venv/bin/uvicorn quantic.web:app --host 127.0.0.1 --port '$(PORT)' --no-proxy-headers

ingest: db
	.venv/bin/python -m quantic.ingest

stop: .env
	$(DC) stop postgres
