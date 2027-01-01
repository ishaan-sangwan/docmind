.PHONY: run-backend run-debug test eval eval-seed frontend-debug frontend-build

run-backend:
	uv run uvicorn main:app

run-debug:
	uv run uvicorn main:app --reload

test:
	uv run pytest

# Loads the gold questions into Langfuse. Safe to repeat.
eval-seed:
	uv run python -m evals.seed

# Scores the running API. Calls paid models. For example:
#   make eval NAME=baseline ARGS="--limit 5"
PDF ?= contitution.pdf
# Say what changed since the last run, so that runs can be told apart.
NAME ?= eval-$(shell date +%Y-%m-%d-%H%M)
eval:
	uv run python -m evals.run_eval --name "$(NAME)" --pdf "$(PDF)" $(ARGS)

frontend-debug: site/node_modules
	cd site && npm run dev

frontend-build: site/node_modules
	cd site && npm run build

# Reinstalls only when the lockfile changes.
site/node_modules: site/package-lock.json
	cd site && npm ci
	@touch $@
