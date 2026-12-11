"""Render release/submission.md (the HackCulture draft) from results/metrics.json and data stats.

Every number in the draft comes from a file, so the draft cannot drift from the released results.
  .venv/bin/python scripts/13_submission.py
"""
from __future__ import annotations

import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
RCFG = yaml.safe_load((ROOT / "configs/release.yaml").read_text())
REL = RCFG["release_system"]
OTHER = "claimshield" if REL == "followup" else "followup"
VNAME = {"claimshield": "v1", "followup": "v2"}
LABEL = {"base": "Qwen3.5-4B base, zero-shot", "base3shot": "Qwen3.5-4B base, 3-shot",
         "reference": "Qwen3.5-397B (hosted), zero-shot", "pilot": "ClaimShield pilot (1 epoch, 1,000 rows)",
         "claimshield": "ClaimShield v1 (main run)", "followup": "ClaimShield v2 (follow-up run)"}
LABEL[REL] = f"**{LABEL[REL]}, released**"


def j(p):
    return json.loads((ROOT / p).read_text())


def inr(x):
    """Indian digit grouping: 732009 -> 7,32,009."""
    s = f"{x:.0f}"
    head, tail = s[:-3], s[-3:]
    while len(head) > 2:
        tail = head[-2:] + "," + tail
        head = head[:-2]
    return (head + "," + tail) if head else tail


def pct(x):
    return "n/a" if x is None or x != x else f"{x * 100:.1f}%"


def f3(x):
    return "n/a" if x is None or x != x else f"{x:.3f}"


def pv(p):
    return f"{p:.0e}".replace("e-0", "e-") if p < 0.001 else f"{p:.2g}"


def table(mets, split, systems):
    out = ["| System | Cases | Verdict macro-F1 [95% CI] | Fully correct deductions [95% CI] | Total recoverable MAE (Rs) | "
           "Cases fully correct |", "|---|---|---|---|---|---|"]
    for s in systems:
        r = mets.get(f"{s}/{split}")
        if not r:
            continue
        su, ci = r["summary"], r.get("ci95", {})
        f1ci = ci.get("verdict_macro_f1", [float("nan")] * 2)
        fcci = ci.get("deduction_fully_correct", [float("nan")] * 2)
        out.append(f"| {LABEL[s]} | {su['cases']} | {f3(su['verdict_macro_f1'])} [{f3(f1ci[0])}, {f3(f1ci[1])}] | "
                   f"{pct(su['deduction_fully_correct'])} [{pct(fcci[0])}, {pct(fcci[1])}] | "
                   f"{su['total_recoverable_mae']:,.0f} | {pct(su['case_fully_correct'])} |")
    return "\n".join(out)


def mc(m, split, s=REL):
    t = m["mcnemar_vs_base"].get(f"{s}_vs_base/{split}")
    if not t:
        return "no paired test yet"
    return (f"right where the base model is wrong on {t['a_wrong_b_right']} deductions, the reverse on "
            f"{t['a_right_b_wrong']} (exact McNemar p = {pv(t['p_value'])})")


def main():
    m = j("results/metrics.json")
    mets = m["metrics"]
    aw, blind, third = j("data/awards/stats.json"), j("data/awards_blind/stats.json"), j("data/awards_third/stats.json")
    awards = [json.loads(l) for l in (ROOT / "data/awards/awards.jsonl").open()]
    set_aside = sum(d["verdict"] != "valid" for c in awards for d in c["gold"]["deductions"])
    rupees = sum(c["gold"]["total_recoverable"] for c in awards)
    tr, fu = j("data/adaption/final_train_stats.json"), j("data/adaption/final_followup_stats.json")
    gate = j("data/adaption/gate_adapt_train.json")["reasons"]
    inv = j("data/adaption/invented_reasons_curation.json")["curated_kept"]
    g = lambda s, sp, k: (mets.get(f"{s}/{sp}") or {}).get("summary", {}).get(k)  # noqa: E731
    sysorder = ["base", "base3shot", "reference", "pilot", "claimshield", "followup"]
    h2h = m.get("mcnemar_v2_vs_v1", {}).get("followup_vs_claimshield/awards2")

    hi_r, hi_b = g(REL, "test_hi", "deduction_fully_correct"), g("base", "test_hi", "deduction_fully_correct")
    hindi = (f" Hindi slice ({(mets.get(f'{REL}/test_hi') or {}).get('summary', {}).get('cases')} cases): fully correct "
             f"{pct(hi_r)} vs base {pct(hi_b)}.") if hi_r is not None and hi_b is not None else ""
    rb, bb = (lambda k: g(REL, "awards2", k)), (lambda k: g("base", "awards2", k))
    tt = m.get("total_error_vs_base", {}).get(f"{REL}_vs_base/awards2")
    tot_txt = (f"; lower on {tt['b_better']} of the {tt['cases']} awards whose total can be scored, higher on "
               f"{tt['b_worse']}; paired Wilcoxon p = {tt['wilcoxon_p']:.2f}, a test we added after seeing the results"
               ) if tt else ""
    f3, b3 = (lambda k: g(REL, "awards3", k)), (lambda k: g("base", "awards3", k))
    t3 = m.get("total_error_vs_base", {}).get(f"{REL}_vs_base/awards3")
    fresh = (
        f"On a fresh set of {third['cases']} real awards, collected after the model was released and labelled before any "
        f"model saw them, the released model gets {pct(f3('deduction_fully_correct'))} of deductions fully correct vs "
        f"{pct(b3('deduction_fully_correct'))} for the base model ({mc(m, 'awards3').split('(')[-1].rstrip(')')}), level "
        f"with the hosted 397B reference ({pct(g('reference', 'awards3', 'deduction_fully_correct'))}), and its error on "
        f"the case total falls from Rs {b3('total_recoverable_mae'):,.0f} to Rs {f3('total_recoverable_mae'):,.0f}"
        + (f" (paired Wilcoxon p = {t3['wilcoxon_p']:.1g})" if t3 else "") + ". ") if f3("deduction_fully_correct") is not None else ""
    plain = (
        f"What this shows, plainly: on exact synthetic labels the fine-tuned 4B goes from "
        f"{pct(g('base', 'test', 'deduction_fully_correct'))} to {pct(g(REL, 'test', 'deduction_fully_correct'))} fully "
        f"correct deductions. Real awards are much harder, and many turn on \"reasonable and customary\" judgments no "
        f"policy clause settles. " + fresh + f"On the earlier, smaller blind set the released model is not distinguishable from the base model per "
        f"deduction ({mc(m, 'awards2').split('(')[-1].rstrip(')')}); its per-line rupee accuracy is lower "
        f"({pct(rb('rupee_accuracy'))} vs {pct(bb('rupee_accuracy'))}), while its error on the case total is lower "
        f"(Rs {rb('total_recoverable_mae'):,.0f} vs Rs {bb('total_recoverable_mae'):,.0f}{tot_txt}) and it gets more whole cases "
        f"right ({pct(rb('case_fully_correct'))} vs {pct(bb('case_fully_correct'))}). The hosted 397B reference is "
        f"nominally ahead per deduction there ({pct(g('reference', 'awards2', 'deduction_fully_correct'))}). Every per-row prediction, the scorer and the confusion "
        f"matrices ship with the release.")
    lp = ROOT / "release/links.json"
    links = json.loads(lp.read_text()) if lp.exists() else {}
    L = lambda k: links.get(k) or "TODO"  # noqa: E731
    md = f"""# HackCulture submission draft: ClaimShield

> Generated by `scripts/13_submission.py` from `results/metrics.json`; do not hand-edit numbers. Draft for the
> human to paste and submit. Submissions cannot be edited afterwards: check every link in a private window first.

## Project name
ClaimShield

## Idea description

Indian health insurers often pay less than the hospital bill. The settlement letter lists deductions such as
"room rent above limit", "proportionate deduction" or "non-payable item", and most policyholders cannot tell
which of them their policy actually allows. In {aw['cases']} published Insurance Ombudsman awards we rebuilt line by
line, the Ombudsman set aside {set_aside} of {aw['deductions']} deductions, worth Rs {inr(rupees)}. Each reversal
needed a complaint and a hearing.

ClaimShield is a 4B open-weights model that audits each deduction. Given the policy terms, the bill and the
insurer's deduction sheet, it returns a JSON audit: valid, invalid, partly valid or cannot-determine for every line,
the policy clause, and the exact rupees recoverable. It then drafts a short grievance in English or Hindi.

No dataset of Indian claim-deduction audits existed, so we built one. A rule engine encodes 8 real policy wordings
clause by clause and labels synthetic settlements exactly; they carry 15 kinds of seeded insurer error, and most
deductions are correct, so the model cannot learn "always invalid". **Adaptive Data by Adaption** rewrote prompts
and explanations under a Blueprint; a label gate kept the original wherever a rewrite changed a verdict or an
amount ({gate['labels_changed']:,} rows). Invent supplied {inv} curated insurer phrasings and Translate produced
{tr['hindi']} Hindi grievances. **AutoScientist by Adaption** fine-tuned Qwen3.5-4B (v1, {tr['rows']:,} rows).
Real awards showed that v1's errors came from the *shape* of real disputes (lumped bill heads, terse reasons), so a
follow-up run (v2) added {fu['award_rows']:,} engine-labelled award-style cases. A blind set of {blind['cases']}
further awards, labels frozen before any local model was scored on it, was used once to choose the released model.

Explainer and draft-writer, not legal or financial advice.

## Headline results

**Synthetic held-out test** (fixed 200-case subset, half from policies never seen in training; exact labels; the
Cases column gives each system's n):

{table(mets, "test", ["base", "base3shot", "reference", "claimshield", "followup"])}

The released model is {mc(m, "test")}.{hindi}

**Real Ombudsman awards, fresh set** ({third['cases']} cases, {third['deductions']} deductions; 2012-16 books and the April 2021 compilation; collected after release; labels frozen before any model was run; used for nothing else):

{table(mets, "awards3", sysorder)}

The released model is {mc(m, "awards3")}.

**Real Ombudsman awards, blind set** ({blind['cases']} cases, {blind['deductions']} deductions; labels frozen before scoring; used once, to pick the model):

{table(mets, "awards2", sysorder)}

The released model is {mc(m, "awards2")}.{f" Head-to-head, v2 vs v1: v1 wrong / v2 right on {h2h['a_wrong_b_right']}, the reverse on {h2h['a_right_b_wrong']} (p = {pv(h2h['p_value'])})." if h2h else ""}

**Real Ombudsman awards, development set** ({aw['cases']} cases, {aw['deductions']} deductions; v1's errors here shaped
v2's training data, so v2's number is optimistic):

{table(mets, "awards", sysorder)}

{plain}

## Links
- Hugging Face model: {L('hf_model')}
- Hugging Face dataset: {L('hf_dataset')}
- Hugging Face demo Space: {L('hf_space')}
- Kaggle model: {L('kaggle_model')}
- Kaggle dataset: {L('kaggle_dataset')}
- Kaggle notebook: {L('kaggle_notebook')}
- Project repository: {L('github')}

## Supporting resources
- Website (a red-pen audit of a real award; every figure built from the released results): {L('website')}
{('- Video: ' + links['video'] + chr(10)) if links.get('video') else ''}- Visualize boards (Adaption web app; screenshots in `release/visualize/`):
  - Training data (coverage by policy, regulatory-note conflicts): {L('visualize_train')}
  - Before and after training, synthetic tests (base vs v2 by error type, rupee error by language): {L('visualize_tests')}
  - Real Ombudsman awards, fresh set (all five systems): {L('visualize_awards')}
- Adaptive Data quality grades: train A→A (9.0→9.1), Invent C→C (6.0→6.3), pilot B→A.
- Results with CIs and per-error-type tables: `release/results.md`; confusion matrices: `release/confusion.md`.

## Adaption tools used
Adaptive Data (Blueprint via adapt, Invent a Dataset, Translate/Expand to Hindi, quality evaluation), AutoScientist
(pilot, main run v1, follow-up run v2; LoRA on Qwen3.5-4B), Visualize (three published boards: training data, synthetic
tests and real awards; steps in `scripts/07_visualize_checklist.md`).
"""
    (ROOT / "release/submission.md").write_text(md)
    print("wrote release/submission.md; released system:", REL, VNAME[REL])


if __name__ == "__main__":
    main()
