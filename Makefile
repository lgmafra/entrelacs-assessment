.PHONY: up db test test-api test-web

up:
	docker compose up --build

db:
	docker compose up -d db

test: test-api test-web

test-api: db
	@for i in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15; do \
		docker compose exec -T db pg_isready -U wellbeing -d wellbeing && break; \
		sleep 1; \
	done
	@docker compose exec -T db psql -U wellbeing -d postgres -tc "SELECT 1 FROM pg_database WHERE datname = 'wellbeing_test'" | grep -q 1 \
		|| docker compose exec -T db psql -U wellbeing -d postgres -c "CREATE DATABASE wellbeing_test"
	cd backend && uv run pytest

test-web:
	cd frontend && npm test
