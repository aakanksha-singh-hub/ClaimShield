"""Prompt template shared by training data, evaluation and every baseline."""
from __future__ import annotations

import json
import re

from .nonpayable import LIST_I, LIST_II, LIST_III, LIST_IV
from .rules import load_policy
from .schema import DISCLAIMER, Audit, Case, Policy

SYSTEM = (
    "You are ClaimShield, an auditor of Indian health-insurance claim settlements. For every deduction in the "
    "insurer's sheet, decide if it is valid, invalid, partially_valid or cannot_determine under the POLICY TERMS "
    "given (the policy wording is the primary basis; IRDAI 2020 proportionate-deduction norms are only regulatory "
    "notes with status unverified-current). Compute the rupees recoverable exactly. Output the JSON audit first, "
    "then 'GRIEVANCE:' and a short draft letter (max 150 words). " + DISCLAIMER
)

OUTPUT_SPEC = (
    'JSON keys: deductions[{line_id, amount_deducted, verdict (valid|invalid|partially_valid|cannot_determine), '
    'basis (policy|regulatory_note|arithmetic|none), citation, recoverable_amount, explanation}], '
    'copay_on_recovered, total_recoverable (= sum of recoverable_amount - copay_on_recovered), '
    'regulatory_notes[], confidence (high|medium|low).'
)


def _pct(x):
    return f"{x * 100:g}%"


def policy_terms(p: Policy, case: Case) -> str:
    t = [f"Policy: {p.product} - {p.insurer} (UIN {p.uin})"]
    def cap(kind, v, mx):
        if kind == "pct_si":
            return f"{_pct(v)} of sum insured per day" + (f", max Rs {mx:,.0f}/day" if mx else "")
        return f"Rs {v:,.0f}/day"
    t.append(f"[{p.room_cap_clause.id}] Room rent, boarding & nursing: up to {cap(p.room_cap_type, p.room_cap_value, p.room_cap_max)}.")
    t.append(f"[{p.icu_cap_clause.id}] ICU/ICCU: up to {cap(p.icu_cap_type, p.icu_cap_value, p.icu_cap_max)}.")
    if p.proportionate_deduction:
        if p.prop_on_icu_per_wording:
            t.append(f"[{p.prop_clause.id}] If room/ICU rate exceeds the limit, all other expenses except cost of "
                     f"medicines are paid in the proportion eligible rate / actual rate per day.")
        else:
            ame = ", ".join(c.replace("ot", "operation theatre") for c in p.associate_medical_expenses)
            t.append(f"[{p.prop_clause.id}] Proportionate deduction (eligible/actual room rent) applies only to "
                     f"associate medical expenses: {ame}. Not applicable to pharmacy, consumables, implants/devices, "
                     f"diagnostics.")
            if p.prop_needs_differential_billing == "stated":
                t.append(f"[{(p.db_clause or p.prop_clause).id}] Not applied where the hospital does not follow "
                         f"differential billing by room category.")
    if p.copay:
        c = p.copay
        if c.trigger == "always":
            t.append(f"[{c.clause.id}] Co-payment {_pct(c.pct)} of the admissible claim amount on every claim.")
        elif c.trigger == "zone_mismatch":
            t.append(f"[{c.clause.id}] Co-payment {_pct(c.pct)} of admissible claim only if a Zone 2 insured is "
                     f"treated in Zone 1; not for accident hospitalisation or treatments with a sub-limit.")
        else:
            t.append(f"[{c.clause.id}] Voluntary co-payment (as opted in schedule) on each admissible claim.")
    for s in p.sublimits:
        t.append(f"[{s.clause.id}] {s.name.title()}: up to {_pct(s.cap_value)} of sum insured or Rs "
                 f"{s.fixed_max:,.0f}, whichever is lower, per {s.per}.")
    for w in p.waiting_periods:
        what = ("any illness (accidents exempt)" if not w.applies_to else
                "pre-existing diseases" if "ped" in w.applies_to else
                ", ".join(x.replace("_", " ") for x in w.applies_to) + (" (accidents exempt)" if w.accident_exempt else ""))
        period = f"{w.months} months (~{round(w.months * 30.44):,} days)" if w.months else f"{w.days} days"
        t.append(f"[{w.clause.id}] Waiting period {period}: {what}.")
    for name, c in p.riders.items():
        if name in case.schedule.riders:
            t.append(f"[{c.id}] Rider opted: {name.replace('_', ' ')} - proportionate deduction clause deleted.")
    t.append(f"[{p.non_payable_list_ref.id}] Not covered (List I): " + ", ".join(x.title() for x in LIST_I) + ".")
    t.append(f"[{p.subsumed_list_ref.id}] Not separately payable - subsumed (Lists II-IV): "
             + ", ".join(x.title() for x in LIST_II + LIST_III + LIST_IV) + ".")
    return "\n".join(t)


def render_input(case: Case, p: Policy | None = None) -> str:
    p = p or load_policy(case.policy_id)
    s, b, st = case.schedule, case.bill, case.settlement
    sched = [f"Sum insured: Rs {s.sum_insured:,.0f}", f"Continuous cover at admission: {s.policy_age_days} days"]
    if s.declared_ped:
        sched.append("Declared pre-existing disease: " + "; ".join(s.declared_ped))
    if s.zone_opted:
        sched.append(f"Zone opted: {s.zone_opted}; treated in: {s.treated_zone}")
    if s.copay_opted_pct:
        sched.append(f"Voluntary co-payment opted: {_pct(s.copay_opted_pct)}")
    if s.riders:
        sched.append("Riders: " + ", ".join(s.riders))
    bill = [f"Claim reference: CS-{case.case_id}",
            f"Hospital: {b.hospital}; admitted {b.admission_days} days; diagnosis: {b.diagnosis}"
            + (f"; procedure: {b.procedure}" if b.procedure else "")
            + ("; accident: yes" if b.is_accident else "") + ("; relates to declared PED: yes" if b.is_ped else ""),
            f"Room occupied: {b.room_type}" + (f" @ Rs {b.room_rate_per_day:,.0f}/day" if b.room_rate_per_day else "")
            + (f"; ICU @ Rs {b.icu_rate_per_day:,.0f}/day" if b.icu_rate_per_day else ""),
            "line_id | category | description | amount (Rs) | days"]
    bill += [f"{l.line_id} | {l.category.value} | {l.description} | {l.amount:,.0f} | {l.days or ''}" for l in b.lines]
    bill.append(f"Total billed: Rs {st.claimed:,.0f}")
    sett = ["line_id | bill line | amount deducted (Rs) | insurer's reason"]
    sett += [f"{d.line_id} | {d.bill_line_id or 'whole claim'} | {d.amount:,.0f} | {d.reason}" for d in st.deductions]
    sett.append(f"Amount paid: Rs {st.paid:,.0f}")
    lang = "Hindi (simple Hindi)" if case.language == "hi" else "English"
    return (f"POLICY TERMS\n{policy_terms(p, case)}\n\nPOLICY SCHEDULE\n" + "\n".join(sched)
            + f"\n\nHOSPITAL BILL\n" + "\n".join(bill)
            + f"\n\nINSURER DEDUCTION SHEET\n" + "\n".join(sett)
            + f"\n\nHospital follows differential billing by room category: {case.hospital_differential_billing}"
            + f"\nGrievance language: {lang}\n\n{OUTPUT_SPEC}")


def gold_json(a: Audit) -> dict:
    d = a.model_dump(exclude={"deductions": {"__all__": {"correct_deduction", "error_type"}}})
    for x in d["deductions"]:
        for k in ("amount_deducted", "recoverable_amount"):
            x[k] = int(x[k])
    d["copay_on_recovered"] = int(d["copay_on_recovered"])
    d["total_recoverable"] = int(d["total_recoverable"])
    return d


def grievance(case: Case, p: Policy | None = None) -> str:
    p = p or load_policy(case.policy_id)
    g = case.gold
    bad = [d for d in g.deductions if d.verdict in ("invalid", "partially_valid")]
    unk = [d for d in g.deductions if d.verdict == "cannot_determine"]
    if not bad and not unk:
        return ("No grievance needed: every deduction matches the policy terms. Keep the settlement letter and "
                "policy for your records.")
    lines = [f"To the Grievance Officer, {p.insurer}",
             f"Subject: Review of partial settlement - {p.product}, claim at {case.bill.hospital}",
             f"The settlement paid Rs {case.settlement.paid:,.0f} against a bill of Rs {case.settlement.claimed:,.0f}. "
             "I request review of these deductions:"]
    for d in bad[:4]:
        lines.append(f"- {d.line_id}: Rs {d.amount_deducted:,.0f} deducted; Rs {d.recoverable_amount:,.0f} is not "
                     f"supported by {d.citation.split(') ')[-1]}.")
    for d in unk[:2]:
        lines.append(f"- {d.line_id}: please confirm whether the hospital follows differential billing; if not, "
                     f"Rs {d.amount_deducted:,.0f} is not deductible.")
    if g.total_recoverable > 0:
        lines.append(f"Please pay the balance of Rs {g.total_recoverable:,.0f}, giving reference to specific policy "
                     f"terms for any deduction you maintain (IRDAI Master Circular 2024, Ch. I para 17(b)).")
    lines.append("Regards, Policyholder")
    out = "\n".join(lines)
    words = out.split()
    return " ".join(words[:150]) if len(words) > 150 else out


def render_output(case: Case) -> str:
    return json.dumps(gold_json(case.gold), ensure_ascii=False) + "\n\nGRIEVANCE:\n" + (case.grievance or grievance(case))


def parse_output(text: str) -> dict | None:
    """Extract the first JSON object from a model completion."""
    m = re.search(r"\{.*\}", text.split("GRIEVANCE:")[0], re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except json.JSONDecodeError:
        return None
