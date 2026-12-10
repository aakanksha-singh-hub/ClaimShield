"""Invariants over the generated synthetic splits (run after scripts/04_generate_cases.py)."""
import json
from pathlib import Path

import pytest
import yaml

from claimshield.prompts import parse_output
from claimshield.rules import audit, load_policy
from claimshield.schema import Case

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "synthetic"
CFG = yaml.safe_load((ROOT / "configs" / "generator.yaml").read_text())
pytestmark = pytest.mark.skipif(not (DATA / "train.jsonl").exists(), reason="run 04_generate_cases.py first")


def load(split):
    return [Case.model_validate_json(l) for l in (DATA / f"{split}.jsonl").open()]


@pytest.fixture(scope="module")
def splits():
    return {s: load(s) for s in ("train", "val", "test")}


def test_heldout_policies_absent_from_train_and_val(splits):
    held = set(CFG["heldout_policies"])
    for s in ("train", "val"):
        assert not {c.policy_id for c in splits[s]} & held
    assert {c.policy_id for c in splits["test"]} >= held


def test_settlement_arithmetic_and_totals(splits):
    for cases in splits.values():
        for c in cases:
            st = c.settlement
            assert abs(st.claimed - sum(l.amount for l in c.bill.lines)) < 0.5
            assert abs(st.paid - (st.claimed - sum(d.amount for d in st.deductions))) < 0.5
            g = c.gold
            assert abs(g.total_recoverable - (sum(d.recoverable_amount for d in g.deductions) - g.copay_on_recovered)) <= 1
            assert g.copay_on_recovered >= 0 and g.total_recoverable >= 0


def test_gold_is_reproducible_from_engine(splits):
    pols = {}
    for c in splits["test"][:200] + splits["train"][:200]:
        p = pols.setdefault(c.policy_id, load_policy(c.policy_id))
        a = audit(p, c.schedule, c.bill, c.settlement, c.hospital_differential_billing)
        assert [(d.verdict, d.recoverable_amount) for d in a.deductions] == \
               [(d.verdict, d.recoverable_amount) for d in c.gold.deductions]


def test_min_correct_share(splits):
    rows = [d for c in splits["train"] for d in c.gold.deductions]
    share = sum(d.error_type == "correct_deduction" for d in rows) / len(rows)
    assert share >= CFG["min_correct_share"]


def test_no_month_boundary_ambiguity(splits):
    for cases in splits.values():
        for c in cases:
            p = load_policy(c.policy_id)
            for w in p.waiting_periods:
                if w.months and (c.bill.condition_key in w.applies_to or ("ped" in w.applies_to and c.bill.is_ped)):
                    assert not (w.months * 30 - 15 <= c.schedule.policy_age_days <= round(w.months * 30.44) + 15)


def test_sft_rows_parse(splits):
    for line in (DATA / "val_sft.jsonl").open():
        r = json.loads(line)
        out = parse_output(r["completion"])
        assert out is not None and "deductions" in out
        assert "GRIEVANCE:" in r["completion"]
        assert len(r["completion"].split("GRIEVANCE:")[1].split()) <= 150
