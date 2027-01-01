"""Ask the running API every gold question, and score the answers in Langfuse.

uv run python -m evals.run_eval --name baseline --pdf constitution.pdf
"""

import argparse
import json
import os
import sys
from typing import Any

import httpx
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

from agent.agent import langfuse
from docmind.config.settings import settings

from .evaluators import averages, judged_by, retrieval
from .seed import DATASETS

EMAIL = "docmind-eval@example.com"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--name", required=True, help="what changed since the last run")
    parser.add_argument("--pdf", required=True, help="the gold PDF's name in DocMind")
    parser.add_argument("--split", choices=DATASETS, default="dev")
    parser.add_argument("--limit", type=int, help="only ask the first N questions")
    parser.add_argument("--concurrency", type=int, default=3)
    parser.add_argument("--judge", default="gemini-3.5-flash-lite")
    parser.add_argument("--api", default="http://127.0.0.1:8000/api/v1")
    return parser.parse_args()


def log_in(api: str) -> dict[str, str]:
    """Log in as the eval user, whose chats are kept apart, creating it if needed."""
    load_dotenv()
    password = os.environ.get("EVAL_PASSWORD")
    if not password:
        sys.exit("Set EVAL_PASSWORD in .env: any password, for the eval's own account.")
    user = {"email": EMAIL, "password": password}
    response = httpx.post(f"{api}/auth/login", json=user, timeout=30)
    if response.status_code == 401:
        signup = {"name": "DocMind eval", **user}
        response = httpx.post(f"{api}/auth/signup", json=signup, timeout=30)
        if response.status_code == 409:
            sys.exit(f"EVAL_PASSWORD doesn't match the existing {EMAIL} account.")
    response.raise_for_status()
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def check_pdf(api: str, headers: dict[str, str], pdf: str) -> None:
    response = httpx.get(f"{api}/files/", headers=headers, timeout=30)
    names = [file["name"] for file in response.raise_for_status().json()]
    if pdf not in names:
        sys.exit(f"{pdf} isn't in DocMind. Its files are: {', '.join(names) or 'none'}")


async def ask(api: str, headers: dict[str, str], question: str) -> dict[str, Any]:
    """Read the answer from the same stream that the site uses."""
    answer, sources, trace_id, event = "", [], None, ""
    async with (
        httpx.AsyncClient(timeout=180) as client,
        client.stream(
            "POST", f"{api}/chat/stream", json={"query": question}, headers=headers
        ) as response,
    ):
        response.raise_for_status()
        async for line in response.aiter_lines():
            if line.startswith("event:"):
                event = line[6:].strip()
            elif line.startswith("data:"):
                data = json.loads(line[5:])
                if event == "token":
                    answer += data["text"]
                elif event == "sources":
                    sources += data["sources"]
                elif event == "error":
                    raise RuntimeError(data["message"])
                elif event == "done":
                    trace_id = data.get("trace_id")
                    url = langfuse.get_trace_url(trace_id=trace_id)
                    return {
                        "answer": answer,
                        "sources": sources,
                        "agent_trace": url,
                    }
    raise RuntimeError("The stream ended before the answer was finished.")


def main() -> None:
    args = parse_args()
    headers = log_in(args.api)
    check_pdf(args.api, headers, args.pdf)
    dataset = langfuse.get_dataset(DATASETS[args.split])
    if args.limit:
        dataset.items = dataset.items[: args.limit]
    # Not the agent's own model, which might share its blind spots.
    judge = ChatGoogleGenerativeAI(
        model=args.judge, api_key=settings.GOOGLE_API_KEY, timeout=30, max_retries=5
    )

    async def task(*, item: Any, **_: Any) -> dict[str, Any]:
        return await ask(args.api, headers, item.input)

    result = dataset.run_experiment(
        name=args.name,
        task=task,
        evaluators=[retrieval(args.pdf), judged_by(judge)],
        run_evaluators=[averages],
        max_concurrency=args.concurrency,
        metadata={"split": args.split, "judge": args.judge, "pdf": args.pdf},
    )
    langfuse.flush()

    for score in result.run_evaluations:
        indent = "    " if "/" in score.name else ""
        print(
            f"{indent}{score.name:<{40 - len(indent)}}{score.value:.2f}  {score.comment}"
        )
    print(result.experiment_url or "")

    # Langfuse skips failures and carries on, which would quietly flatter the averages.
    judged = sum(
        any(score.name == "refusal_correct" for score in item.evaluations)
        for item in result.item_results
    )
    if judged < len(dataset.items):
        missing = len(dataset.items) - judged
        sys.exit(
            f"INCOMPLETE: {missing} of {len(dataset.items)} questions weren't scored."
        )


if __name__ == "__main__":
    main()
