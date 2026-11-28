# rubric-kit

[![tests](https://github.com/akashsharma31/rubric-kit/actions/workflows/tests.yml/badge.svg)](https://github.com/akashsharma31/rubric-kit/actions/workflows/tests.yml)
![python](https://img.shields.io/badge/python-3.9%2B-blue)
![license](https://img.shields.io/badge/license-MIT-green)

Write LLM-evaluation rubrics as short YAML files, score model responses against them, and check how far two reviewers agree.

A good rubric is a handful of yes/no questions that two careful reviewers answer the same way. This kit keeps rubrics in that shape and measures whether they live up to it.

## What it does

- **Rubrics as data.** Each item is a yes/no question with a weight. An item can be `required`, so one fail on it fails the response however high its total.
- **Strict scoring.** Every item needs a verdict, and an unknown item id is an error, so a typo never turns into a silent fail.
- **Reviewer agreement.** Percent agreement and Cohen's kappa over the labels two reviewers share, per-item agreement, and a list of every disagreement to discuss in calibration.

## Install

```bash
pip install git+https://github.com/akashsharma31/rubric-kit
```

## Example

`examples/summary-rubric.yaml`:

```yaml
name: news-summary
pass_threshold: 0.75
items:
  - id: faithful
    question: Does every fact in the summary appear in the source article?
    weight: 3
    required: true
  - id: numbers-exact
    question: Are all numbers copied exactly, with their units?
    weight: 2
    required: true
  # ...
```

Verdicts are a CSV with `response_id, reviewer, item_id, verdict` (yes/no, pass/fail, true/false or 1/0).

```console
$ rubric-kit check examples/summary-rubric.yaml
news-summary: 5 items, 2 required, total weight 9, pass at 75%

$ rubric-kit score examples/summary-rubric.yaml examples/verdicts.csv --reviewer ana
PASS  resp-01      100%
FAIL  resp-02      67%  failed: faithful
FAIL  resp-03      67%  failed: main-point, length

$ rubric-kit agree examples/verdicts.csv --a ana --b ben
ana vs ben: 15 shared labels, agreement 87%, Cohen's kappa 0.67
per item:
  faithful             100%
  length               100%
  main-point           100%
  neutral              67%
  numbers-exact        67%
disagreements:
  resp-01/neutral: ana=yes ben=no
  resp-02/numbers-exact: ana=yes ben=no
```

Low agreement on one item usually means its question is vague. Here `neutral` and `numbers-exact` are the two to reword before the next round. Add `--json` to `score` or `agree` for machine-readable output.

## Python API

```python
from rubric_kit import load_rubric, score

rubric = load_rubric("examples/summary-rubric.yaml")
result = score(rubric, {"faithful": True, "main-point": True, "numbers-exact": False,
                        "length": True, "neutral": True})
result.passed           # False: numbers-exact is required
result.failed_required  # ['numbers-exact']
```

## Notes on kappa

When both reviewers give the same single label to everything, expected agreement is 1 and kappa is undefined. `rubric-kit` reports 1.0 if they agree on everything in that case and 0.0 otherwise. Read kappa next to percent agreement, never alone.

## Development

```bash
pip install -e ".[test]"
pytest
```

MIT licence.
