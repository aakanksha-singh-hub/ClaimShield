---
license: cc-by-4.0
language: [en, hi]
tags: [insurance, india, health-insurance, claims, audit, synthetic, adaption]
size_categories: [1K<n<10K]
---

# ClaimShield claim-deduction audits

> Explainer and draft-writer, not legal or financial advice. Verify with your policy document, insurer, or the Insurance Ombudsman.

**Links:** [Model](https://huggingface.co/aakanksha0205/claimshield-qwen3.5-4b) · [Dataset](https://huggingface.co/datasets/aakanksha0205/claimshield-claim-audits) · [Demo Space](https://huggingface.co/spaces/aakanksha0205/claimshield-demo) · [Website](https://claimshield-ai.netlify.app) · [Kaggle notebook](https://www.kaggle.com/code/aakankshasingh02/claimshield-audit-20-real-ombudsman-cases) · [Code](https://github.com/aakanksha-singh-hub/ClaimShield)

To our knowledge this is the first open dataset of **Indian health-insurance claim-deduction audits**. Each case has three inputs:
the relevant policy terms (from a real public policy wording), a hospital bill, and the insurer's deduction sheet.
The target is a per-deduction audit with an exact verdict, clause citation, recoverable rupees and a grievance
letter.

## Files

| File | Rows | What |
|---|---|---|
| `synthetic/train.jsonl`, `train_sft.jsonl` | 3,000 cases / 16,022 deductions | structured cases + prompt/completion |
| `synthetic/val*.jsonl` | 300 | validation |
| `synthetic/test*.jsonl` | 500 | held-out test; 2 policies never in train |
| `synthetic/test_hi*.jsonl` | 100 | Hindi grievance slice of the test set |
| `synthetic/train_award*.jsonl`, `val_award*.jsonl` | 1,500 / 150 cases | **award-style** synthetic cases (lumped bill heads, terse reasons, trimmed terms); engine-labelled |
| `adaption/final_train.jsonl` | 3,749 | the exact AutoScientist training file of v1, after Adaptive Data and the gate |
| `adaption/final_followup.jsonl` | 5,249 | the exact training file of v2: v1's rows plus the award-style rows |
| `awards/awards*.jsonl` | 35 cases / 96 deductions | **real-world** development/test set from Insurance Ombudsman awards, pseudonymised |
| `awards_blind/awards*.jsonl` | 29 cases / 45 deductions | **real-world blind** test set, different awards, pseudonymised; built before v2 was scored |
| `awards_third/awards*.jsonl` | 43 cases / 91 deductions | **real-world fresh** test set (2012-16 books and April 2021 compilation), pseudonymised; built after release, labels frozen before any model was run |
| `policies/*.yaml` | 8 | machine-grounded policy parameters (every excerpt matched against the PDF text; human sign-off checklist in each file) with clause ids and short excerpts, plus a link to the insurer PDF |
| `rules_snapshot.md` | | every rule with its citation and status |
| `predictions/*.jsonl` | | per-row predictions of every evaluated system |

## How labels are made

A deterministic rule engine applies the policy wording: room and ICU caps, proportionate deduction limited to
the policy's own definition, differential billing, co-pay on the admissible amount, sub-limits, waiting periods,
IRDAI non-payable Lists I-IV, riders, arithmetic and double deductions. The engine computes the correct
deduction for every line. Insurer errors are injected from a 15-type taxonomy, and every injected error is
re-judged by the engine (a consistency check). In train, 71% of deductions are
correct.

Train verdicts: {"valid": 11345, "invalid": 2856, "partially_valid": 1314, "cannot_determine": 507}. Differential billing: {"yes": 1584, "unknown": 654, "no": 762}.

The IRDAI/HLT/REG/CIR/151/06/2020 norms appear only as **regulatory notes** with `status: unverified-current`,
never as the basis for a verdict.

## Adaptive Data by Adaption

- **Adapt with a Blueprint:** rephrased prompts and plain-language rewrites. A gate rejected every rewrite that
  changed a verdict, rupee amount, line id or clause id: 1,477 of 3,000 rows (49%). Those rows were repaired, so
  all labels still come from the engine.
- **Translate:** 750 grievance letters into Hindi. 749 passed a gate that checks every rupee figure is unchanged.
- **Invent a Dataset:** insurer-style deduction reasons. 22 of 139 were kept after curation. 412 of the 3,749
  training rows carry one, and 220 of the 500 test cases carry phrasings never seen in training.
- **Award-style data for v2:** 1,500 extra synthetic cases shaped like real
  Ombudsman disputes. Half of their prompts were rewritten with a Blueprint and passed the same label gate.
- Quality grade before and after: see `adaptive_data_quality.txt`.

## Real-world awards set

There are 35 cases from public Council for Insurance Ombudsmen compilations (2012-13 and 2015-16).
Each was read by hand. The policy clauses quoted in the award, the bill heads and the deductions were coded, and
the Ombudsman's decision on each deduction is the gold label.

Verdicts: {"invalid": 42, "valid": 49, "partially_valid": 5}.

A second, **blind** set of 29 different awards (45 deductions) was
coded the same way after the first set had been used to analyse errors. Its labels were frozen before any local
model was scored on it, and it was used once, to choose between the v1 and v2 models (on 45 deductions, so the
choice is itself noisy). Verdicts: {"invalid": 22, "valid": 12, "partially_valid": 11}. 9 of its 45 deductions turn on
"reasonable and customary" judgments that the policy terms alone cannot settle.

A third, **fresh** set of 43 awards (91 deductions) was built after
the model was released, from a second pass over the same books and from the April 2021 health compilation (after
the IRDAI 2020 circular). Every case was drafted from the award text and checked against it by a second reader;
labels were frozen (SHA-256 in `FROZEN.sha256` in the repository) before any model was run, and the set was used for
nothing else. Verdicts: {"invalid": 39, "valid": 40, "partially_valid": 12}.

**Pseudonymised:** no names, addresses, policy or complaint numbers, dates or hospital names are kept. Insurer
names (public companies) are kept.

## Sources and licence

Sources with URLs and access dates are in `sources.md`. Policy wordings are not redistributed: only parameters,
clause numbers and short excerpts, with links. Data is CC BY 4.0. Rules snapshot date: 9 Dec 2026.
