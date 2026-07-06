.PHONY: dev test-backend lint-backend lint-frontend format

dev:
	docker-compose up --build

test-backend:
	pytest tests/backend

lint-backend:
	black backend/app
	ruff check backend/app --fix
	mypy backend/app

lint-frontend:
	cd frontend && npm run lint

format:
	black backend/app
	cd frontend && npm run format\n