"""Step 4: generate train/val/test synthetic cases -> data/synthetic/*.jsonl + stats."""
from __future__ import annotations

import collections
import json
import random
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from claimshield.generator import GenCfg, make_case  # noqa: E402
from claimshield.prompts import SYSTEM, grievance, render_input, render_output  # noqa: E402
from claimshield.rules import load_policy  # noqa: E402


def main():
    cfg = yaml.safe_load((ROOT / "configs/generator.yaml").read_text())
    gc = GenCfg(errors=cfg["errors"], archetypes=cfg["archetypes"], si_options=cfg["sum_insured_options"],
                db_weights=cfg["differential_billing"],
                db_weights_stated=cfg.get("differential_billing_stated_clause"), clean_case_prob=cfg["clean_case_prob"])
    pw = cfg.get("policy_weights", {})
    tw = [pw.get(x, 1.0) for x in cfg["train_policies"]]
    pols = {pid: load_policy(pid) for pid in cfg["train_policies"] + cfg["heldout_policies"]}
    out = ROOT / "data" / "synthetic"
    out.mkdir(parents=True, exist_ok=True)
    stats = {}
    for split, n in cfg["sizes"].items():
        rng = random.Random(f"{cfg['seed']}-{split}")
        cases, tries, skipped = [], 0, collections.Counter()
        while len(cases) < n:
            tries += 1
            if split == "test" and rng.random() < cfg["test_heldout_share"]:
                pid = rng.choice(cfg["heldout_policies"])
            else:
                pid = rng.choices(cfg["train_policies"], weights=tw)[0]
            c = make_case(rng, pols[pid], gc, f"{split}-{len(cases):05d}", split)
            if c is None:
                skipped["none"] += 1
                continue
            c.seed = tries
            c.grievance = grievance(c, pols[pid])
            cases.append(c)
        with (out / f"{split}.jsonl").open("w") as f:
            for c in cases:
                f.write(c.model_dump_json() + "\n")
        with (out / f"{split}_sft.jsonl").open("w") as f:
            for c in cases:
                f.write(json.dumps({"id": c.case_id, "policy_id": c.policy_id, "language": c.language,
                                    "error_types": ",".join(c.error_types) or "none",
                                    "system": SYSTEM, "prompt": render_input(c, pols[c.policy_id]),
                                    "completion": render_output(c)}, ensure_ascii=False) + "\n")
        rows = [d for c in cases for d in c.gold.deductions]
        verd = collections.Counter(d.verdict for d in rows)
        et = collections.Counter(d.error_type for d in rows)
        stats[split] = {
            "cases": len(cases), "attempts": tries, "skipped": dict(skipped), "deductions": len(rows),
            "correct_share": round(sum(1 for d in rows if d.error_type in ("correct_deduction",)) / len(rows), 3),
            "verdicts": dict(verd), "error_types": dict(et),
            "policies": dict(collections.Counter(c.policy_id for c in cases)),
            "differential_billing": dict(collections.Counter(c.hospital_differential_billing for c in cases)),
            "cases_with_recovery": sum(1 for c in cases if c.gold.total_recoverable > 0),
            "mean_total_recoverable": round(sum(c.gold.total_recoverable for c in cases) / len(cases), 1),
        }
        print(split, json.dumps({k: stats[split][k] for k in ("cases", "deductions", "correct_share", "verdicts", "error_types")}))
    (out / "stats.json").write_text(json.dumps({"seed": cfg["seed"], **stats}, indent=1))


if __name__ == "__main__":
    main()
