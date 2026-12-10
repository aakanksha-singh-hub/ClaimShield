"""Deterministic rule engine: ground-truth audit of an insurer's deduction sheet.

Primary basis is always the policy's own wording (clauses in policies/*.yaml).
IRDAI/HLT/REG/CIR/151/06/2020 norms are reported only as regulatory notes with
status 'unverified-current' and never turn a verdict to 'invalid' (hard rule 2).

Order of computation (per policy wording):
  1. waiting periods (whole claim)
  2. line level: non-payable / subsumed items, room-rent cap, ICU cap, proportionate deduction
  3. disease sub-limit (whole claim, on admissible amount)
  4. co-pay (on admissible amount after 2 and 3)
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from .nonpayable import classify
from .schema import (
    Audit, Bill, Category, Clause, DeductionVerdict, Policy, Schedule, Settlement,
)

ROOT = Path(__file__).resolve().parents[2]
TOL = 1.0  # rupees
REG = "IRDAI/HLT/REG/CIR/151/06/2020"
REG_STATUS = "(status: unverified-current)"
AME_LIKE = {Category.doctor, Category.surgeon, Category.anaesthesia, Category.ot, Category.procedure,
            Category.consumables, Category.implants, Category.diagnostics, Category.ppe, Category.pharmacy}


class AmbiguousCase(ValueError):
    """Raised for inputs where the wording does not give an unambiguous answer."""


def rupee(x: float) -> float:
    """Round half up to whole rupees (insurer sheets are in whole rupees)."""
    return float(math.floor(x + 0.5))


def load_policy(policy_id: str) -> Policy:
    return Policy.model_validate(yaml.safe_load((ROOT / "policies" / f"{policy_id}.yaml").read_text()))


def cite(p: Policy, c: Clause | None) -> str:
    return f"{p.product} ({p.insurer}) {c.id}" if c else f"{p.product} ({p.insurer})"


# --------------------------------------------------------------------------- #
@dataclass
class LineRule:
    """Correct deduction for one bill line."""
    amount: float = 0.0
    reason: str = "payable"          # payable|non_payable|subsumed|room_excess|icu_excess|proportionate
    clause: Clause | None = None
    detail: str = ""
    cannot_determine: bool = False
    reg_notes: list[str] = field(default_factory=list)


@dataclass
class Computation:
    policy: Policy
    waiting: tuple[bool, Clause | None, str]   # applies, clause, explanation
    lines: dict[str, LineRule]
    room_cap: float
    icu_cap: float
    prop_ratio: float | None
    sublimit_cap: float | None
    sublimit_clause: Clause | None
    sublimit_ded: float
    copay_pct: float
    copay_clause: Clause | None
    copay_ded: float
    total_billed: float
    correct_payable: float
    reg_notes: list[str]


def cap(kind: str, value: float, mx: float | None, si: float) -> float:
    if kind == "none":
        return math.inf
    c = value * si if kind == "pct_si" else value
    return min(c, mx) if mx else c


def waiting_check(p: Policy, s: Schedule, b: Bill) -> tuple[bool, Clause | None, str]:
    for w in sorted(p.waiting_periods, key=lambda w: -w.days):
        if b.is_accident and w.accident_exempt:
            continue
        hit = (not w.applies_to) or (b.condition_key in w.applies_to) or ("ped" in w.applies_to and b.is_ped)
        if hit and s.policy_age_days < w.days:
            what = "pre-existing disease" if "ped" in w.applies_to else (
                "any illness" if not w.applies_to else b.condition_key.replace("_", " "))
            return True, w.clause, (f"Policy had {s.policy_age_days} days of continuous cover; {what} is excluded "
                                    f"for the first {w.days} days ({w.name.replace('_', ' ')}).")
    return False, None, ""


def compute(p: Policy, s: Schedule, b: Bill, db: str) -> Computation:
    si = s.sum_insured
    total = rupee(sum(l.amount for l in b.lines))
    reg: list[str] = []
    waiting = waiting_check(p, s, b)

    room_cap = cap(p.room_cap_type, p.room_cap_value, p.room_cap_max, si)
    icu_cap = cap(p.icu_cap_type, p.icu_cap_value, p.icu_cap_max, si)
    room_excess = b.room_rate_per_day > room_cap + 1e-9
    prop_on = (p.proportionate_deduction and room_excess
               and "no_proportionate_deduction" not in s.riders)
    ratio = (room_cap / b.room_rate_per_day) if room_excess else None
    has_icu = any(l.category == Category.icu for l in b.lines)
    if prop_on and has_icu and p.prop_on_icu_per_wording:
        raise AmbiguousCase("ICU line with room-rent excess under a wording whose proportionate clause "
                            "covers 'all other expenses' incl. ICU triggers - not generated.")

    lines: dict[str, LineRule] = {}
    for l in b.lines:
        r = LineRule()
        lst = classify(l.description)
        if lst == "I":
            r = LineRule(l.amount, "non_payable", p.non_payable_list_ref,
                         f"'{l.description.title()}' is on List I (items not covered).")
        elif lst in ("II", "III", "IV"):
            into = {"II": "room charges", "III": "procedure charges", "IV": "cost of treatment"}[lst]
            r = LineRule(l.amount, "subsumed", p.subsumed_list_ref,
                         f"'{l.description.title()}' is on List {lst}: subsumed into {into}, not separately payable.")
        elif l.category == Category.room:
            days = l.days or b.admission_days
            if room_excess:
                ex = rupee((b.room_rate_per_day - room_cap) * days)
                r = LineRule(ex, "room_excess", p.room_cap_clause,
                             f"Room rent Rs {b.room_rate_per_day:,.0f}/day exceeds the cap of Rs {room_cap:,.0f}/day "
                             f"for {days} day{'s' if days != 1 else ''}: Rs {ex:,.0f} is not payable.")
            else:
                r = LineRule(0, "payable", p.room_cap_clause, f"Room rent is within the cap of Rs {room_cap:,.0f}/day.")
        elif l.category == Category.icu:
            days = l.days or 1
            if b.icu_rate_per_day > icu_cap + 1e-9:
                ex = rupee((b.icu_rate_per_day - icu_cap) * days)
                r = LineRule(ex, "icu_excess", p.icu_cap_clause,
                             f"ICU charge Rs {b.icu_rate_per_day:,.0f}/day exceeds the cap of Rs {icu_cap:,.0f}/day: "
                             f"Rs {ex:,.0f} is not payable.")
            else:
                r = LineRule(0, "payable", p.icu_cap_clause,
                             f"ICU charges are within the ICU cap of Rs {icu_cap:,.0f}/day; the wording allows no "
                             f"proportionate deduction on ICU charges.")
                if room_excess:
                    r.reg_notes.append(f"{REG} para 7: proportionate deduction may not be applied to ICU charges {REG_STATUS}")
        elif l.category in AME_LIKE:
            in_ame = l.category.value in p.associate_medical_expenses
            if not room_excess:
                r = LineRule(0, "payable", p.room_cap_clause,
                             "Room rent was within the eligible limit, so no proportionate deduction applies.")
            elif "no_proportionate_deduction" in s.riders and in_ame:
                r = LineRule(0, "payable", p.riders.get("no_proportionate_deduction"),
                             "The No Proportionate Deduction optional cover deletes the proportionate deduction clause.")
            elif not in_ame:
                what = l.category.value.replace("ppe", "PPE kits").replace("ot", "OT charges")
                r = LineRule(0, "payable", p.prop_clause,
                             f"{what.capitalize()} are not part of the associate medical expenses subject to "
                             f"proportionate deduction under this policy.")
                if l.category == Category.pharmacy:
                    r.detail = "Cost of medicines/pharmacy is expressly excluded from proportionate deduction."
            else:
                amt = rupee(l.amount * (1 - ratio))
                det = (f"Room rent Rs {b.room_rate_per_day:,.0f}/day vs eligible Rs {room_cap:,.0f}/day: "
                       f"ratio {room_cap:,.0f}/{b.room_rate_per_day:,.0f}; proportionate deduction on this "
                       f"associate medical expense = Rs {amt:,.0f}.")
                r = LineRule(amt, "proportionate", p.prop_clause, det)
                if p.prop_needs_differential_billing == "stated":
                    if db == "no":
                        r = LineRule(0, "payable", p.db_clause or p.prop_clause,
                                     "The hospital does not follow differential billing by room category, so the "
                                     "policy says proportionate deduction does not apply.")
                    elif db == "unknown":
                        r.cannot_determine = True
                        r.detail = (f"Proportionate deduction of Rs {amt:,.0f} applies only if the hospital follows "
                                    f"differential billing by room category; this is not known. Ask the hospital "
                                    f"for its tariff by room category.")
                else:
                    if db == "no":
                        r.reg_notes.append(f"{REG} para 6: no proportionate deduction where the hospital does not "
                                           f"follow differential billing {REG_STATUS}")
                if l.category in (Category.consumables, Category.ppe, Category.implants, Category.diagnostics):
                    r.reg_notes.append(f"{REG} para 4: {l.category.value} may not be part of associate medical "
                                       f"expenses {REG_STATUS}")
        lines[l.line_id] = r
        reg += r.reg_notes

    line_total = sum(r.amount for r in lines.values())
    admissible = total - line_total

    # sub-limit
    sub_cap, sub_clause, sub_ded = None, None, 0.0
    for sl in p.sublimits:
        if sl.applies_to == b.condition_key:
            per = (sl.cap_value * s.sum_insured if sl.cap_type == "pct_si" else sl.cap_value)
            if sl.fixed_max:
                per = min(per, sl.fixed_max)
            n = max(1, b.eyes_operated) if sl.per == "eye" else 1
            sub_cap, sub_clause = rupee(per * n), sl.clause
            sub_ded = max(0.0, rupee(admissible - sub_cap))
    admissible -= sub_ded

    # co-pay
    pct, cp_clause = copay_pct(p, s, b, sub_cap is not None)
    cp = rupee(pct * admissible) if pct else 0.0
    payable = admissible - cp
    if waiting[0]:
        payable = 0.0
    return Computation(p, waiting, lines, room_cap, icu_cap, ratio, sub_cap, sub_clause, sub_ded,
                       pct, cp_clause, cp, total, payable, sorted(set(reg)))


def copay_pct(p: Policy, s: Schedule, b: Bill, has_sublimit: bool) -> tuple[float, Clause | None]:
    c = p.copay
    if not c:
        return 0.0, None
    if c.exempt_accident and b.is_accident:
        return 0.0, c.clause
    if c.exempt_sublimit and has_sublimit:
        return 0.0, c.clause
    if c.trigger == "always":
        return c.pct or 0.0, c.clause
    if c.trigger == "zone_mismatch":
        hit = s.zone_opted == "zone2" and s.treated_zone == "zone1"
        return (c.pct if hit else 0.0), c.clause
    if c.trigger == "opted":
        return s.copay_opted_pct, c.clause
    return 0.0, c.clause


# --------------------------------------------------------------------------- #
def judge(comp: Computation, st: Settlement, bill: Bill, sched: Schedule) -> Audit:
    p = comp.policy
    remaining = {k: v.amount for k, v in comp.lines.items()}
    cats = {l.line_id: l for l in bill.lines}
    insurer_noncopay = sum(d.amount for d in st.deductions if d.reason_code != "copay")
    out: list[DeductionVerdict] = []
    notes: list[str] = []  # only notes about deductions the insurer actually made
    for d in st.deductions:
        a = d.amount
        cd = False
        basis = "policy"
        if d.reason_code == "waiting_period":
            if comp.waiting[0]:
                c, clause, why = comp.total_billed, comp.waiting[1], comp.waiting[2]
            else:
                c = comp.total_billed - comp.correct_payable
                clause = next((w.clause for w in p.waiting_periods
                               if bill.condition_key in w.applies_to or not w.applies_to), None)
                why = (f"No waiting period applies: {'accidental injury is exempt; ' if bill.is_accident else ''}"
                       f"{sched.policy_age_days} days of continuous cover meets the policy's waiting periods for "
                       f"this condition. Only the deductions the policy allows (Rs {c:,.0f}, incl. co-pay) can be kept.")
        elif d.reason_code == "copay":
            c = rupee(comp.copay_pct * (comp.total_billed - insurer_noncopay)) if comp.copay_pct else 0.0
            clause = comp.copay_clause
            if comp.copay_pct:
                why = (f"Co-pay is {comp.copay_pct:.0%} of the admissible amount (Rs {comp.total_billed - insurer_noncopay:,.0f} "
                       f"after other deductions) = Rs {c:,.0f}, not of the billed amount.")
            else:
                why = _no_copay_reason(p, bill, comp)
        elif d.reason_code == "sublimit":
            ins_line = sum(x.amount for x in st.deductions if x.bill_line_id)
            c = max(0.0, rupee(comp.total_billed - ins_line - comp.sublimit_cap)) if comp.sublimit_cap is not None else 0.0
            clause = comp.sublimit_clause
            why = (f"Sub-limit is Rs {comp.sublimit_cap:,.0f} for this treatment, so Rs {c:,.0f} above it is not payable."
                   if comp.sublimit_cap is not None else "No sub-limit in this policy applies to this treatment.")
        else:
            lr = comp.lines.get(d.bill_line_id or "")
            if lr is None:
                c, clause, why, basis = 0.0, None, "Deduction refers to no bill line.", "arithmetic"
            else:
                c = remaining[d.bill_line_id]
                remaining[d.bill_line_id] = max(0.0, c - a)
                clause, why, cd = lr.clause, lr.detail, lr.cannot_determine
                notes += lr.reg_notes
                line = cats[d.bill_line_id]
                if lr.reason == "payable" and d.reason_code == "non_payable":
                    clause = p.non_payable_list_ref
                    why = (f"'{line.description.title()}' is not on the policy's non-payable or subsumed lists "
                           f"(Lists I-IV); it is a payable {line.category.value.replace('_', ' ')} item.")
                elif lr.reason == "payable" and d.reason_code in ("room_excess", "icu_excess") and line.category not in (Category.room, Category.icu):
                    why = f"This line is not room or ICU rent, so no room/ICU cap applies to it. " + why
                if c < lr.amount - TOL and c <= TOL:
                    why, basis = (f"This line was already deducted under another entry; a second deduction "
                                  f"of Rs {a:,.0f} is a double deduction."), "arithmetic"
                elif a > line.amount + TOL:
                    why, basis = (f"Deduction Rs {a:,.0f} exceeds the billed amount Rs {line.amount:,.0f}. " + why), "arithmetic"
                elif d.reason_code == lr.reason and abs(a - c) > TOL and c > TOL:
                    why, basis = (f"Correct amount is Rs {c:,.0f}, not Rs {a:,.0f}. " + why), "arithmetic"
        out.append(_verdict(p, d, a, c, clause, why, cd, basis))
    sum_rec = sum(v.recoverable_amount for v in out)
    total_rec = rupee(comp.correct_payable - st.paid)
    conf = "medium" if any(v.verdict == "cannot_determine" for v in out) else "high"
    return Audit(deductions=out, copay_on_recovered=rupee(sum_rec - total_rec), total_recoverable=total_rec,
                 regulatory_notes=sorted(set(notes)), confidence=conf)


def _no_copay_reason(p: Policy, b: Bill, comp: Computation) -> str:
    c = p.copay
    if c is None:
        return "This policy has no co-payment clause."
    if c.exempt_accident and b.is_accident:
        return "Co-pay does not apply to hospitalisation arising from an accident under this policy."
    if c.exempt_sublimit and comp.sublimit_cap is not None:
        return "Co-pay does not apply to treatments that have a sub-limit under this policy."
    if c.trigger == "zone_mismatch":
        return "Co-pay applies only when a Zone 2 insured is treated in Zone 1; that is not the case here."
    return "No co-payment was opted in the policy schedule."


def _verdict(p, d, a, c, clause, why, cd, basis) -> DeductionVerdict:
    if cd:
        v, rec = "cannot_determine", 0.0
    elif abs(a - c) <= TOL:
        v, rec = "valid", 0.0
    elif c <= TOL:
        v, rec = "invalid", a
    elif a > c:
        v, rec = "partially_valid", rupee(a - c)
    else:
        v, rec = "valid", 0.0
    if v == "valid" and basis == "arithmetic":
        basis = "policy"
    return DeductionVerdict(line_id=d.line_id, amount_deducted=a, verdict=v, basis=basis,
                            citation=cite(p, clause), recoverable_amount=rec, explanation=why.strip(),
                            correct_deduction=c)


def audit(policy: Policy, schedule: Schedule, bill: Bill, settlement: Settlement, db: str) -> Audit:
    return judge(compute(policy, schedule, bill, db), settlement, bill, schedule)
