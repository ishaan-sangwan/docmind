"""Load the gold set into Langfuse, as one dataset for tuning and one held out.

uv run python -m evals.seed
"""

import json
from pathlib import Path

from agent.agent import langfuse

GOLD = Path(__file__).with_name("constitution-gold-v1.json")
DATASETS = {"dev": "constitution-dev", "holdout": "constitution-holdout"}


def main() -> None:
    items = json.loads(GOLD.read_text(encoding="utf-8"))["items"]
    for name in DATASETS.values():
        langfuse.create_dataset(name=name)
    for item in items:
        split = "holdout" if item.get("holdout") else "dev"
        langfuse.create_dataset_item(
            dataset_name=DATASETS[split],
            # A fixed ID, so that seeding again updates items instead of adding more.
            id=f"constitution-gold-v1-{item['id']}",
            input=item["question"],
            expected_output=item["expected_answer"],
            metadata={
                key: item[key] for key in ("id", "type", "gold_pages", "gold_articles")
            },
        )
    langfuse.flush()
    held_out = sum(bool(item.get("holdout")) for item in items)
    print(f"Seeded {len(items) - held_out} dev and {held_out} holdout items.")


if __name__ == "__main__":
    main()
