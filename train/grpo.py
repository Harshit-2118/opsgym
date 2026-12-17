"""GRPO on the opsgym roles line with TRL's GRPOTrainer (docs/training.md).

    uv run python grpo.py --config configs/roles_qwen2.5-3b.toml --arm uniform
    uv run python grpo.py --config configs/roles_qwen2.5-3b.toml --arm prioritized

GRPO is the group-relative policy optimisation of Shao et al. (2024, DeepSeekMath).
Each prompt is a roles task (train seeds of the public easy and medium settings
only; the seal is checked before any task is generated) wrapped in the fixed
``direct-v0`` template of the language-model floor. Each completion is scored by
``opsgym.roles.verify``; that reward is the only reward.

Arms differ only in how prompts are drawn (``recipe.DomainRepeatSampler``):
``uniform`` picks a (family, setting) cell uniformly; ``prioritized`` uses the
band-prioritised curriculum sampler of ``opsgym.streams.sampler`` (in the spirit of
prioritised level replay, Jiang et al. 2021), fed by the training rewards.

Outputs, in ``[run] output_dir`` (relative to this directory unless absolute):
``train_log.jsonl`` (one line per logged step: loss, reward, KL, outcome rates,
sampler probabilities, wall time, tokens, peak RSS), ``run.meta.json`` (config,
versions, hardware, pool hash, timings), ``pool.jsonl`` (the training tasks),
``checkpoint-*`` and ``final/`` (the trained weights or LoRA adapter).
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import resource
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import recipe  # noqa: E402


def hardware() -> Dict[str, Any]:
    import torch

    hw: Dict[str, Any] = {"machine": platform.machine(), "cpu_count": os.cpu_count(), "torch_threads": torch.get_num_threads()}
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                hw["cpu"] = line.split(":", 1)[1].strip()
                break
        mem = Path("/proc/meminfo").read_text().split("\n")[0].split()
        hw["ram_gb"] = round(int(mem[1]) / 2**20, 1)
    except OSError:
        pass
    hw["load_average_1_5_15"] = [round(x, 1) for x in os.getloadavg()]
    if torch.cuda.is_available():
        hw["gpus"] = [torch.cuda.get_device_name(i) for i in range(torch.cuda.device_count())]
        hw["cuda"] = torch.version.cuda
    else:
        hw["gpus"] = []
    return hw


def versions() -> Dict[str, str]:
    import accelerate
    import peft
    import torch
    import transformers
    import trl

    import opsgym

    return {"python": platform.python_version(), "opsgym": f"{opsgym.__version__} (commit {recipe.git_commit()})",
            "trl": trl.__version__, "transformers": transformers.__version__, "torch": torch.__version__,
            "accelerate": accelerate.__version__, "peft": peft.__version__}


def peak_rss_gb() -> float:
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2**20  # Linux: KiB


def main(argv: Optional[List[str]] = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--config", required=True)
    p.add_argument("--arm", choices=sorted(recipe.ARMS), help="overrides [sampler] arm")
    p.add_argument("--lora", choices=("on", "off"), help="overrides [lora] enabled")
    p.add_argument("--max-steps", type=int, help="overrides [grpo] max_steps")
    p.add_argument("--output-dir", help="overrides [run] output_dir")
    p.add_argument("--dry-run", action="store_true", help="build and check the task pool, then stop (no torch)")
    a = p.parse_args(argv)

    cfg = recipe.load_config(a.config, arm=a.arm)
    if a.lora:
        cfg["lora"]["enabled"] = a.lora == "on"
    if a.max_steps is not None:
        cfg["grpo"]["max_steps"] = a.max_steps
    out = Path(a.output_dir or cfg["run"]["output_dir"])
    if not out.is_absolute():
        out = HERE / out
    out.mkdir(parents=True, exist_ok=True)
    arm = cfg["sampler"]["arm"]
    print(f"config {a.config} (sha256 {recipe.config_sha256(a.config)}), arm {arm}, output {out}")

    t0 = time.time()
    pool = recipe.build_pool(cfg, cache=out / "pool.jsonl")
    rows = recipe.build_rows(pool, cfg["data"]["template"])
    t_pool = time.time() - t0
    by_dom: Dict[str, int] = {}
    for r in rows:
        by_dom[r["domain"]] = by_dom.get(r["domain"], 0) + 1
    print(f"pool: {len(pool)} train tasks (hash {recipe.pool_sha256(pool)}) in {t_pool:.0f} s; per cell {by_dom}; "
          f"must-escalate {sum(r['must_escalate'] for r in rows)}")
    if a.dry_run:
        return 0

    import torch
    from datasets import Dataset
    from transformers import AutoModelForCausalLM, AutoTokenizer, TrainerCallback
    from trl import GRPOConfig, GRPOTrainer

    m = cfg["model"]
    cuda = torch.cuda.is_available()
    bf16_ok = cuda and torch.cuda.is_bf16_supported()
    dtype = m["dtype"]
    if dtype == "auto":
        # Full fine-tuning keeps float32 master weights (bf16 weights would round away
        # updates of lr 1e-6) and computes in bf16 through autocast; LoRA trains float32
        # adapters, so its frozen base can be stored in bf16.
        dtype = "bfloat16" if cfg["lora"]["enabled"] and bf16_ok else "float32"
    tok = AutoTokenizer.from_pretrained(m["id"], revision=m["revision"])
    model = AutoModelForCausalLM.from_pretrained(m["id"], revision=m["revision"], dtype=getattr(torch, dtype))
    peft_config = None
    if cfg["lora"]["enabled"]:
        from peft import LoraConfig

        lc = cfg["lora"]
        peft_config = LoraConfig(r=int(lc["r"]), lora_alpha=int(lc["alpha"]), lora_dropout=float(lc["dropout"]),
                                 target_modules=lc["target_modules"], task_type="CAUSAL_LM")

    gkw = dict(cfg["grpo"])
    gkw.setdefault("logging_steps", 1)
    gkw.setdefault("report_to", "none")
    gkw.setdefault("save_strategy", "steps")
    gkw.setdefault("bf16", bf16_ok)
    # TRL builds the frozen KL reference from the model id with these kwargs: pin it to
    # the same revision (it would otherwise load the latest one). It needs no master
    # weights, so it is stored in bf16 where the GPU supports it.
    gkw.setdefault("model_init_kwargs", {"revision": m["revision"], "dtype": "bfloat16" if bf16_ok else "float32"})
    args = GRPOConfig(output_dir=str(out), seed=int(cfg["run"]["seed"]), use_cpu=not cuda, **gkw)
    if arm == "prioritized" and int(os.environ.get("WORLD_SIZE", "1")) > 1:
        raise SystemExit("the prioritized arm feeds rewards back on one process only; run it on one GPU "
                         "(see docs/training.md#what-doesnt-work-yet)")

    holder: Dict[str, recipe.DomainRepeatSampler] = {}

    def feedback(domain: str, reward: float) -> None:
        if "sampler" in holder:
            holder["sampler"].update(domain, reward)

    reward = recipe.RolesReward(pool, time_limit=float(cfg["data"]["time_limit"]), feedback=feedback)

    class RolesGRPOTrainer(GRPOTrainer):
        """GRPOTrainer with the prompt order chosen by the arm's domain sampler."""

        def _get_train_sampler(self, dataset=None):
            s = recipe.DomainRepeatSampler(
                rows, arm=arm, mini_repeat_count=self.num_generations,
                batch_size=self.args.generation_batch_size // self.num_generations,
                repeat_count=self.num_iterations * self.args.steps_per_generation, seed=int(cfg["run"]["seed"]),
                config=recipe.prioritized_config(cfg) if arm == "prioritized" else None)
            if "sampler" in holder:  # a new epoch: keep the learned domain statistics
                s.sampler = holder["sampler"].sampler
            holder["sampler"] = s
            return s

    log_path = out / "train_log.jsonl"

    class Receipt(TrainerCallback):
        def __init__(self) -> None:
            self.t_last = time.time()
            self.tokens_last = 0.0

        def on_log(self, args, state, control, logs=None, **kwargs):
            if not logs or "loss" not in logs and "reward" not in logs:
                return
            now = time.time()
            rec: Dict[str, Any] = {"step": state.global_step, "wall_s": round(now - self.t_last, 2)}
            rec.update({k: (round(v, 6) if isinstance(v, float) else v) for k, v in logs.items()})
            tokens = float(logs.get("num_tokens", 0.0) or 0.0)
            rec["tokens_this_step"] = tokens - self.tokens_last
            self.tokens_last, self.t_last = tokens, now
            if "sampler" in holder:
                rec["sampler_p"] = {k: round(v, 4) for k, v in holder["sampler"].probabilities().items()}
                rec["sampler_drawn"] = holder["sampler"].drawn()
            rec["peak_rss_gb"] = round(peak_rss_gb(), 2)
            rec["load_average_1m"] = round(os.getloadavg()[0], 1)
            if torch.cuda.is_available():
                rec["peak_gpu_gb"] = round(torch.cuda.max_memory_allocated() / 2**30, 2)
            with log_path.open("a") as f:
                f.write(json.dumps(rec) + "\n")

    if log_path.exists():
        log_path.unlink()
    trainer = RolesGRPOTrainer(model=model, reward_funcs=[reward], args=args, train_dataset=Dataset.from_list(rows),
                               processing_class=tok, peft_config=peft_config, callbacks=[Receipt()])
    meta: Dict[str, Any] = {
        "label": "SMOKE TEST (plumbing only, not a result)" if cfg["run"].get("smoke") else "training run",
        "config": {k: v for k, v in cfg.items() if not k.startswith("_")},
        "config_file": os.path.relpath(cfg["_path"], HERE), "config_sha256": recipe.config_sha256(cfg["_path"]),
        "arm": arm, "versions": versions(), "hardware": hardware(), "weights_dtype": dtype, "bf16_autocast": args.bf16,
        "pool": {"tasks": len(pool), "sha256": recipe.pool_sha256(pool), "per_cell": by_dom, "seconds": round(t_pool, 1)},
        "grpo_effective": {"num_generations": trainer.num_generations,
                           "generation_batch_size": trainer.args.generation_batch_size,
                           "steps_per_generation": trainer.args.steps_per_generation,
                           "per_device_train_batch_size": trainer.args.per_device_train_batch_size,
                           "gradient_accumulation_steps": trainer.args.gradient_accumulation_steps,
                           "beta": trainer.args.beta, "loss_type": trainer.args.loss_type,
                           "reference_model": None if trainer.ref_model is None else
                           f"{m['id']}@{m['revision']} ({trainer.ref_model.dtype})",
                           "learning_rate": trainer.args.learning_rate, "max_steps": trainer.args.max_steps},
    }
    t1 = time.time()
    trainer.train()
    meta["train_seconds"] = round(time.time() - t1, 1)
    final = out / "final"
    trainer.save_model(str(final))
    tok.save_pretrained(str(final))
    meta["final"] = os.path.relpath(final, HERE)
    meta["peak_rss_gb"] = round(peak_rss_gb(), 2)
    meta["load_average_at_end_1_5_15"] = [round(x, 1) for x in os.getloadavg()]
    meta["outcomes"] = reward.counts
    meta["sampler_final_p"] = holder["sampler"].probabilities() if "sampler" in holder else {}
    meta["sampler_drawn"] = holder["sampler"].drawn() if "sampler" in holder else {}
    (out / "run.meta.json").write_text(json.dumps(meta, indent=2, default=str) + "\n")
    (final / "opsgym_train.json").write_text(json.dumps({"base_model": m["id"], "base_revision": m["revision"],
                                                          "lora": cfg["lora"]["enabled"], "arm": arm,
                                                          "config_sha256": meta["config_sha256"]}, indent=2) + "\n")
    print(f"done in {meta['train_seconds']} s; final weights in {final}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
