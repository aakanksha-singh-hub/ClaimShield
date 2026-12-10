"""Hand-computed checks for the rule engine. Arithmetic for each case is in the comments."""
import pytest

from claimshield.rules import AmbiguousCase, audit, load_policy
from claimshield.schema import Bill, BillLine, Deduction, Schedule, Settlement

NIA = load_policy("nia_mediclaim")
SBI = load_policy("sbig_as")
OIC = load_policy("oic_mediclaim")


def mk_bill(lines, **kw):
    base = dict(admission_days=4, diagnosis="dengue fever", condition_key="dengue")
    base.update(kw)
    return Bill(lines=[BillLine(line_id=f"B{i+1}", category=c, description=d, amount=a, days=dy)
                       for i, (c, d, a, dy) in enumerate(lines)], **base)


def mk_st(bill, deds):
    ds = [Deduction(line_id=f"D{i+1}", bill_line_id=b, amount=a, reason="", reason_code=r)
          for i, (b, a, r) in enumerate(deds)]
    claimed = sum(l.amount for l in bill.lines)
    return Settlement(claimed=claimed, deductions=ds, paid=claimed - sum(d.amount for d in ds))


def V(a):
    return [(d.verdict, d.recoverable_amount) for d in a.deductions]


# ---------------- New India Mediclaim: SI 3,00,000 -> room cap 1% = 3,000/day ----------------
# Room 5,000/day x 4 = 20,000. Ratio 3,000/5,000 = 0.6.
# Correct: room excess 2,000x4 = 8,000; surgeon 30,000 x 0.4 = 12,000;
# pharmacy, diagnostics, consumables: not associate medical expenses (cl. 3.2) -> 0.
NIA_LINES = [("room", "Room rent - deluxe", 20000, 4), ("surgeon", "Surgeon fee", 30000, None),
             ("pharmacy", "Medicines", 12000, None), ("diagnostics", "Lab and imaging", 8000, None),
             ("consumables", "IV CANNULA", 4000, None)]
NIA_DEDS = [("B1", 8000, "room_excess"), ("B2", 12000, "proportionate"),
            ("B3", 4800, "proportionate"), ("B4", 3200, "proportionate")]


def nia_case(db="yes", riders=()):
    b = mk_bill(NIA_LINES, room_rate_per_day=5000)
    s = Schedule(sum_insured=300000, policy_age_days=1000, riders=list(riders))
    return audit(NIA, s, b, mk_st(b, NIA_DEDS), db)


def test_room_cap_and_proportionate_on_ame_only():
    a = nia_case()
    assert V(a) == [("valid", 0), ("valid", 0), ("invalid", 4800), ("invalid", 3200)]
    # correct payable 74,000-20,000 = 54,000; paid 46,000 -> 8,000; no co-pay
    assert a.total_recoverable == 8000 and a.copay_on_recovered == 0
    assert "cl. 3.2" in a.deductions[2].citation


def test_differential_billing_unknown_is_cannot_determine():
    a = nia_case(db="unknown")
    assert V(a)[1] == ("cannot_determine", 0)
    assert a.total_recoverable == 8000 and a.confidence == "medium"


def test_no_differential_billing_policy_basis():
    a = nia_case(db="no")
    assert V(a)[1] == ("invalid", 12000) and a.deductions[1].basis == "policy"
    assert a.total_recoverable == 20000


def test_no_proportionate_rider():
    a = nia_case(riders=["no_proportionate_deduction"])
    assert V(a)[:2] == [("valid", 0), ("invalid", 12000)]
    assert "3.13" in a.deductions[1].citation


# ---------------- SBI Arogya Sanjeevani: SI 2,00,000 -> room cap min(4,000, 5,000) ----------------
# Room 6,000/day x 3 = 18,000 -> excess 6,000. Ratio 4,000/6,000.
# Surgeon 20,000 x 1/3 = 6,666.67 -> 6,667. Diagnostics 6,000 x 1/3 = 2,000 (valid per wording Note 2,
# regulatory note para 4). Pharmacy: medicines excepted -> 0.
# Total 54,000; insurer non-copay deductions 6,000+6,667+3,333+2,000 = 18,000 -> base 36,000.
SBI_LINES = [("room", "Room rent - single AC", 18000, 3), ("surgeon", "Surgeon fee", 20000, None),
             ("pharmacy", "Medicines", 10000, None), ("diagnostics", "Lab tests", 6000, None)]


def sbi_case(copay_amt):
    b = mk_bill(SBI_LINES, room_rate_per_day=6000, admission_days=3)
    s = Schedule(sum_insured=200000, policy_age_days=900)
    st = mk_st(b, [("B1", 6000, "room_excess"), ("B2", 6667, "proportionate"), ("B3", 3333, "proportionate"),
                   ("B4", 2000, "proportionate"), (None, copay_amt, "copay")])
    return audit(SBI, s, b, st, "yes")


def test_arogya_wording_prop_on_diagnostics_valid_with_regulatory_note():
    a = sbi_case(1800)  # 5% of 36,000
    assert V(a) == [("valid", 0), ("valid", 0), ("invalid", 3333), ("valid", 0), ("valid", 0)]
    assert any("para 4" in n and "unverified-current" in n for n in a.regulatory_notes)
    # correct: line deductions 14,667 -> admissible 39,333; co-pay 1,966.65 -> 1,967; payable 37,366.
    # paid 54,000 - 19,800 = 34,200 -> total recoverable 3,166 = 3,333 - 5% co-pay on it (167).
    assert a.total_recoverable == 3166 and a.copay_on_recovered == 167


def test_copay_on_billed_amount():
    a = sbi_case(2700)  # 5% of billed 54,000 instead of 36,000
    assert V(a)[4] == ("partially_valid", 900)


# ---------------- waiting periods ----------------
def simple(policy, key, age, accident=False, deds=None, si=300000):
    b = mk_bill([("room", "Room", 8000, 4), ("surgeon", "Surgeon", 25000, None), ("pharmacy", "Medicines", 7000, None)],
                room_rate_per_day=2000, condition_key=key, diagnosis=key, is_accident=accident)
    s = Schedule(sum_insured=si, policy_age_days=age)
    return audit(policy, s, b, mk_st(b, deds or [(None, 40000, "waiting_period")]), "yes")


def test_waiting_period_applies():
    assert V(simple(NIA, "hernia", 400)) == [("valid", 0)]  # 24-month list, 400 < 730 days


def test_waiting_period_misapplied():
    a = simple(NIA, "hernia", 800)  # past 24 months; no co-pay for NIA (zone not mismatched)
    assert V(a) == [("invalid", 40000)] and a.total_recoverable == 40000


def test_waiting_misapplied_with_copay_is_partial():
    a = simple(SBI, "hernia", 800)  # SBI 5% co-pay still applies: 2,000 -> recover 38,000
    assert V(a) == [("partially_valid", 38000)] and a.total_recoverable == 38000


def test_initial_waiting_exempts_accident():
    assert V(simple(NIA, "fracture", 10, accident=True))[0][0] == "invalid"
    assert V(simple(NIA, "fracture", 10, accident=False))[0][0] == "valid"


def test_nia_90_day_cardiac():
    assert V(simple(NIA, "cardiac", 60))[0][0] == "valid"
    assert V(simple(SBI, "cardiac", 60))[0][0] == "partially_valid"  # AS: only 30-day initial wait


# ---------------- sub-limits and co-pay exemptions ----------------
def test_cataract_sublimit_and_nia_copay_exempt():
    # NIA SI 2,00,000: 20% = 40,000 < 50,000 -> cap 40,000 for one eye. Bill 60,000 -> 20,000 over.
    b = mk_bill([("procedure", "Phaco + IOL package", 52000, None), ("pharmacy", "Medicines", 8000, None)],
                condition_key="cataract", diagnosis="cataract", eyes_operated=1, admission_days=1)
    s = Schedule(sum_insured=200000, policy_age_days=900, zone_opted="zone2", treated_zone="zone1")
    st = mk_st(b, [(None, 20000, "sublimit"), (None, 8000, "copay")])
    a = audit(NIA, s, b, st, "yes")
    assert V(a) == [("valid", 0), ("invalid", 8000)]  # co-pay not applicable to sub-limited treatment
    assert a.total_recoverable == 8000


def test_wrong_sublimit_arogya():
    # SBI SI 3,00,000: min(75,000, 40,000) = 40,000. Insurer used 30,000 cap -> deducted 30,000 instead of 20,000.
    b = mk_bill([("procedure", "Phaco + IOL package", 60000, None)], condition_key="cataract",
                diagnosis="cataract", eyes_operated=1, admission_days=1)
    s = Schedule(sum_insured=300000, policy_age_days=900)
    st = mk_st(b, [(None, 30000, "sublimit"), (None, 1500, "copay")])
    a = audit(SBI, s, b, st, "yes")
    assert V(a)[0] == ("partially_valid", 10000)
    assert V(a)[1] == ("valid", 0)  # 5% of insurer base 30,000


def test_zone_copay_applies():
    b = mk_bill([("room", "Room", 8000, 4), ("surgeon", "Surgeon", 32000, None)], room_rate_per_day=2000)
    s = Schedule(sum_insured=300000, policy_age_days=900, zone_opted="zone2", treated_zone="zone1")
    a = audit(NIA, s, b, mk_st(b, [(None, 8000, "copay")]), "yes")
    assert V(a) == [("valid", 0)]  # 20% of 40,000


# ---------------- non-payable, arithmetic ----------------
def test_non_payable_lists():
    b = mk_bill([("room", "Room", 8000, 4), ("non_medical", "ATTENDANT CHARGES", 1200, None),
                 ("non_medical", "ADMISSION KIT", 800, None), ("consumables", "IV CANNULA", 900, None)],
                room_rate_per_day=2000)
    s = Schedule(sum_insured=300000, policy_age_days=900)
    st = mk_st(b, [("B2", 1200, "non_payable"), ("B3", 800, "non_payable"), ("B4", 900, "non_payable")])
    a = audit(NIA, s, b, st, "yes")
    assert V(a) == [("valid", 0), ("valid", 0), ("invalid", 900)]
    assert "List I" in a.deductions[0].citation and "II-IV" in a.deductions[1].citation


def test_double_deduction_and_excess():
    b = mk_bill([("room", "Room", 8000, 4), ("non_medical", "ATTENDANT CHARGES", 1200, None)], room_rate_per_day=2000)
    s = Schedule(sum_insured=300000, policy_age_days=900)
    a = audit(NIA, s, b, mk_st(b, [("B2", 1200, "non_payable"), ("B2", 1200, "non_payable")]), "yes")
    assert V(a) == [("valid", 0), ("invalid", 1200)] and a.deductions[1].basis == "arithmetic"


def test_arithmetic_error_partial():
    a = nia_case()
    b = mk_bill(NIA_LINES, room_rate_per_day=5000)
    s = Schedule(sum_insured=300000, policy_age_days=1000)
    a = audit(NIA, s, b, mk_st(b, [("B1", 9800, "room_excess")]), "yes")  # correct 8,000
    assert V(a) == [("partially_valid", 1800)] and a.deductions[0].basis == "arithmetic"


# ---------------- ICU ----------------
def test_prop_on_icu_invalid_for_nia_with_note():
    # ICU cap 2% of 3,00,000 = 6,000/day; ICU 5,500/day x 2 within cap.
    b = mk_bill([("room", "Room", 15000, 3), ("icu", "ICU charges", 11000, 2), ("surgeon", "Surgeon", 20000, None)],
                room_rate_per_day=5000, icu_rate_per_day=5500, admission_days=5)
    s = Schedule(sum_insured=300000, policy_age_days=900)
    a = audit(NIA, s, b, mk_st(b, [("B2", 4400, "proportionate")]), "yes")
    assert V(a) == [("invalid", 4400)]
    assert any("para 7" in n for n in a.regulatory_notes)


def test_arogya_icu_with_room_excess_is_rejected_as_ambiguous():
    b = mk_bill([("room", "Room", 18000, 3), ("icu", "ICU", 9000, 1)], room_rate_per_day=6000, icu_rate_per_day=9000)
    with pytest.raises(AmbiguousCase):
        audit(SBI, Schedule(sum_insured=200000, policy_age_days=900), b, mk_st(b, []), "yes")


def test_oriental_no_db_clause_gives_regulatory_note_only():
    # OIC SI 4,00,000 -> 1% = 4,000/day; room 8,000/day -> ratio 0.5; surgeon 30,000 -> 15,000 (valid per wording)
    b = mk_bill([("room", "Room", 16000, 2), ("surgeon", "Surgeon", 30000, None)], room_rate_per_day=8000, admission_days=2)
    s = Schedule(sum_insured=400000, policy_age_days=900)
    a = audit(OIC, s, b, mk_st(b, [("B1", 8000, "room_excess"), ("B2", 15000, "proportionate")]), "no")
    assert V(a) == [("valid", 0), ("valid", 0)]
    assert any("para 6" in n for n in a.regulatory_notes)
