"""Build the Hugging Face Space folder (space/) for the Gradio demo.

  python scripts/14_space.py            # writes space/examples.json from the released model's recorded predictions

The Space shows recorded answers on the blind award cases and synthetic test cases (instant, no GPU), next to the
gold labels, and can run the released model live on an edited case when the Space has a GPU.
Pushing the Space is a public action: done only via `10_release.py`-style human approval (hard rule 7).
"""
from __future__ import annotations

import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "space_static"
SPACE = ROOT / "space"
REL = yaml.safe_load((ROOT / "configs/release.yaml").read_text())["release_system"]
N_SYNTH = 12


def load(p):
    return [json.loads(l) for l in (ROOT / p).open()]


def preds(split):
    p = ROOT / "results" / f"predictions_{REL}_{split}.jsonl"
    return {r["case_id"]: r["completion"] for r in map(json.loads, p.open())} if p.exists() else {}


def gold_rows(case):
    return [{"line_id": d["line_id"], "verdict": d["verdict"], "recoverable_amount": d["recoverable_amount"],
             "citation": d.get("citation", "")} for d in case["gold"]["deductions"]]


def main():
    out = []
    for split, cases_p, sft_p, src, title in (
            ("awards3", "data/awards_third/awards.jsonl", "data/awards_third/awards_sft.jsonl",
             "Ombudsman's decision", "Real award (fresh set)"),
            ("awards2", "data/awards_blind/awards.jsonl", "data/awards_blind/awards_sft.jsonl",
             "Ombudsman's decision", "Real award (blind set)"),
            ("test", "data/synthetic/test.jsonl", "data/synthetic/test_sft.jsonl",
             "rule engine (exact)", "Synthetic test case")):
        cases = {c["case_id"]: c for c in load(cases_p)}
        sft = {r["id"]: r for r in load(sft_p)}
        pr = preds(split)
        ids = [i for i in sft if i in pr and i in cases]
        if split == "test":
            ids = ids[:N_SYNTH]
        for i in ids:
            c = cases[i]
            out.append({
                "id": i, "label": f"{title} {i}: {c['bill']['diagnosis'].split(';')[0][:60]}",
                "system": sft[i]["system"], "prompt": sft[i]["prompt"], "recorded": pr[i],
                "gold": gold_rows(c), "gold_total": c["gold"]["total_recoverable"], "gold_source": src,
            })
    SPACE.mkdir(exist_ok=True)
    (SPACE / "examples.json").write_text(json.dumps(out, ensure_ascii=False))
    STATIC.mkdir(exist_ok=True)
    (STATIC / "examples.json").write_text(json.dumps(out, ensure_ascii=False))
    print("wrote space/examples.json:", len(out), "examples; released system:", REL)


if __name__ == "__main__":
    main()
