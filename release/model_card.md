---
license: apache-2.0
base_model: Qwen/Qwen3.5-4B
language: [en, hi]
tags: [insurance, india, health-insurance, claims, audit, adaption, autoscientist, lora]
datasets: [claimshield-claim-audits]
pipeline_tag: text-generation
---

# ClaimShield: Qwen3.5-4B fine-tuned to audit Indian health-insurance claim deductions

> Explainer and draft-writer, not legal or financial advice. Verify with your policy document, insurer, or the Insurance Ombudsman.

**Links:** [Model](https://huggingface.co/aakanksha0205/claimshield-qwen3.5-4b) · [Dataset](https://huggingface.co/datasets/aakanksha0205/claimshield-claim-audits) · [Demo Space](https://huggingface.co/spaces/aakanksha0205/claimshield-demo) · [Website](https://claimshield-ai.netlify.app) · [Kaggle notebook](https://www.kaggle.com/code/aakankshasingh02/claimshield-audit-20-real-ombudsman-cases) · [Code](https://github.com/aakanksha-singh-hub/ClaimShield)

ClaimShield takes the relevant **policy terms**, the **hospital bill** and the insurer's **deduction sheet**. For
**every deduction** it outputs:

- a verdict: `valid`, `invalid`, `partially_valid` or `cannot_determine`;
- the policy clause the verdict rests on, plus, separately, any IRDAI regulatory note;
- the exact **rupees recoverable**;
- a short grievance letter in English or Hindi.

The output is strict JSON first, then `GRIEVANCE:` and the letter.

Trained with **AutoScientist by Adaption** on data built with **Adaptive Data by Adaption**.

## Headline results

| Test set | Base macro-F1 | ClaimShield macro-F1 | Base fully correct | ClaimShield fully correct |
|---|---|---|---|---|
| Synthetic test, n = 200 | 0.168 | 0.890 | 16.3% | 93.2% |
| Synthetic Hindi slice, n = 100 | 0.347 | 0.882 | 20.8% | 87.0% |
| **Real Ombudsman awards, fresh set**, n = 43 | 0.317 | 0.424 | 28.6% | 51.6% |
| **Real Ombudsman awards, blind**, n = 29 | 0.291 | 0.305 | 31.1% | 35.6% |
| Real Ombudsman awards, development, n = 35 | 0.220 | 0.323 | 24.0% | 47.9% |

The full tables (all baselines, 95% CIs, McNemar p-values, per-error-type results) are in `results.md`. Every
per-row prediction ships with the dataset.

## Intended use

- Helping a policyholder, or someone helping them (a family member, NGO, hospital desk, TPA reviewer), understand
  each deduction and draft a grievance to the insurer's grievance officer, citing the clause.
- **Not** for automated claim decisions, and **not** a substitute for the policy document, the insurer or the
  Insurance Ombudsman.

## How to prompt

Use the exact prompt layout of the training data (`prompts.py` in the repo). The model expects:

- `POLICY TERMS` (clauses with ids in square brackets);
- `POLICY SCHEDULE`;
- `HOSPITAL BILL` (line_id | category | description | amount | days);
- `INSURER DEDUCTION SHEET` (line_id | bill line | amount | reason);
- whether the hospital follows differential billing;
- the grievance language.

Run with thinking off and greedy decoding.

## Training

- Base model: `Qwen/Qwen3.5-4B`. LoRA, merged.
- AutoScientist run `100984a4-f12b-4742-8082-deeb60cd1deb`, best hyperparameters: `{"training_type": "lora", "n_epochs": 3.0, "learning_rate": 0.0002, "batch_size": "max", "lora_r": 16.0, "lora_alpha": 32.0, "lora_dropout": 0.0, "lora_trainable_modules": "k_proj,up_proj,o_proj,q_proj,down_proj,v_proj,gate_proj", "lr_scheduler_type": "cosine", "min_lr_ratio": 0.1, "scheduler_num_cycles": 0.5, "warmup_ratio": 0.1, "max_grad_norm": 1.0, "weight_decay": 0.0, "train_on_inputs": false, "dpo_beta": null, "dpo_normalize_logratios_by_length": null, "rpo_alpha": null, "simpo_gamma": null}`.
- The core training data is 3,749 rows built from 3,000 synthetic settlements over 6 real policy wordings, with labels from a deterministic rule engine. Adaptive Data contributions:
  - Blueprint-guided rewrites, kept only where they passed a label-preservation gate. 49% of rewrites changed an exact label and were repaired.
  - 749 Hindi grievance letters, made with Translate.
  - Insurer reason phrasings, made with Invent.
- **Follow-up run (this model):** the same 3,749 rows plus 1,500 *award-style* synthetic cases (5,249 rows). These copy the shape of real Ombudsman disputes: lumped bill heads, terse insurer reasons, trimmed policy terms, more room-rent and non-payable disputes. Labels still come from the rule engine; no real award is in training. Half of them were rewritten with an Adaptive Data Blueprint and passed the same label gate.
- Why a follow-up: the v1 model's errors on the 35-award development set were mostly about the *shape* of real cases, not new rules. The choice between v1 and v2 was made on a separate blind set of 29 awards built before v2 was scored.
- Two policies (Universal Sompo Arogya Sanjeevani, Oriental Mediclaim) never appear in training.

## Limitations

- Synthetic training data. The rules are a snapshot taken on 9 Dec 2026 from 8 policy wordings; other policies may differ.
- The IRDAI 2020 proportionate-deduction norms are reported as regulatory notes with status `unverified-current`, because the 2024 Master Circular's list of superseded circulars was not seen.
- **On a fresh set of 43 real awards (91 deductions), built after the model was released and labelled before any model saw it**, the released model gets 51.6% of deductions fully correct vs the base model's 28.6% (significant, exact McNemar p = 0.0031); macro-F1 0.424 vs 0.317; rupee accuracy 53.6% vs 34.5%; whole cases fully correct 25.6% vs 16.3%. Error on the case total: Rs 14,950 vs Rs 49,129 (lower on 28 of 39 scorable totals, higher on 10; paired Wilcoxon p = 0.0009). The hosted 397B reference model scores 51.6% fully correct on the same set, with a lower case-total error (Rs 6,764).
- **Real awards are much harder than the synthetic test.** Deductions fully correct: 93.2% on the synthetic test, 35.6% on the blind 29-award set (base model 31.1%; not statistically significant, exact McNemar p = 0.81), so per deduction it is not clearly better than the base model there. Per-line rupee accuracy is 32.4%, below the base model's 44.1%. The error on the case total is lower (MAE Rs 18,610 vs Rs 52,126; lower on 12 of the 18 awards whose total can be scored, higher on 4; paired Wilcoxon p = 0.03, a test added after the results were seen) and whole cases fully correct are 37.9% vs 20.7%. The other trained version, v1, had 31.1% fully correct and a total MAE of Rs 14,445. The hosted 397B reference model scored 40.0% fully correct on the same set.
- About 1 in 6 deductions in the 35-award set and 1 in 5 in the blind set turn on "reasonable and customary" charges, which the rule engine does not model; 20% and 44% respectively are other disputes outside the 15-type error taxonomy. On real awards the most common error is calling an unsupported deduction `valid` or `cannot_determine` (see `confusion.md`).
- The award sets are small (35 + 29 cases) and pre-2020; confidence intervals are wide.
- Hindi covers the grievance letter only. The audit JSON is in English.
- The model can be confidently wrong. Always check the cited clause in your own policy.

## Credits

AutoScientist by Adaption, Adaptive Data by Adaption. Built for the Adaptive Intelligence Challenge (HackCulture,
Dec 2026).
