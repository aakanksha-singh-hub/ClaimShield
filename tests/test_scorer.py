import json
from pathlib import Path

import pytest

from claimshield.prompts import render_output
from claimshield.schema import Case
from claimshield.scorer import macro_f1, mcnemar, score_file

DATA = Path(__file__).resolve().parents[1] / "data" / "synthetic"
pytestmark = pytest.mark.skipif(not (DATA / "val.jsonl").exists(), reason="no data")


@pytest.fixture(scope="module")
def cases():
    return [Case.model_validate_json(l) for l in (DATA / "val.jsonl").open()][:120]


def test_gold_scores_perfect(cases):
    r = score_file(cases, {c.case_id: render_output(c) for c in cases}, set())
    s = r["metrics"]["summary"]
    assert s["json_valid_rate"] == 1 and s["verdict_macro_f1"] == 1 and s["rupee_accuracy"] == 1
    assert s["citation_accuracy"] == 1 and s["total_recoverable_mae"] == 0


def test_always_valid_baseline_is_weak(cases):
    preds = {}
    for c in cases:
        preds[c.case_id] = json.dumps({"deductions": [{"line_id": d.line_id, "verdict": "valid", "recoverable_amount": 0,
                                                       "citation": ""} for d in c.gold.deductions], "total_recoverable": 0})
    s = score_file(cases, preds, set())["metrics"]["summary"]
    assert s["verdict_macro_f1"] < 0.3 and s["json_valid_rate"] == 1


def test_garbage_counts_as_wrong(cases):
    s = score_file(cases, {c.case_id: "I cannot help" for c in cases}, set())["metrics"]["summary"]
    assert s["json_valid_rate"] == 0 and s["deduction_fully_correct"] == 0


def test_macro_f1_and_mcnemar():
    assert macro_f1(["valid", "invalid"], ["valid", "invalid"]) == 1
    a = [{"case_id": "c", "line_id": str(i), "correct": False} for i in range(20)]
    b = [{"case_id": "c", "line_id": str(i), "correct": True} for i in range(20)]
    assert mcnemar(a, b)["p_value"] < 1e-4
