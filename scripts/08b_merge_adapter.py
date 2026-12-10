"""Merge an AutoScientist LoRA checkpoint into Qwen/Qwen3.5-4B and convert to MLX for local evaluation.

  python scripts/08b_merge_adapter.py checkpoints/<run_id>/adapter

Writes checkpoints/<run_id>/merged (HF safetensors, bf16; this is what gets released) and
checkpoints/<run_id>/mlx (MLX copy used by scripts/09_eval.py --model).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

BASE = "Qwen/Qwen3.5-4B"


def find_adapter_dir(p: Path) -> Path:
    hits = sorted(p.rglob("adapter_config.json"))
    if not hits:
        raise SystemExit(f"no adapter_config.json under {p}")
    return hits[0].parent


def main():
    import torch
    from peft import PeftModel
    from safetensors import safe_open
    from transformers import AutoModelForCausalLM, AutoModelForImageTextToText, AutoProcessor, AutoTokenizer

    src = Path(sys.argv[1])
    ad = find_adapter_dir(src)
    run_dir = src.parent if src.name == "adapter" else src
    cfg = json.loads((ad / "adapter_config.json").read_text())
    print("adapter:", ad, "base:", cfg.get("base_model_name_or_path"), "r:", cfg.get("r"),
          "targets:", cfg.get("target_modules"))
    w = next(ad.glob("adapter_model*.safetensors"))
    with safe_open(str(w), "pt") as f:
        keys = list(f.keys())
    print(len(keys), "adapter tensors, e.g.", keys[:3])
    multimodal = any("language_model" in k for k in keys)
    cls = AutoModelForImageTextToText if multimodal else AutoModelForCausalLM
    model = cls.from_pretrained(BASE, torch_dtype=torch.bfloat16, device_map="cpu")
    model = PeftModel.from_pretrained(model, str(ad))
    model = model.merge_and_unload()
    out = run_dir / "merged"
    model.save_pretrained(out, safe_serialization=True, max_shard_size="5GB")
    AutoTokenizer.from_pretrained(BASE).save_pretrained(out)
    try:
        AutoProcessor.from_pretrained(BASE).save_pretrained(out)
    except Exception as e:  # noqa: BLE001 - text-only use; processor is optional
        print("processor not saved:", type(e).__name__)
    print("merged ->", out)

    from mlx_lm import convert
    mlx = run_dir / "mlx"
    if not mlx.exists():
        convert(hf_path=str(out), mlx_path=str(mlx), dtype="bfloat16")
    print("mlx ->", mlx)


if __name__ == "__main__":
    main()
