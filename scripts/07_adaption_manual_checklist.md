# Manual steps in the Adaption web app (Forge, Visualize, screenshots)

Forge and Visualize are not exposed in the Python SDK (checked against `adaption==0.21.0` and
docs.adaptionlabs.ai on 2026-12-09), so they are done by hand. Save every screenshot under
`release/visualize/` with the file name given. Each step takes about 5 minutes.

## A. Forge: independent cross-check of the policy extraction (Thu 10 Dec)
1. Open the Adaption app and go to Adaptive Data. Upload `raw/policies/nia_mediclaim_v08.pdf` and `raw/policies/sbig_arogya_sanjeevani.pdf`. These are local files and are not published anywhere.
2. Use Forge to turn each wording into clause-level rows.
3. Search the Forge output for: "Proportionate Deduction", "Associate Medical Expenses", "Co-payment", "Cataract", "waiting period".
4. Confirm that the values match `policies/nia_mediclaim.yaml` and `policies/sbig_as.yaml`. Note any difference in `release/forge_crosscheck.md`.
5. Screenshots: `forge_nia_clauses.png`, `forge_sbig_clauses.png`.

## B. Visualize: after evaluation (Tue 15 Dec)
Load `results/visualize_table.csv` (per-deduction results for all systems; written by `09_eval.py`)
and `data/synthetic/train.csv` (coverage table). Ask these questions, then save the answers in one **Collection**
named "ClaimShield evaluation":
1. "Which deduction error types does the base model miss most?" Save as `viz_q1_base_misses.png`.
2. "How does ClaimShield's rupee error differ by error type and by language?" Save as `viz_q2_rupee_error.png`.
3. "Which insurers' policy wordings produce the most conflict findings / regulatory notes?" Save as `viz_q3_conflicts.png`.
4. "Distribution of training cases by policy, error type and language." Save as `viz_q4_coverage.png`.
5. Copy the Collection share link into `release/links.md` (line `visualize_collection:`).

## C. Dataset quality screenshots (after `06_adaptive_data.py adapt --main`)
1. Open the adapted training dataset in the app. Screenshot the quality grade before/after as `adaptive_quality.png`.
2. Screenshot the Blueprint panel as `adaptive_blueprint.png`.

## D. AutoScientist screenshots (after each run)
1. Screenshot the run page with its iterations and win rate as `autoscientist_<run>.png`.
