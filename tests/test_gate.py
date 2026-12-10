import json

from claimshield.gate import completion_ok, prompt_ok

GOLD = json.dumps({"deductions": [{"line_id": "D1", "amount_deducted": 4200, "verdict": "invalid", "basis": "policy",
                                   "citation": "X (Y) cl. 3.2", "recoverable_amount": 4200, "explanation": "a"}],
                   "copay_on_recovered": 0, "total_recoverable": 4200}) + "\n\nGRIEVANCE:\nPlease pay."


def test_rewritten_explanation_accepted():
    new = GOLD.replace('"explanation": "a"', '"explanation": "फार्मेसी पर आनुपातिक कटौती लागू नहीं"')
    assert completion_ok(GOLD, new) == (True, "ok")


def test_changed_amount_rejected():
    assert completion_ok(GOLD, GOLD.replace('"recoverable_amount": 4200', '"recoverable_amount": 4000'))[0] is False


def test_translated_verdict_rejected():
    assert completion_ok(GOLD, GOLD.replace('"invalid"', '"अमान्य"'))[0] is False


def test_prompt_numbers_and_ids():
    orig = "[cl. 3.2] Room 5,000/day\nB1 | room | 20,000\nD1 | B1 | 8,000"
    assert prompt_ok(orig, "[cl. 3.2] कमरा 5000 प्रति दिन\nB1 कमरा 20000\nD1 B1 8000")[0]
    assert not prompt_ok(orig, "[cl. 3.2] Room 5,000/day\nB1 | room | 2,000\nD1 | B1 | 8,000")[0]
    assert not prompt_ok(orig, "Room 5,000/day\nB1 | room | 20,000\nD1 | B1 | 8,000")[0]
