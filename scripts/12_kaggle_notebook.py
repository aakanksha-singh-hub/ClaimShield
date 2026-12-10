"""Write release/claimshield_kaggle.ipynb: load ClaimShield on Kaggle, audit 20 Ombudsman award cases, score them.

The notebook reads the dataset (awards + code/claimshield scorer) and the model from Kaggle inputs.
Attach both to the notebook on Kaggle before running.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "release" / "claimshield_kaggle.ipynb"


def md(src: str) -> dict:
    return {"cell_type": "markdown", "metadata": {}, "source": src.strip("\n").splitlines(keepends=True)}


def code(src: str) -> dict:
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
            "source": src.strip("\n").splitlines(keepends=True)}


CELLS = [
    md("""
# ClaimShield: audit 20 real Ombudsman cases and score them

ClaimShield is a 4B open model (Qwen3.5-4B fine-tuned with **AutoScientist by Adaption** on data built with
**Adaptive Data by Adaption**) that audits each deduction on an Indian health-insurance settlement: valid or not,
the policy clause, the rupees recoverable, and a short grievance draft.

This notebook loads the model, runs it on 20 pseudonymised Insurance Ombudsman award cases from the dataset's
**blind** award set (never used for training or data design; used once to choose between two trained versions), and
scores the answers with the same scorer used for the published results (a deduction is right only when the verdict
matches and the recoverable amount is within one rupee).

> Explainer and draft-writer, not legal or financial advice. Verify with your policy document, insurer, or the
> Insurance Ombudsman.

**Before running:** add the ClaimShield dataset and the ClaimShield model as inputs, and turn on a GPU (T4 x2 or P100).
"""),
    code("""
import json, os, sys, time
# Exact input paths (attach the dataset and model under these names); fail loudly otherwise.
DATA = "/kaggle/input/claimshield-claim-audits"
MODEL = "/kaggle/input/claimshield/transformers/qwen3.5-4b-merged/1"
for p in (os.path.join(DATA, "code", "claimshield", "scorer.py"), os.path.join(MODEL, "config.json")):
    assert os.path.exists(p), f"missing input: {p} - attach the ClaimShield dataset and model"
sys.path.append(os.path.join(DATA, "code"))
print(DATA, MODEL)
"""),
    code("""
!pip -q install -U "transformers>=5.27" pydantic scipy
"""),
    code("""
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, AutoModelForImageTextToText

tok = AutoTokenizer.from_pretrained(MODEL)
cfg = json.load(open(os.path.join(MODEL, "config.json")))
cls = AutoModelForImageTextToText if "ConditionalGeneration" in cfg["architectures"][0] else AutoModelForCausalLM
model = cls.from_pretrained(MODEL, torch_dtype=torch.bfloat16, device_map="auto").eval()

def audit(system: str, prompt: str, max_new_tokens: int = 2048) -> str:
    msgs = [{"role": "system", "content": system}, {"role": "user", "content": prompt}]
    text = tok.apply_chat_template(msgs, add_generation_prompt=True, tokenize=False, enable_thinking=False)
    ids = tok(text, return_tensors="pt").to(model.device)
    with torch.no_grad():
        out = model.generate(**ids, max_new_tokens=max_new_tokens, do_sample=False)
    return tok.decode(out[0, ids["input_ids"].shape[1]:], skip_special_tokens=True)
"""),
    md("## One case, in full"),
    code("""
rows = [json.loads(l) for l in open(os.path.join(DATA, "awards", "awards_sft.jsonl"))]
r = next(x for x in rows if x["id"] == "AW04")
print(r["prompt"])
t = time.time(); answer = audit(r["system"], r["prompt"]); print(f"--- {time.time()-t:.0f}s ---")
print(answer)
"""),
    md("## 20 blind award cases, scored"),
    code("""
from claimshield.schema import Case
from claimshield.scorer import score_file

blind = [json.loads(l) for l in open(os.path.join(DATA, "awards_blind", "awards_sft.jsonl"))]
cases = {c["case_id"]: Case.model_validate(c) for c in map(json.loads, open(os.path.join(DATA, "awards_blind", "awards.jsonl")))}
pick = blind[:20]
preds = {}
for i, x in enumerate(pick, 1):
    preds[x["id"]] = audit(x["system"], x["prompt"])
    print(i, x["id"], "done")
res = score_file([cases[x["id"]] for x in pick], preds, heldout=set())
s = res["metrics"]["summary"]
print({k: round(v, 3) for k, v in s.items() if isinstance(v, float)})
"""),
    code("""
import pandas as pd
df = pd.DataFrame(res["_rows"])[["case_id", "line_id", "gold_verdict", "pred_verdict", "gold_recoverable", "pred_recoverable", "correct"]]
df
"""),
    md("""
Real awards are hard: many deductions turn on "reasonable and customary" judgments no policy clause settles, so
expect far lower scores here than on the synthetic test. Full results on all 29 blind awards, the 35-award
development set and the 200-case synthetic test, with baselines, bootstrap confidence intervals and a
paired McNemar test, are in `results.md` and `metrics.json` in the dataset; every per-row prediction is in
`predictions/`.
"""),
]


def main() -> None:
    nb = {"cells": CELLS, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                                       "language_info": {"name": "python"}},
          "nbformat": 4, "nbformat_minor": 5}
    OUT.write_text(json.dumps(nb, indent=1))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
