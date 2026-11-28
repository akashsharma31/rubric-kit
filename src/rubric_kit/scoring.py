"""Score one response against a rubric."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Mapping

from .rubric import Rubric, RubricError


@dataclass(frozen=True)
class ScoreResult:
    score: float
    passed: bool
    failed_items: List[str] = field(default_factory=list)
    failed_required: List[str] = field(default_factory=list)


def score(rubric: Rubric, verdicts: Mapping[str, bool]) -> ScoreResult:
    """Score a response from per-item yes/no verdicts.

    ``verdicts`` must give a boolean for every rubric item and nothing else, so
    that a typo in an item id is an error rather than a silent fail.
    """
    expected = {it.id for it in rubric.items}
    given = set(verdicts)
    missing = sorted(expected - given)
    unknown = sorted(given - expected)
    if missing:
        raise RubricError(f"missing verdicts for: {', '.join(missing)}")
    if unknown:
        raise RubricError(f"verdicts for unknown items: {', '.join(unknown)}")
    for item_id, value in verdicts.items():
        if not isinstance(value, bool):
            raise RubricError(f"verdict for '{item_id}' must be true or false")

    earned = sum(it.weight for it in rubric.items if verdicts[it.id])
    value = earned / rubric.total_weight
    failed = [it.id for it in rubric.items if not verdicts[it.id]]
    failed_required = [it.id for it in rubric.items if it.required and not verdicts[it.id]]
    passed = not failed_required and value >= rubric.pass_threshold
    return ScoreResult(round(value, 4), passed, failed, failed_required)


def score_many(rubric: Rubric, rows: Mapping[str, Mapping[str, bool]]) -> Dict[str, ScoreResult]:
    """Score several responses, keyed by response id."""
    return {rid: score(rubric, v) for rid, v in rows.items()}
