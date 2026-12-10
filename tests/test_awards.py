"""Awards test set: pseudonymised, internally consistent, gold follows the Ombudsman's arithmetic."""
import json
import re
from pathlib import Path

import pytest

from claimshield.schema import Case

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "data" / "awards" / "awards.jsonl"
S = ROOT / "data" / "awards" / "awards_sft.jsonl"
pytestmark = pytest.mark.skipif(not P.exists(), reason="run scripts/05_awards_testset.py first")

PII = re.compile(r"\b(Shri|Smt|Sri|Mr|Mrs|Ms|Kum)\.?\s+[A-Z]|Complaint No|Policy No|\b\d{2}\.\d{2}\.(19|20)\d{2}\b"
                 r"|\b\d{12,}\b", re.I)


def cases():
    return [Case.model_validate_json(l) for l in P.open()]


def test_no_personal_data():
    for f in (P, S):
        txt = f.read_text()
        assert not PII.search(txt), PII.search(txt).group(0)
    for c in cases():
        assert c.bill.hospital == "Hospital (name withheld)"


def test_arithmetic_consistent():
    for c in cases():
        g, s = c.gold, c.settlement
        assert abs(sum(d.recoverable_amount for d in g.deductions) - g.copay_on_recovered - g.total_recoverable) <= 1
        if s.claimed and s.paid:
            assert abs(s.claimed - s.paid - sum(d.amount for d in s.deductions)) <= 1, c.case_id
        for d in g.deductions:
            assert 0 <= d.recoverable_amount <= d.amount_deducted + 1
            assert (d.verdict == "valid") == (d.recoverable_amount == 0), c.case_id


def test_size_and_mix():
    cs = cases()
    verdicts = [d.verdict for c in cs for d in c.gold.deductions]
    assert len(cs) >= 30 and verdicts.count("valid") >= 20 and verdicts.count("invalid") >= 20
