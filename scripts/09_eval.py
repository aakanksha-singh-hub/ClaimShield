"""Step 9: run systems on test sets, score, compare.

  python scripts/09_eval.py run --system base --split test [--limit 100]
  python scripts/09_eval.py run --system base3shot --split test
  python scripts/09_eval.py run --system claimshield --model checkpoints/claimshield-mlx --split test
  python scripts/09_eval.py run --system reference --split test --limit 100
  python scripts/09_eval.py score            # all predictions_* files -> results/metrics.json + tables

Splits: test (synthetic, 500), test_hi (Hindi slice), awards (real-world).
"""
from __future__ import annotations

import argparse
import hashlib
import csv
import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from claimshield.baselines import adaption_generator, mlx_generator, run_system  # noqa: E402
from claimshield.schema import Case  # noqa: E402
from claimshield.scorer import mcnemar, paired_total_error, score_file  # noqa: E402

BASE = "Qwen/Qwen3.5-4B"
REFERENCE = "qwen3.5-397b"
SPLITS = {"test": ("data/synthetic/test.jsonl", "data/synthetic/test_sft.jsonl"),
          "test_hi": ("data/synthetic/test_hi.jsonl", "data/synthetic/test_hi_sft.jsonl"),
          "awards": ("data/awards/awards.jsonl", "data/awards/awards_sft.jsonl"),
          "awards2": ("data/awards_blind/awards.jsonl", "data/awards_blind/awards_sft.jsonl"),  # blind set, 05b
          "awards3": ("data/awards_third/awards.jsonl", "data/awards_third/awards_sft.jsonl")}  # fresh set, 05c


EVAL_SUBSET = {"test": 200}  # local inference is ~100 s/case; fixed hash-ranked subset, same for every system


def subset_ids(split, ids):
    n = EVAL_SUBSET.get(split)
    if not n:
        return set(ids)
    return set(sorted(ids, key=lambda i: hashlib.md5(f"eval:{i}".encode()).hexdigest())[:n])


def load_split(split):
    cp, sp = SPLITS[split]
    cases = [Case.model_validate_json(l) for l in (ROOT / cp).open()]
    rows = [json.loads(l) for l in (ROOT / sp).open()]
    return cases, rows


def cmd_run(a):
    cases, rows = load_split(a.split)
    if not a.full:
        keep = subset_ids(a.split, [r["id"] for r in rows])
        rows = [r for r in rows if r["id"] in keep]
    if a.system in ("base", "base3shot"):
        gen = mlx_generator(BASE)
    elif a.system in ("claimshield", "pilot", "followup"):
        gen = mlx_generator(a.model)
    elif a.system == "reference":
        gen = adaption_generator(REFERENCE)
    else:
        raise SystemExit(f"unknown system {a.system}")
    out = run_system(a.system, a.split, rows, gen, fewshot=3 if a.system == "base3shot" else 0, limit=a.limit)
    print("wrote", out)


def cmd_score(a):
    heldout = set(yaml.safe_load((ROOT / "configs/generator.yaml").read_text())["heldout_policies"])
    metrics, rows_by, cases_by = {}, {}, {}
    for f in sorted((ROOT / "results").glob("predictions_*_*.jsonl")):
        system, split = f.stem.replace("predictions_", "").rsplit("_", 1) if not f.stem.endswith("test_hi") else \
            (f.stem.replace("predictions_", "").replace("_test_hi", ""), "test_hi")
        if split not in SPLITS or not (ROOT / SPLITS[split][0]).exists():
            continue
        cases, _ = load_split(split)
        preds = {json.loads(l)["case_id"]: json.loads(l)["completion"] for l in f.open()}
        keep = subset_ids(split, [c.case_id for c in cases])
        cases = [c for c in cases if c.case_id in preds and c.case_id in keep]  # common eval subset
        r = score_file(cases, preds, heldout)
        metrics[f"{system}/{split}"] = r["metrics"]
        rows_by[(system, split)] = r["_rows"]
        cases_by[(system, split)] = r["_cases"]
        print(f"{system:12s} {split:8s} n={len(cases):4d} " + " ".join(
            f"{k}={v:.3f}" for k, v in r["metrics"]["summary"].items() if isinstance(v, float)))
    # paired tests vs base on the cases both ran
    tests = {}
    for (system, split), rows in rows_by.items():
        if system != "base" and ("base", split) in rows_by:
            tests[f"{system}_vs_base/{split}"] = mcnemar(rows_by[("base", split)], rows)
    # head-to-head of the two trained models (v2 follow-up vs v1 main): a = v1, b = v2
    h2h = {f"followup_vs_claimshield/{sp}": mcnemar(rows_by[("claimshield", sp)], rows)
           for (sy, sp), rows in rows_by.items() if sy == "followup" and ("claimshield", sp) in rows_by}
    # paired test on per-case rupee error of total_recoverable (Wilcoxon signed-rank + paired bootstrap of the
    # MAE difference). Added 11 Dec 2026 after the blind-set results; the metric itself was in the original plan.
    tot = {f"{sy}_vs_base/{sp}": paired_total_error(cases_by[("base", sp)], cr)
           for (sy, sp), cr in cases_by.items() if sy != "base" and ("base", sp) in cases_by}
    out = {"metrics": metrics, "mcnemar_vs_base": tests, "mcnemar_v2_vs_v1": h2h, "total_error_vs_base": tot}
    (ROOT / "results" / "metrics.json").write_text(json.dumps(out, indent=1))
    # flat table for Visualize
    with (ROOT / "results" / "visualize_table.csv").open("w", newline="") as f:
        w = None
        for (system, split), rows in rows_by.items():
            for r in rows:
                r = {"system": system, "split": split, **r}
                if w is None:
                    w = csv.DictWriter(f, fieldnames=list(r))
                    w.writeheader()
                w.writerow(r)
    print(json.dumps(tests, indent=1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "score"])
    ap.add_argument("--system")
    ap.add_argument("--split", default="test")
    ap.add_argument("--model")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--full", action="store_true", help="run every case, not the fixed eval subset")
    a = ap.parse_args()
    cmd_run(a) if a.cmd == "run" else cmd_score(a)


if __name__ == "__main__":
    main()
