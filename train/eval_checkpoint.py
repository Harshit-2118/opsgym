"""Evaluate a checkpoint on the sealed roles tasks, with the shuffled-notes control.

    uv run python eval_checkpoint.py --config configs/roles_qwen2.5-3b.toml \\
        --checkpoint runs/roles-qwen2.5-3b-uniform/final --label roles-qwen2.5-3b-grpo-uniform

This is a **final-evaluation** harness: it is the only file under ``train/`` that
may unseal the roles test split and the held-out settings (``tests/test_roles_seal.py``
and ``tests/test_train_seal.py`` enforce that). Use ``--split dev`` for anything
that selects or tunes (checkpoint choice, decoding); never select on its sealed output.

The checkpoint is a directory written by ``grpo.py`` (full weights, or a LoRA adapter
on the pinned base model), or a Hugging Face model id with ``--revision`` (the
step-0 control: the base model, evaluated the same way). Decoding is greedy (the
local equivalent of the floor's temperature 0), with the same ``direct-v0`` template
and the same donor rule for the shuffled-notes control (the next seed of the run,
cyclic) as ``python -m opsgym.baselines.llm``. Rows, replies and the summary are
written in that harness's format (``opsgym.baselines.llm.roles_score_row`` and
``roles_summarise``), so they compare directly with the committed floor and baselines:

    <out-dir>/<label>.csv         one row per task and condition
    <out-dir>/<label>.jsonl       every reply
    <out-dir>/<label>.md          the summary (outcomes, sub-scores, shuffled control, paired baselines)
    <out-dir>/<label>.meta.json   model, revision, decoding, versions, hardware, timings

Streams retention (BWT, AURC) needs one checkpoint per stream phase and is not
evaluated here (docs/training.md#what-doesnt-work-yet).
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import platform
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))

import recipe  # noqa: E402

import opsgym  # noqa: E402
from opsgym import roles  # noqa: E402
from opsgym.baselines import llm as harness  # noqa: E402
from opsgym.roles.seal import unseal  # noqa: E402


def load_model(checkpoint: str, revision: Optional[str], dtype: str, device: str):
    """``(model, tokenizer, description)``. A ``grpo.py`` LoRA output is merged into
    its pinned base model."""
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    td = getattr(torch, dtype)
    path = Path(checkpoint)
    info: Dict[str, Any] = {}
    if (path / "opsgym_train.json").exists():
        info = json.loads((path / "opsgym_train.json").read_text())
    if (path / "adapter_config.json").exists():
        from peft import PeftModel

        base_id, base_rev = info.get("base_model"), info.get("base_revision")
        if not base_id:
            base_id = json.loads((path / "adapter_config.json").read_text())["base_model_name_or_path"]
        base = AutoModelForCausalLM.from_pretrained(base_id, revision=base_rev, dtype=td)
        model = PeftModel.from_pretrained(base, str(path)).merge_and_unload()
        desc = f"LoRA adapter {path.name} on {base_id}@{base_rev}"
        tok_src, tok_rev = (str(path), None) if (path / "tokenizer_config.json").exists() else (base_id, base_rev)
    else:
        model = AutoModelForCausalLM.from_pretrained(checkpoint, revision=revision, dtype=td)
        desc = f"{checkpoint}" + (f"@{revision}" if revision else "")
        tok_src, tok_rev = checkpoint, revision
    tok = AutoTokenizer.from_pretrained(tok_src, revision=tok_rev)
    tok.padding_side = "left"
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    model.to(device).eval()
    return model, tok, desc + (f" (trained: {info})" if info else "")


def generate_batch(model, tok, batch: Sequence[List[Dict[str, str]]], max_new_tokens: int, device: str
                   ) -> List[Dict[str, Any]]:
    """Greedy replies, in the harness's reply format."""
    import torch

    texts = [tok.apply_chat_template(m, tokenize=False, add_generation_prompt=True) for m in batch]
    enc = tok(texts, return_tensors="pt", padding=True, add_special_tokens=False).to(device)
    with torch.inference_mode():
        out = model.generate(**enc, max_new_tokens=max_new_tokens, do_sample=False, temperature=None, top_p=None,
                             top_k=None, pad_token_id=tok.pad_token_id)
    gen = out[:, enc["input_ids"].shape[1]:]
    eos = set([tok.eos_token_id] + list(getattr(model.generation_config, "eos_token_id", None) or []))
    replies = []
    for i in range(len(batch)):
        ids = gen[i].tolist()
        n = next((k for k, t in enumerate(ids) if t in eos), None)
        stopped = n is not None
        used = ids[:n] if stopped else [t for t in ids if t != tok.pad_token_id]
        replies.append({"text": tok.decode(used, skip_special_tokens=True), "finish_reason": "stop" if stopped else "length",
                        "prompt_tokens": int(enc["attention_mask"][i].sum()), "completion_tokens": len(used) + int(stopped),
                        "error": None})
    return replies


def main(argv: Optional[List[str]] = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--config", required=True, help="recipe config; its [eval] table gives the defaults below")
    p.add_argument("--checkpoint", required=True, help="a grpo.py output directory, or a Hugging Face model id")
    p.add_argument("--revision", help="Hugging Face revision (for a model id)")
    p.add_argument("--label", required=True, help="output file name; prefix SMOKE runs with 'smoke-'")
    p.add_argument("--split", choices=("test", "dev"), help="default: [eval] split")
    p.add_argument("--seeds", type=int, help="the first N seeds of the split (default: [eval] seeds)")
    p.add_argument("--settings", help="comma-separated (default: [eval] settings)")
    p.add_argument("--families", default="jobshop,roster")
    p.add_argument("--conditions", help="subset of normal,shuffled (default: [eval] conditions)")
    p.add_argument("--max-new-tokens", type=int)
    p.add_argument("--batch-size", type=int)
    p.add_argument("--dtype", default="auto")
    p.add_argument("--out-dir", default=str(REPO / "benchmarks" / "results" / "train"))
    p.add_argument("--note", action="append", default=[], metavar="KEY=VALUE")
    a = p.parse_args(argv)

    cfg = recipe.load_config(a.config)
    ev = cfg["eval"]
    split = a.split or ev.get("split", "test")
    n_seeds = a.seeds or int(ev.get("seeds", 30))
    settings = a.settings.split(",") if a.settings else list(ev.get("settings", ["easy", "medium"]))
    conditions = a.conditions.split(",") if a.conditions else list(ev.get("conditions", ["normal", "shuffled"]))
    template = ev.get("template", "direct-v0")
    max_new = a.max_new_tokens or int(ev.get("max_new_tokens", 512))
    bs = a.batch_size or int(ev.get("batch_size", 8))
    families = [harness.ROLES_PREFIX + f for f in a.families.split(",")]
    for c in conditions:
        if c not in harness.ROLES_CONDITIONS:
            raise SystemExit(f"unknown condition {c!r}")
    seeds = list(roles.split_seeds(split, n_seeds))

    import torch

    device = "cuda" if torch.cuda.is_available() else "cpu"
    dtype = a.dtype
    if dtype == "auto":
        dtype = "bfloat16" if device == "cuda" and torch.cuda.is_bf16_supported() else "float32"
    t_load = time.time()
    model, tok, desc = load_model(a.checkpoint, a.revision, dtype, device)
    t_load = time.time() - t_load

    # Tasks. Sealed seeds and settings are unsealed here, for this final evaluation only.
    t_gen = time.time()
    tasks: Dict[Tuple[str, str, int], Any] = {}
    with unseal("final evaluation of a trained checkpoint (train/eval_checkpoint.py)"):
        for fam in families:
            for st in settings:
                for s in seeds:
                    tasks[(fam, st, s)] = harness.make_task(fam, s, st, float(cfg["data"]["time_limit"]))
    t_gen = time.time() - t_gen

    jobs: List[Tuple[str, str, int, str, Optional[int], List[Dict[str, str]]]] = []
    for fam in families:
        for st in settings:
            for s in seeds:
                for cond in conditions:
                    task, donor_seed, prompt = tasks[(fam, st, s)], None, None
                    if cond == "shuffled":
                        donor_seed = seeds[(seeds.index(s) + 1) % len(seeds)]
                        prompt = harness.roles_prompt(task, tasks[(fam, st, donor_seed)].instance["notes"])
                    jobs.append((fam, st, s, cond, donor_seed, harness.build_messages(task, template, prompt=prompt)))

    out_dir = Path(a.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path, jsonl_path = out_dir / f"{a.label}.csv", out_dir / f"{a.label}.jsonl"
    rows: List[Dict[str, Any]] = []
    t_run = time.time()
    with csv_path.open("w", newline="") as fc, jsonl_path.open("w") as fj:
        w = csv.DictWriter(fc, fieldnames=harness.ROLES_FIELDS)
        w.writeheader()
        for i in range(0, len(jobs), bs):
            chunk = jobs[i:i + bs]
            t0 = time.time()
            replies = generate_batch(model, tok, [j[5] for j in chunk], max_new, device)
            dt = (time.time() - t0) / len(chunk)
            for (fam, st, s, cond, donor, _), reply in zip(chunk, replies):
                task = tasks[(fam, st, s)]
                row = harness.roles_score_row(task, reply, model=a.label, template=template, seconds=dt,
                                              condition=cond, donor_seed=donor)
                rows.append(row)
                w.writerow(row)
                fj.write(json.dumps({"family": fam, "difficulty": st, "seed": s, "id": task.id, "template": template,
                                     "finish_reason": reply["finish_reason"], "error": None, "reply": reply["text"],
                                     "condition": cond, "donor_seed": donor}) + "\n")
            fc.flush()
            fj.flush()
            print(f"[{min(i + bs, len(jobs))}/{len(jobs)}] {dt:.1f} s per reply", flush=True)
    t_run = time.time() - t_run

    import ortools
    import transformers

    meta = {
        "label": a.label + ("  (SMOKE TEST: plumbing only, not a result)" if cfg["run"].get("smoke") else ""),
        "model": desc,
        "template": f"{template} (sha256 {harness.template_sha256(template)}, text in src/opsgym/baselines/llm.py)",
        "decoding": f"greedy (do_sample=False), max_new_tokens {max_new}, batch {bs}, left padding, dtype {dtype}, "
                    f"device {device}",
        "tasks": f"families {','.join(families)}; settings {','.join(settings)}; {split}-split seeds "
                 f"{seeds[0]}..{seeds[-1]}; conditions {','.join(conditions)}",
        "config": f"{Path(a.config).name} (sha256 {recipe.config_sha256(a.config)})",
        "opsgym": f"{opsgym.__version__} (commit {harness._git_commit()})",
        "python": platform.python_version(),
        "torch": torch.__version__,
        "transformers": transformers.__version__,
        "ortools": ortools.__version__,
        "machine": f"{platform.machine()}, " + (torch.cuda.get_device_name(0) if device == "cuda" else "CPU only")
                   + f", {os.cpu_count()} logical CPUs, torch threads {torch.get_num_threads()}, load average at end "
                   + "/".join(f"{x:.0f}" for x in os.getloadavg()),
        "timings": f"model load {t_load:.0f} s, task generation {t_gen:.0f} s, generation and scoring {t_run:.0f} s",
    }
    for note in a.note:
        k, _, v = note.partition("=")
        meta[k.strip()] = v.strip()
    (out_dir / f"{a.label}.meta.json").write_text(json.dumps(meta, indent=2) + "\n")
    # Paired comparisons against every committed sealed baseline row file (the public
    # settings and the held-out variants), matched by seed and checked by instance hash.
    base_rows: List[Dict[str, Any]] = []
    if split == "test":
        for path in sorted((REPO / "benchmarks" / "results" / "roles").glob("roles_v0_test*.csv")):
            if not path.stem.endswith("_instances"):
                base_rows += harness._read_csv(path)
    (out_dir / f"{a.label}.md").write_text(harness.roles_summarise(rows, meta, base_rows))
    print(f"wrote {len(rows)} rows and the summary to {out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
