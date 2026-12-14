# Local development helpers. Run `make help` to list targets.
# Written for the GNU Make 3.81 that ships with macOS.

VENV    := backend/.venv
PY      := $(VENV)/bin/python
TABLES  := system_log shop_items users promo_codes orders license_keys

.PHONY: help install services db-init backend frontend dev stop clean

help:
	@echo "make install    install backend (venv) and frontend (npm) dependencies"
	@echo "make services   start Postgres and Redis in Docker"
	@echo "make db-init    create the tables (safe to re-run)"
	@echo "make backend    run the API on :8080 with auto-reload"
	@echo "make frontend   run the Vite dev server"
	@echo "make dev        start services, then run backend and frontend together"
	@echo "make stop       stop the Docker services (data is kept)"
	@echo "make clean      stop services and delete the Postgres data volume"

install:
	test -d $(VENV) || python3 -m venv $(VENV)
	$(PY) -m pip install -r backend/requirements.txt
	cd frontend && npm install

services:
	docker compose up -d --wait

# order matters, tables reference the ones created before them
db-init: services
	@for t in $(TABLES); do \
		echo "-> $$t.sql"; \
		docker exec -i earjar-postgres psql -q -v ON_ERROR_STOP=1 -U earjar -d earjar < backend/db/queries/$$t.sql || exit 1; \
	done

backend:
	cd backend && .venv/bin/uvicorn main:app --reload --port 8080

frontend:
	cd frontend && npm run dev

# -j2 runs both servers in parallel, Ctrl+C stops both
dev: services
	$(MAKE) -j2 backend frontend

stop:
	docker compose down

clean:
	docker compose down -v
