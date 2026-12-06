run-backend:
	uv run uvicorn main:app

run-debug:
	uv run uvicorn main:app --reload

test:
	uv run pytest
