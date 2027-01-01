from types import SimpleNamespace
from typing import Any

import pytest
from langchain_core.language_models import FakeListChatModel
from langfuse import Evaluation

from evals.evaluators import averages, judged_by, parse_verdict, retrieval


def source(n: int, page: int, file_name: str = "gold.pdf") -> dict[str, Any]:
    return {"n": n, "page": page, "file_name": file_name}


def score(answer: str, sources: list[dict[str, Any]], gold: list[int]) -> dict:
    scores = retrieval("gold.pdf")(
        output={"answer": answer, "sources": sources}, metadata={"gold_pages": gold}
    )
    return {s.name: s.value for s in scores}


def test_zero_based_gold_pages_match_one_based_sources() -> None:
    assert score("35 [1].", [source(1, 59), source(2, 58)], [58, 70]) == {
        "citation_valid": 1,
        "page_hit": 1,
        "page_recall": 0.5,
        "citation_hit": 1,
    }


def test_the_right_page_of_another_file_is_not_a_hit() -> None:
    scores = score("35 [1].", [source(1, 59, "other.pdf")], [58])
    assert scores["page_hit"] == scores["citation_hit"] == 0


def test_a_made_up_citation_is_invalid() -> None:
    assert score("35 [1, 9].", [source(1, 59)], [58])["citation_valid"] == 0


def test_unanswerable_questions_have_no_page_scores() -> None:
    assert score("Not in the documents.", [source(1, 59)], []) == {}


@pytest.mark.parametrize(
    ("expected", "refused", "scores"),
    [
        ("35 years.", "false", {"refusal_correct": 1, "correctness": 1}),
        ("35 years.", "true", {"refusal_correct": 0, "correctness": 1}),
        ("NOT_IN_DOCUMENTS", "true", {"refusal_correct": 1}),
        ("NOT_IN_DOCUMENTS", "false", {"refusal_correct": 0}),
        ("NOT_IN_DOCUMENTS (no amount given).", "true", {"refusal_correct": 1}),
    ],
)
async def test_judge(expected: str, refused: str, scores: dict[str, float]) -> None:
    reply = f'```json\n{{"reason": "r", "refused": {refused}, "correct": true}}\n```'
    judge = judged_by(FakeListChatModel(responses=[reply]))
    result = await judge(input="q", output={"answer": "a"}, expected_output=expected)
    assert {s.name: s.value for s in result} == scores


def test_an_unusable_verdict_is_an_error_rather_than_a_score() -> None:
    with pytest.raises(ValueError, match="incomplete"):
        parse_verdict('{"refused": "maybe", "correct": true}')


def test_averages_are_overall_and_per_type() -> None:
    results = [
        SimpleNamespace(
            item=SimpleNamespace(metadata={"type": kind}),
            evaluations=[Evaluation(name="page_hit", value=value)],
        )
        for kind, value in (("fact", 1.0), ("fact", 0.0), ("hop", 1.0))
    ]
    assert {s.name: s.value for s in averages(item_results=results)} == {
        "page_hit": pytest.approx(2 / 3),
        "page_hit/fact": 0.5,
        "page_hit/hop": 1.0,
    }
