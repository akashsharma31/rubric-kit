"""Read reviewer verdicts from CSV.

Expected columns: ``response_id``, ``reviewer``, ``item_id``, ``verdict``.
``verdict`` accepts yes/no, true/false, pass/fail, 1/0 (any case).
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Dict, Union

from .rubric import RubricError

TRUE = {"yes", "y", "true", "t", "pass", "1"}
FALSE = {"no", "n", "false", "f", "fail", "0"}
COLUMNS = ("response_id", "reviewer", "item_id", "verdict")

Verdicts = Dict[str, Dict[str, Dict[str, bool]]]  # reviewer -> response -> item -> verdict


def parse_verdict(raw: str, where: str) -> bool:
    value = raw.strip().lower()
    if value in TRUE:
        return True
    if value in FALSE:
        return False
    raise RubricError(f"{where}: verdict '{raw}' is not yes/no")


def read_verdicts(path: Union[str, Path]) -> Verdicts:
    out: Verdicts = {}
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        missing = [c for c in COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            raise RubricError(f"{path}: missing columns {', '.join(missing)}")
        for line, row in enumerate(reader, start=2):
            where = f"{path}:{line}"
            reviewer = row["reviewer"].strip()
            response = row["response_id"].strip()
            item_id = row["item_id"].strip()
            if not (reviewer and response and item_id):
                raise RubricError(f"{where}: reviewer, response_id and item_id must not be empty")
            slot = out.setdefault(reviewer, {}).setdefault(response, {})
            if item_id in slot:
                raise RubricError(f"{where}: duplicate verdict for {reviewer}/{response}/{item_id}")
            slot[item_id] = parse_verdict(row["verdict"], where)
    return out
