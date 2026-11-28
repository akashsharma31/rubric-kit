from pathlib import Path

import pytest

from rubric_kit import RubricError, agreement, cohen_kappa, load_rubric, percent_agreement, score
from rubric_kit.cli import main
from rubric_kit.io import read_verdicts
from rubric_kit.rubric import parse_rubric

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


@pytest.fixture
def rubric():
    return load_rubric(EXAMPLES / "summary-rubric.yaml")


def test_loads_example(rubric):
    assert rubric.name == "news-summary"
    assert [it.id for it in rubric.items][:2] == ["faithful", "main-point"]
    assert rubric.total_weight == 9


def test_all_yes_scores_full(rubric):
    result = score(rubric, {it.id: True for it in rubric.items})
    assert result.score == 1.0 and result.passed and not result.failed_items


def test_required_item_fails_rubric_even_with_high_score(rubric):
    verdicts = {it.id: True for it in rubric.items}
    verdicts["numbers-exact"] = False
    result = score(rubric, verdicts)
    assert result.score == pytest.approx(7 / 9, abs=1e-4)
    assert result.score >= rubric.pass_threshold
    assert not result.passed
    assert result.failed_required == ["numbers-exact"]


def test_below_threshold_fails(rubric):
    verdicts = {it.id: True for it in rubric.items}
    verdicts["main-point"] = False
    verdicts["length"] = False
    result = score(rubric, verdicts)
    assert result.score == pytest.approx(6 / 9, abs=1e-4)
    assert not result.passed and result.failed_required == []


def test_missing_and_unknown_verdicts_are_errors(rubric):
    with pytest.raises(RubricError, match="missing"):
        score(rubric, {"faithful": True})
    verdicts = {it.id: True for it in rubric.items}
    verdicts["typo"] = True
    with pytest.raises(RubricError, match="unknown"):
        score(rubric, verdicts)


def test_non_bool_verdict_is_error(rubric):
    verdicts = {it.id: True for it in rubric.items}
    verdicts["length"] = "yes"
    with pytest.raises(RubricError, match="true or false"):
        score(rubric, verdicts)


@pytest.mark.parametrize("data, message", [
    (None, "mapping"),
    ({"name": "x", "items": []}, "non-empty list"),
    ({"name": "x", "items": [{"id": "a", "question": "q"}, {"id": "a", "question": "q"}]}, "duplicate"),
    ({"name": "x", "items": [{"id": "a", "question": "q", "weight": 0}]}, "positive"),
    ({"name": "x", "items": [{"id": "a", "question": "q", "weight": True}]}, "positive"),
    ({"name": "x", "items": [{"id": "a", "question": ""}]}, "question"),
    ({"name": "x", "pass_threshold": 1.5, "items": [{"id": "a", "question": "q"}]}, "between 0 and 1"),
])
def test_bad_rubrics_are_rejected(data, message):
    with pytest.raises(RubricError, match=message):
        parse_rubric(data)


def test_kappa_known_value():
    # 2x2 table: both yes 20, a-yes b-no 5, a-no b-yes 10, both no 15 (classic textbook example)
    a = [True] * 25 + [False] * 25
    b = [True] * 20 + [False] * 5 + [True] * 10 + [False] * 15
    assert percent_agreement(a, b) == pytest.approx(0.7)
    assert cohen_kappa(a, b) == pytest.approx(0.4)


def test_kappa_constant_labels():
    assert cohen_kappa([True, True], [True, True]) == 1.0
    assert cohen_kappa([True, True], [False, False]) == 0.0


def test_kappa_length_mismatch():
    with pytest.raises(ValueError):
        cohen_kappa([True], [True, False])


def test_agreement_on_example_csv():
    verdicts = read_verdicts(EXAMPLES / "verdicts.csv")
    report = agreement(verdicts["ana"], verdicts["ben"])
    assert report.n == 15
    assert report.percent == pytest.approx(13 / 15, abs=1e-4)
    assert {(d[0], d[1]) for d in report.disagreements} == {("resp-01", "neutral"), ("resp-02", "numbers-exact")}
    assert report.per_item["faithful"] == 1.0


def test_read_verdicts_rejects_bad_value(tmp_path):
    path = tmp_path / "v.csv"
    path.write_text("response_id,reviewer,item_id,verdict\nr1,ana,a,maybe\n")
    with pytest.raises(RubricError, match="not yes/no"):
        read_verdicts(path)


def test_read_verdicts_rejects_duplicates(tmp_path):
    path = tmp_path / "v.csv"
    path.write_text("response_id,reviewer,item_id,verdict\nr1,ana,a,yes\nr1,ana,a,no\n")
    with pytest.raises(RubricError, match="duplicate"):
        read_verdicts(path)


def test_cli_score_and_agree(capsys):
    assert main(["score", str(EXAMPLES / "summary-rubric.yaml"), str(EXAMPLES / "verdicts.csv"), "--reviewer", "ana"]) == 0
    out = capsys.readouterr().out
    assert "PASS  resp-01" in out and "FAIL  resp-02" in out
    assert main(["agree", str(EXAMPLES / "verdicts.csv"), "--a", "ana", "--b", "ben"]) == 0
    assert "Cohen's kappa" in capsys.readouterr().out


def test_cli_reports_errors(capsys, tmp_path):
    bad = tmp_path / "r.yaml"
    bad.write_text("name: x\nitems: []\n")
    assert main(["check", str(bad)]) == 2
    assert "error:" in capsys.readouterr().err
