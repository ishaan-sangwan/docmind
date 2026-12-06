run-backend:
	uv run uvicorn src.docmind.app:app

run-debug:
	uv run uvicorn src.docmind.app:app --reload

test:
	uv run pytest
