"""Agreement between two reviewers who answered the same rubric items."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Mapping, Sequence, Tuple


def percent_agreement(a: Sequence[bool], b: Sequence[bool]) -> float:
    _check_pair(a, b)
    return sum(x == y for x, y in zip(a, b)) / len(a)


def cohen_kappa(a: Sequence[bool], b: Sequence[bool]) -> float:
    """Cohen's kappa for two raters and yes/no labels.

    When both raters give one constant label, expected agreement is 1 and kappa
    is undefined. We return 1.0 if they agree on everything in that case, which
    is the usual reporting convention, and 0.0 otherwise.
    """
    _check_pair(a, b)
    n = len(a)
    observed = percent_agreement(a, b)
    pa_yes = sum(a) / n
    pb_yes = sum(b) / n
    expected = pa_yes * pb_yes + (1 - pa_yes) * (1 - pb_yes)
    if expected == 1.0:
        return 1.0 if observed == 1.0 else 0.0
    return (observed - expected) / (1 - expected)


def _check_pair(a: Sequence[bool], b: Sequence[bool]) -> None:
    if len(a) != len(b):
        raise ValueError(f"rater label lists differ in length: {len(a)} vs {len(b)}")
    if not a:
        raise ValueError("need at least one label to compare")


@dataclass(frozen=True)
class AgreementReport:
    n: int
    percent: float
    kappa: float
    per_item: Dict[str, float]
    disagreements: List[Tuple[str, str, bool, bool]]  # (response, item, rater_a, rater_b)


def agreement(
    rater_a: Mapping[str, Mapping[str, bool]],
    rater_b: Mapping[str, Mapping[str, bool]],
) -> AgreementReport:
    """Compare two reviewers over the responses and items both of them labelled."""
    pairs: List[Tuple[str, str, bool, bool]] = []
    for response in sorted(set(rater_a) & set(rater_b)):
        items_a, items_b = rater_a[response], rater_b[response]
        for item in sorted(set(items_a) & set(items_b)):
            pairs.append((response, item, bool(items_a[item]), bool(items_b[item])))
    if not pairs:
        raise ValueError("the two reviewers share no labelled (response, item) pairs")

    a = [p[2] for p in pairs]
    b = [p[3] for p in pairs]
    per_item: Dict[str, List[bool]] = {}
    for _, item, x, y in pairs:
        per_item.setdefault(item, []).append(x == y)
    return AgreementReport(
        n=len(pairs),
        percent=round(percent_agreement(a, b), 4),
        kappa=round(cohen_kappa(a, b), 4),
        per_item={k: round(sum(v) / len(v), 4) for k, v in sorted(per_item.items())},
        disagreements=[p for p in pairs if p[2] != p[3]],
    )
