SHELL := /bin/sh
.DEFAULT_GOAL := help

-include $(wildcard .env)
export

PYTHON ?= python3.13
PORT ?= 8041
LOCAL_TLS_DIR ?= $(HOME)/.local/share/quantic-rag/tls
DATABASE_HOST := 127.0.0.1
DATABASE_PORT ?= 55441
DATABASE_NAME := quantic_rag
APP_ENV := local
DC = docker compose --env-file .env -p quantic-rag-local -f compose.local.yaml

.PHONY: help up db cert run ingest shell stop
help:
	@printf '%s\n' 'First: cp .env.example .env (set GEMINI_API_KEY).' \
	  'make up      - prepare and start the local database' \
	  'make ingest  - prepare the database and index the corpus with Gemini' \
	  'make run     - prepare the database and serve https://127.0.0.1:$(PORT)' \
	  'make cert    - create missing localhost HTTPS certificates with mkcert' \
	  'make shell   - open the local PostgreSQL prompt' \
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

up: db

cert:
	@set -e; if [ ! -s '$(LOCAL_TLS_DIR)/localhost.pem' ] || [ ! -s '$(LOCAL_TLS_DIR)/localhost-key.pem' ]; then \
	  command -v mkcert >/dev/null || { printf '%s\n' 'Install mkcert and run mkcert -install first (see README).'; exit 1; }; \
	  umask 077; mkdir -p '$(LOCAL_TLS_DIR)'; \
	  mkcert -cert-file '$(LOCAL_TLS_DIR)/localhost.pem' -key-file '$(LOCAL_TLS_DIR)/localhost-key.pem' localhost 127.0.0.1 ::1; \
	  chmod 600 '$(LOCAL_TLS_DIR)/localhost-key.pem'; \
	fi

run: db cert
	@printf 'Open https://127.0.0.1:%s (Ctrl+C stops the app; make stop stops the database).\n' '$(PORT)'
	.venv/bin/uvicorn quantic.web:app --host 127.0.0.1 --port '$(PORT)' --no-proxy-headers \
	  --ssl-keyfile '$(LOCAL_TLS_DIR)/localhost-key.pem' --ssl-certfile '$(LOCAL_TLS_DIR)/localhost.pem'

ingest: db
	.venv/bin/python -m quantic.ingest

shell: db
	$(DC) exec postgres psql -U quantic_runtime -d quantic_rag -P pager=off

stop: .env
	$(DC) stop postgres
