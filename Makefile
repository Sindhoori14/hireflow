.PHONY: backend-dev backend-test frontend-dev frontend-test frontend-build

backend-dev:
	cd backend && uvicorn app.main:app --reload --port 8000

backend-test:
	cd backend && pytest

frontend-dev:
	cd frontend && npm run dev

frontend-test:
	cd frontend && npm test -- --run

frontend-build:
	cd frontend && npm run build
