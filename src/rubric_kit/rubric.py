"""Rubric model and loader.

A rubric is a short list of yes/no checks. Each check has a weight, and a check
can be marked ``required``: a response that fails a required check fails the
rubric whatever its total score.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Union

import yaml


class RubricError(ValueError):
    """Raised when a rubric file is malformed."""


@dataclass(frozen=True)
class RubricItem:
    id: str
    question: str
    weight: float = 1.0
    required: bool = False


@dataclass(frozen=True)
class Rubric:
    name: str
    items: List[RubricItem]
    pass_threshold: float = 0.7

    @property
    def total_weight(self) -> float:
        return sum(item.weight for item in self.items)

    def item(self, item_id: str) -> RubricItem:
        for it in self.items:
            if it.id == item_id:
                return it
        raise KeyError(item_id)


def _parse_item(raw: Any, index: int) -> RubricItem:
    if not isinstance(raw, dict):
        raise RubricError(f"item {index} must be a mapping, got {type(raw).__name__}")
    item_id = raw.get("id")
    question = raw.get("question")
    if not isinstance(item_id, str) or not item_id.strip():
        raise RubricError(f"item {index} needs a non-empty string 'id'")
    if not isinstance(question, str) or not question.strip():
        raise RubricError(f"item '{item_id}' needs a non-empty string 'question'")
    weight = raw.get("weight", 1.0)
    if isinstance(weight, bool) or not isinstance(weight, (int, float)) or weight <= 0:
        raise RubricError(f"item '{item_id}' weight must be a positive number")
    required = raw.get("required", False)
    if not isinstance(required, bool):
        raise RubricError(f"item '{item_id}' required must be true or false")
    return RubricItem(item_id.strip(), question.strip(), float(weight), required)


def parse_rubric(data: Any) -> Rubric:
    """Build a :class:`Rubric` from already-parsed YAML or JSON data."""
    if not isinstance(data, dict):
        raise RubricError("rubric must be a mapping with 'name' and 'items'")
    name = data.get("name")
    if not isinstance(name, str) or not name.strip():
        raise RubricError("rubric needs a non-empty string 'name'")
    raw_items = data.get("items")
    if not isinstance(raw_items, list) or not raw_items:
        raise RubricError("rubric needs a non-empty list 'items'")
    items = [_parse_item(raw, i) for i, raw in enumerate(raw_items)]
    ids = [it.id for it in items]
    dupes = sorted({i for i in ids if ids.count(i) > 1})
    if dupes:
        raise RubricError(f"duplicate item ids: {', '.join(dupes)}")
    threshold = data.get("pass_threshold", 0.7)
    if isinstance(threshold, bool) or not isinstance(threshold, (int, float)) or not 0 <= threshold <= 1:
        raise RubricError("pass_threshold must be a number between 0 and 1")
    return Rubric(name.strip(), items, float(threshold))


def load_rubric(path: Union[str, Path]) -> Rubric:
    """Load a rubric from a YAML (or JSON) file."""
    text = Path(path).read_text(encoding="utf-8")
    try:
        data: Dict[str, Any] = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        raise RubricError(f"{path}: not valid YAML: {exc}") from exc
    return parse_rubric(data)
