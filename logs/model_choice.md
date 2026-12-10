# Model choice: v1 (main run 0d583bb5) vs v2 (follow-up run 100984a4)

Primary criterion, stated before v2 was scored (10 Dec 2026): keep the model that does better on the blind award
set (awards2, 29 cases / 45 deductions, labels frozen before any local model was scored on it), checking that it
does not get worse on the synthetic test and the Hindi slice. The tolerance for "worse" (more than ~2 points of
fully-correct deductions) was written down after the blind results were in, before the synthetic results.
Result is recorded in `configs/release.yaml` (`release_system`).

## Blind set (final, both models scored on all 29 cases)

| | v1 | v2 | base |
|---|---|---|---|
| Deductions fully correct | 31.1% | 35.6% | 31.1% |
| Cases fully correct | 27.6% | 37.9% | 20.7% |
| Verdict macro-F1 | 0.292 | 0.305 | 0.291 |
| Total recoverable MAE (Rs) | 14,445 | 18,610 | 52,126 |

The blind-set difference is small (45 deductions); the choice itself is noisy. See `results/metrics.json`
(`mcnemar_v2_vs_v1`).

## Synthetic checks

Status: DONE (10 Dec 2026, 21:40 IST). v2 is within the ~2-point tolerance on both synthetic sets, so the choice of v2 stands.

| Set | v1 deductions fully correct | v2 deductions fully correct | v1 macro-F1 | v2 macro-F1 | Head-to-head (McNemar) |
|---|---|---|---|---|---|
| Synthetic test (200 cases, 1,130 deductions) | 93.7% | 93.2% | 0.896 | 0.890 | v2 right / v1 wrong 3, v1 right / v2 wrong 9, p = 0.15 |
| Hindi synthetic (100 cases, 525 deductions) | 86.9% | 87.0% | 0.860 | 0.882 | 6 vs 5, p = 1.0 |

Neither difference is significant.
