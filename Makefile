.PHONY: up db

up:
	docker compose up --build

db:
	docker compose up -d db
