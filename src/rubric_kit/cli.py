"""Command line: ``rubric-kit check``, ``rubric-kit score`` and ``rubric-kit agree``."""

from __future__ import annotations

import argparse
import json
import sys
from typing import List, Optional

from .agreement import agreement
from .io import read_verdicts
from .rubric import RubricError, load_rubric
from .scoring import score


def _cmd_check(args: argparse.Namespace) -> int:
    rubric = load_rubric(args.rubric)
    required = sum(it.required for it in rubric.items)
    print(f"{rubric.name}: {len(rubric.items)} items, {required} required, "
          f"total weight {rubric.total_weight:g}, pass at {rubric.pass_threshold:.0%}")
    return 0


def _cmd_score(args: argparse.Namespace) -> int:
    rubric = load_rubric(args.rubric)
    verdicts = read_verdicts(args.verdicts)
    if args.reviewer not in verdicts:
        raise RubricError(f"no verdicts from reviewer '{args.reviewer}'")
    rows = []
    for response, items in sorted(verdicts[args.reviewer].items()):
        result = score(rubric, items)
        rows.append({"response_id": response, "score": result.score, "passed": result.passed,
                     "failed_items": result.failed_items, "failed_required": result.failed_required})
    if args.json:
        print(json.dumps(rows, indent=2))
    else:
        for r in rows:
            mark = "PASS" if r["passed"] else "FAIL"
            why = f"  failed: {', '.join(r['failed_items'])}" if r["failed_items"] else ""
            print(f"{mark}  {r['response_id']:<12} {r['score']:.0%}{why}")
    return 0


def _cmd_agree(args: argparse.Namespace) -> int:
    verdicts = read_verdicts(args.verdicts)
    for name in (args.a, args.b):
        if name not in verdicts:
            raise RubricError(f"no verdicts from reviewer '{name}'")
    report = agreement(verdicts[args.a], verdicts[args.b])
    if args.json:
        print(json.dumps({"n": report.n, "percent": report.percent, "kappa": report.kappa,
                          "per_item": report.per_item,
                          "disagreements": [dict(zip(("response_id", "item_id", args.a, args.b), d))
                                            for d in report.disagreements]}, indent=2))
        return 0
    print(f"{args.a} vs {args.b}: {report.n} shared labels, "
          f"agreement {report.percent:.0%}, Cohen's kappa {report.kappa:.2f}")
    print("per item:")
    for item, value in report.per_item.items():
        print(f"  {item:<20} {value:.0%}")
    if report.disagreements:
        print("disagreements:")
        for response, item, x, y in report.disagreements:
            print(f"  {response}/{item}: {args.a}={'yes' if x else 'no'} {args.b}={'yes' if y else 'no'}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="rubric-kit", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("check", help="validate a rubric file")
    p.add_argument("rubric")
    p.set_defaults(func=_cmd_check)

    p = sub.add_parser("score", help="score each response one reviewer labelled")
    p.add_argument("rubric")
    p.add_argument("verdicts", help="CSV with response_id, reviewer, item_id, verdict")
    p.add_argument("--reviewer", required=True)
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=_cmd_score)

    p = sub.add_parser("agree", help="agreement between two reviewers")
    p.add_argument("verdicts")
    p.add_argument("--a", required=True, help="first reviewer")
    p.add_argument("--b", required=True, help="second reviewer")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=_cmd_agree)
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (RubricError, ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
