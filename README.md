# ClaimShield

**A small open model that audits every deduction on an Indian health-insurance claim settlement.**

> Explainer and draft-writer, not legal or financial advice. Verify with your policy document, insurer, or the
> Insurance Ombudsman.

Indian health insurers often pay less than the hospital bill. The settlement letter lists deductions such as
"proportionate deduction", "non-payable item" or "co-pay", and most policyholders cannot tell which cuts the
policy actually allows. ClaimShield takes three inputs: the relevant policy terms, the hospital bill and the
insurer's deduction sheet. For every deduction it returns:

- a verdict: `valid`, `invalid`, `partially_valid` or `cannot_determine`;
- the policy clause it relies on, plus, separately, any IRDAI regulatory note;
- the exact rupees that should be recoverable;
- a short grievance letter, in English or Hindi.

Built for the **Adaptive Intelligence Challenge by Adaption** (HackCulture, Dec 2026). Base model:
`Qwen/Qwen3.5-4B`. Fine-tuned with **AutoScientist by Adaption** on data built with **Adaptive Data by Adaption**.

| | Link |
|---|---|
| Model (Hugging Face) | [aakanksha0205/claimshield-qwen3.5-4b](https://huggingface.co/aakanksha0205/claimshield-qwen3.5-4b) |
| Dataset (Hugging Face) | [aakanksha0205/claimshield-claim-audits](https://huggingface.co/datasets/aakanksha0205/claimshield-claim-audits) |
| Demo (Hugging Face Space) | [aakanksha0205/claimshield-demo](https://huggingface.co/spaces/aakanksha0205/claimshield-demo) |
| Model (Kaggle) | [aakankshasingh02/claimshield](https://www.kaggle.com/models/aakankshasingh02/claimshield) |
| Dataset (Kaggle) | [aakankshasingh02/claimshield-claim-audits](https://www.kaggle.com/datasets/aakankshasingh02/claimshield-claim-audits) |
| Notebook (Kaggle): loads the model, scores 20 blind awards | [claimshield-audit-20-real-ombudsman-cases](https://www.kaggle.com/code/aakankshasingh02/claimshield-audit-20-real-ombudsman-cases) |
| Website (interactive walkthrough) | [dynamic-sable-2daa3a.netlify.app](https://dynamic-sable-2daa3a.netlify.app) |
| Visualize boards | [training data](https://claimshield-train.adaptionlabs.app) · [synthetic tests](https://claimshield-tests.adaptionlabs.app) · [real awards](https://claimshield-awards.adaptionlabs.app) |

## Results at a glance

| Test set | Untrained Qwen3.5-4B | **ClaimShield (4B)** | Qwen3.5-397B (reference) |
|---|---|---|---|
| Synthetic test, 200 cases: deductions fully correct | 16.3% | **93.2%** | |
| Hindi slice, 100 cases | 20.8% | **87.0%** | |
| **Real Ombudsman awards, fresh set, 43 cases** (collected after release, labels frozen first) | 28.6% | **51.6%** (McNemar p = 0.003) | 51.6% |
| Real awards, fresh set: average error on the amount owed | Rs 49,129 | **Rs 14,950** (Wilcoxon p < 0.001) | Rs 6,764 |

Full tables with confidence intervals: [`release/results.md`](release/results.md).

## Why this matters

- Partial settlement is one of the largest categories of health-insurance complaints to the Insurance Ombudsman.
  The awards show insurers repeatedly ordered to pay back deductions the policy does not support. In our
  real-world test set, 47 of 96 deductions taken to the Ombudsman were set aside in full or in part.
- The rules really do differ by policy. Every Arogya Sanjeevani wording we read, including one filed in 2021,
  still applies proportionate deduction to "all expenses except medicines", with ICU as a trigger. That
  contradicts the 2020 IRDAI norms. Post-2020 retail wordings such as New India Mediclaim instead define a short
  list of "associate medical expenses", carve out differential billing and sell a rider that removes the clause.
  So the same deduction can be valid under one policy and invalid under another. ClaimShield reasons from the
  policy actually given, and records the mismatch as a regulatory note, never as the basis for the verdict.
- No open dataset of Indian claim-deduction audits existed before this one.

## How the data is built

1. **Real policy wordings → machine-grounded parameters.** 8 public wordings from 8 insurers (`policies/*.yaml`). Each
   one records verbatim clause excerpts, and a grounding check matches every excerpt against the PDF text
   (93/93 excerpts pass). Each YAML also carries a checklist for the human to tick against the PDF; that sign-off is pending. We release parameters and short excerpts only, never full wordings.
2. **Deterministic rule engine → exact labels** (`src/claimshield/rules.py`, 20 hand-computed unit tests). It
   covers:
   - room and ICU caps, and proportionate deduction restricted to the policy's own definition;
   - differential billing, co-pay on the admissible amount, sub-limits, waiting periods;
   - IRDAI non-payable Lists I-IV, riders, arithmetic errors and double deductions.
   - The 2020 IRDAI circular appears only as a regulatory-note layer marked `unverified-current`.
3. **Synthetic settlements with injected insurer errors** (`src/claimshield/generator.py`): 15 error types. A
   consistency check re-judges every injected error, and at least 70% of deductions are correct, so the model
   cannot learn "always invalid". Two policies (Universal Sompo AS, Oriental Mediclaim) never appear in training.
4. **Adaptive Data by Adaption** (`scripts/06_adaptive_data.py`):
   - **Adapt with a Blueprint**: prompts rephrased (99.7% accepted); explanations and grievance letters
     rewritten in plainer language.
   - **Translate**: Hindi grievance letters for 25% of training cases (749 of 750 passed the number gate).
   - **Invent a Dataset**: insurer-style reason phrasings. 22 of 139 survived curation. 412 of the 3,749
     training rows carry one, and 220 of the 500 test cases carry phrasings never seen in training.
   - **Quality grade**: before and after, in `results/adaptive_data_quality.txt`.
5. **Label-preservation gate** (`src/claimshield/gate.py`). The LLM rewrite changed an exact verdict or rupee
   amount in **49% of rows (1,477 of 3,000)**, despite a Blueprint that forbids it. The gate rejects any rewrite
   that changes a label, number, line id or clause id, and keeps only the safe parts (explanations whose numbers
   match, grievance letters whose total matches). Every label in the final training set comes from the rule
   engine.
6. **AutoScientist by Adaption** (`scripts/08_autoscientist.py`): a pilot on 1,000 rows, then the main run (v1) on
   3,749 rows (LoRA on Qwen3.5-4B).
7. **Follow-up run (v2)** (`scripts/04c_award_style.py`, `08_autoscientist.py --followup`). v1's errors on the
   real awards came from the *shape* of real disputes, not from missing rules: lumped bill heads ("Medicines,
   consumables and investigations"), one-word insurer reasons, short policy extracts. 04c generates 1,500
   engine-labelled cases in that shape; a lumped case is kept only if re-auditing it gives the same verdicts, and
   no clause the gold answer cites is ever trimmed. Half were rewritten with a Blueprint and passed the same gate.
   v2 trained on 5,249 rows. The released model (`configs/release.yaml`) was chosen on a **blind** award set.

## Evaluation

Five test sets, each reported separately (`scripts/09_eval.py`, scorer in `src/claimshield/scorer.py`):

| Test set | What | Size |
|---|---|---|
| Synthetic | 500 held-out cases. Every system is scored on the same fixed, hash-ranked 200, because local inference takes about 100 s per case. 51% of those 200 come from the 2 held-out policies | 200 cases, 1,130 deductions |
| Hindi | 100 synthetic test cases, grievance letter requested in Hindi | 100 cases |
| Real-world, development | **35 Insurance Ombudsman awards** (2012-16), deductions coded head by head, Ombudsman's decision as gold, pseudonymised. v1's errors here shaped v2's training data | 35 cases, 96 deductions |
| **Real-world, blind** | **29 different awards** (`scripts/05b_awards_blind.py`), coded the same way after the development set was analysed; labels frozen before any local model was scored on it; used once, to choose between v1 and v2 | 29 cases, 45 deductions |
| **Real-world, fresh** | **43 further awards** (`scripts/05c_awards_third.py`): a second pass over the 2012-16 books plus the April 2021 health compilation. Built after release, every case checked against its award by a second reader, labels frozen (`data/awards_third/FROZEN.sha256`) before any model was run; used for nothing else | 43 cases, 91 deductions |

Metrics:

- verdict macro-F1;
- rupee accuracy (±Rs 1) and the error on `total_recoverable`;
- citation accuracy and JSON validity;
- 95% bootstrap confidence intervals;
- an exact McNemar test against the base model on per-deduction correctness.

Every prediction is shipped in `results/predictions_*.jsonl`, so anyone can re-score.

Baselines:

- `Qwen/Qwen3.5-4B` zero-shot;
- the same model with 3 examples in the prompt;
- a reference general LLM (Qwen 3.5 397B, hosted by Adaption) zero-shot, for context.

All systems run with thinking off, greedy decoding and a 2,048-token output budget.

**Results:** see [`release/results.md`](release/results.md) (generated from `results/metrics.json`), the
headline in [`release/model_card.md`](release/model_card.md) and verdict confusion matrices in
[`release/confusion.md`](release/confusion.md). In short: on exact synthetic labels the fine-tuned 4B goes from
about 16% to about 93% fully correct deductions. On 43 fresh real awards it goes from 29% to 52% (p = 0.003), level
with a 397B model, and its error on the amount owed falls from Rs 49,129 to Rs 14,950. On the smaller 29-award blind
set the per-deduction gain was not significant. Many award disputes turn on judgments no policy clause settles.

## Visualize

Three published boards in Adaption's Visualize: [training data](https://claimshield-train.adaptionlabs.app),
[synthetic tests](https://claimshield-tests.adaptionlabs.app) and [real awards](https://claimshield-awards.adaptionlabs.app).
Tables: `results/visualize_train.csv`, `results/visualize_synthetic.csv`, `results/visualize_awards3.csv`
(`scripts/07b_visualize_tables.py`).

**Real Ombudsman awards, fresh set: share of deductions fully correct, by error type**
![Real awards by error type](release/visualize/q4_real_awards.png)

**Synthetic test: untrained base model vs ClaimShield, by error type**
![Base vs ClaimShield](release/visualize/q2_base_vs_v2.png)

**Where the untrained base model goes wrong**
![Base model misses](release/visualize/q1_base_misses.png)

**ClaimShield's rupee error by error type and language**
![Rupee error](release/visualize/q3_rupee_error.png)

**Training data coverage by policy, and cases with a regulatory-note conflict**
![Coverage](release/visualize/q5_coverage.png)
![Conflicts](release/visualize/q6_conflicts.png)

## Reproduce

```bash
uv venv -p 3.11 && uv pip install -r requirements.lock && uv pip install -e .
cp .env.example .env            # add your own ADAPTION_API_KEY (never commit .env)
pytest                          # rule engine, scorer, gate, dataset and awards invariants
python scripts/02_build_policies.py --verify     # policy YAMLs + grounding check (needs raw/ PDFs: 01_collect_sources.py)
python scripts/03_build_rules_snapshot.py
python scripts/04_generate_cases.py              # seeded: identical data
python scripts/05_awards_testset.py
python scripts/04c_award_style.py ; python scripts/05b_awards_blind.py   # v2 data + blind award set
python scripts/06_adaptive_data.py prep|estimate|adapt --main|hindi|hindi_collect|apply_invent   # spends credits
python scripts/08_autoscientist.py build|upload|launch|wait                                       # spends credits
python scripts/08b_merge_adapter.py checkpoints/<run>/adapter
python scripts/09_eval.py run --system base --split awards ; python scripts/09_eval.py score
python scripts/10_release.py build               # results.md, cards, staged dataset (with scorer code)
python scripts/11_site_data.py                   # site/data.js from the real outputs
python scripts/09c_confusion.py                   # confusion matrices
python scripts/12_kaggle_notebook.py             # release/claimshield_kaggle.ipynb
python scripts/13_submission.py                  # release/submission.md from metrics
```

Every billable Adaption call is estimated first and logged in `logs/credits.md`. It is refused if it would exceed
its stage cap in `configs/budget.yaml`.

## Limitations

- Training data is synthetic. The rules are a snapshot taken on 9 Dec 2026 from 8 policy wordings
  (`sources/rules_snapshot.md`).
- The status of the 2020 circular after the 2024 Master Circular is unverified: we did not see Annexure-6.
- The real-world awards predate 2020 and cover older Mediclaim wordings, so they test generalisation to unseen
  policies and to messy facts, not the 2020 norms.
- One in six development-set deductions (15 of 96) and one in five blind-set deductions (9 of 45) turn on
  "reasonable and customary" charges, which the synthetic data does not model. On real awards the most common
  error is calling an unsupported deduction `valid` or `cannot_determine`.
- The award sets are small (35 + 29 + 43 cases); confidence intervals are wide.
- Hindi is supported for the grievance letter only. The audit JSON stays in English.
- Synthetic bill amounts are plausible ranges, not a tariff schedule.

## Website

`site/` is a static, chaptered feature that walks through one real Ombudsman case (award AW04). As you scroll, a red
pen strikes out each deduction the policy does not support, writes the clause in the margin and adds up the rupees
that can be recovered. Every figure on the page is read from `site/data.js`, which `scripts/11_site_data.py` builds
from `data/awards/` and `results/metrics.json`. GSAP 3 and ScrollTrigger are vendored in `site/vendor/`.
Preview: `python3 -m http.server -d site 8765`.

## Repository

```
configs/       budget, generator mix, sources list
policies/      machine-grounded policy parameters (one YAML per wording)
sources/       sources.md, rules_snapshot.md, download log
src/claimshield/  schema, rules, generator, prompts, gate, scorer, baselines, awards segmenter
scripts/       numbered pipeline steps 01-12
site/          the website (static HTML/CSS/JS, data built from results)
data/          synthetic/ (train/val/test, test_hi, *_award), awards/, awards_blind/, awards_third/ (real-world, pseudonymised), adaption/ (gated outputs)
results/       predictions, metrics, Visualize table
release/       model card, dataset card, results, submission text, Visualize screenshots
```

Licence: code MIT; data CC BY 4.0. Policy excerpts are short quotations for analysis and link to the insurer's
own PDF.
