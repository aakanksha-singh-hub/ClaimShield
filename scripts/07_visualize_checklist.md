# Visualize checklist (manual, web app, about 20 minutes)

Visualize runs only in the Adaption web app (no API). Visualize is named in the judging criterion ("technical
implementation and use of Adaptive Data, AutoScientist and Visualize"), so this step matters.

## Files to load
1. `results/visualize_table.csv`: evaluation results, one row per (system, test set, deduction), about 8,500 rows.
   - `system`: `base` (Qwen3.5-4B, no examples), `base3shot` (same with 3 examples), `reference` (Qwen3.5 397B),
     `claimshield` (v1), `followup` (**v2, the released ClaimShield model**).
   - `split`: `test` (synthetic English, 200 cases), `test_hi` (synthetic Hindi, 100), `awards2` (real
     Ombudsman awards, blind set, 29), `awards` (real awards, development set, 35).
   - `correct` = verdict, rupees and citation all right for that deduction.
2. `results/visualize_train.csv`: the training data, one row per deduction (25,458 rows), with `dataset`
   (`v1 training set` or `v2 extra award-style cases`), `policy_id`, `language`, `error_type`, `gold_verdict`,
   `case_has_regulatory_note`. Rebuild with `python scripts/07b_visualize_tables.py`.

## Questions to ask (save every answer to one Collection named "ClaimShield evaluation")
1. Which deduction error types does the base model miss most?
   (`visualize_table.csv`, `system = base`, `split = test`, group by `error_type`, share with `correct = False`)
2. Base model vs ClaimShield v2, share of fully correct deductions by error type on the synthetic test.
   (`system` in base, followup; `split = test`; group by `error_type` and `system`, mean of `correct`)
3. How does ClaimShield v2's rupee error differ by error type and by language?
   (`system = followup`, `split` in test, test_hi; group by `error_type` and `language`,
   mean |`pred_recoverable` − `gold_recoverable`|)
4. Real awards: base, 3-shot base, reference, v1 and v2 side by side on the blind set.
   (`split = awards2`, group by `system`, mean of `correct`; then by `error_type`)
5. Training coverage: cases by policy, error type and language.
   (`visualize_train.csv`, group by `policy_id`, `error_type`, `language`, `dataset`)
6. Which policies' wordings produce the most regulatory-note (conflict) findings?
   (`visualize_train.csv`, group by `policy_id`, count distinct `case_id` with `case_has_regulatory_note = True`)

## Save
- A screenshot of each answer in `release/visualize/`: `q1_base_misses.png`, `q2_base_vs_v2.png`,
  `q3_rupee_error.png`, `q4_real_awards.png`, `q5_coverage.png`, `q6_conflicts.png`.
- The Collection's share link into `release/links.json` as `"visualize": "<url>"`, then re-run
  `python scripts/13_submission.py` (and `python scripts/11_site_data.py`).

## Also screenshot (same web app), into `release/visualize/`
- Adaptive Data quality grade before/after for the training dataset: `quality_train.png`.
- The AutoScientist run pages with metrics, v1 and v2: `autoscientist_main.png`, `autoscientist_followup.png`.
