"""In-context retention on a stream, with a language model (docs/streams.md#language-model-in-context).

No training. The model's only "memory" of the stream is its context: after phase
``i`` it holds the ``--shots`` most recent worked examples of each family from
phase ``i``'s training generator (the task prompt and the reference answer as a
prior chat turn). That is a sliding window, the in-context analogue of sequential
training without replay. We then ask the model for answers on a fixed subset of
the **sealed** evaluation set of phase 0 (the early phase) and, with
``--diagonal``, of phase ``i`` itself:

* ``memory -1`` (no examples): ``b[0]``, the zero-shot score on phase 0;
* ``memory i`` on phase 0, for every phase ``i``: ``R[i][0]``, the retention curve
  of the early phase as the window drifts to larger instances;
* ``memory i`` on phase ``i`` (``--diagonal``): ``R[i][i]``.

Every reply is scored by :func:`opsgym.verify` (the linear reward in [0, 1]).
Requests use the harness's client and its ``direct-v0`` template
(:mod:`opsgym.baselines.llm`); the worked examples are the exact reference
solutions of train-split tasks, so no evaluation task is ever shown. The random
and greedy rewards of the same evaluation tasks are reported alongside.

    python benchmarks/streams_llm.py --base-url http://127.0.0.1:8080/v1 --model m --label m \\
        --stream ScaleDrift --per-component 5 --shots 1 --diagonal

Outputs ``benchmarks/results/streams/llm/<label>.{csv,jsonl,md,meta.json}``; an
interrupted run resumes.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import platform
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import opsgym
from opsgym.baselines.llm import TEMPLATES, chat_completion, mean_ci, template_sha256
from opsgym.core import get_family, make_rng
from opsgym.streams import get_stream
from opsgym.streams.spec import TaskSpec

HERE = Path(__file__).resolve().parent
OUT = HERE / "results" / "streams" / "llm"
TEMPLATE = "direct-v0"
FIELDS = ["stream", "memory", "eval_phase", "component", "family", "difficulty", "seed", "index", "outcome",
          "feasible", "gap", "reward", "random_reward", "greedy_reward", "demo_seeds", "prompt_tokens",
          "completion_tokens", "finish_reason", "seconds"]


def demo_specs(stream: str, phase: int, stream_seed: int, shots: int) -> Dict[str, List[TaskSpec]]:
    """The context memory after ``phase``: per family, the ``shots`` most recent
    training tasks of that family's component in ``phase`` (train seeds only)."""
    s = get_stream(stream)
    out: Dict[str, List[TaskSpec]] = {}
    for comp in s.phases[phase].components:
        out[comp.family] = [s.train_spec(phase, stream_seed, n, component=comp.key) for n in range(shots)]
    return out


def answer_text(obj: Dict[str, Any]) -> str:
    return "```json\n" + json.dumps(obj) + "\n```"


def messages_for(task: Any, demos: Sequence[Any]) -> List[Dict[str, str]]:
    """``direct-v0`` with worked examples as earlier chat turns."""
    t = TEMPLATES[TEMPLATE]
    msgs = [{"role": "system", "content": t["system"]}]
    for d in demos:
        msgs.append({"role": "user", "content": t["user"].replace("{prompt}", d.prompt)})
        msgs.append({"role": "assistant", "content": answer_text(d.reference.solution)})
    msgs.append({"role": "user", "content": t["user"].replace("{prompt}", task.prompt)})
    return msgs


def baselines(task: Any) -> Tuple[float, float]:
    fam = get_family(task.family)
    rnd = fam.random_solution(task.instance, make_rng("streams-llm-random", task.family, task.difficulty, task.seed))
    return opsgym.verify(task, rnd).reward, opsgym.verify(task, fam.heuristic(task.instance)).reward


def outcome_of(score: Any) -> str:
    if not score.parsed:
        return "no_json"
    return "feasible" if score.feasible else "infeasible"


def plan(stream: str, diagonal: bool) -> List[Tuple[int, int]]:
    """(memory phase, evaluation phase) cells, in run order; memory -1 = no examples."""
    T = get_stream(stream).n_phases
    cells = [(-1, 0)] + [(i, 0) for i in range(T)]
    if diagonal:
        cells += [(i, i) for i in range(1, T)]
    return cells


def summarise(rows: List[Dict[str, Any]], meta: Dict[str, Any], stream: str) -> str:
    s = get_stream(stream)
    cells: Dict[Tuple[int, int], List[Dict[str, Any]]] = {}
    for r in rows:
        cells.setdefault((int(r["memory"]), int(r["eval_phase"])), []).append(r)
    out = ["# opsgym stream in-context language-model run (generated)", ""] + [f"- {k}: {v}" for k, v in meta.items()]
    out += ["", "`memory i`: the context holds worked examples from phase i's training generator (`-1`: none). "
            "Reward: mean ± 95% CI over the evaluation tasks (Student t). `random` and `greedy`: the same tasks. "
            "Feasible: answers that satisfy every rule.", "",
            "| memory | evaluated on | n | feasible | LLM reward | random | greedy |", "|---|---|---|---|---|---|---|"]
    for (m, j) in sorted(cells, key=lambda k: (k[1] != 0, k[0], k[1])):
        g = cells[(m, j)]
        lm, lci = mean_ci([float(r["reward"]) for r in g])
        rm, rci = mean_ci([float(r["random_reward"]) for r in g])
        gm, gci = mean_ci([float(r["greedy_reward"]) for r in g])
        mem = "none" if m < 0 else f"{m} ({s.phases[m].name})"
        out.append(f"| {mem} | {j} ({s.phases[j].name}) | {len(g)} | {sum(int(r['feasible']) for r in g)} | "
                   f"{_f(lm, lci)} | {_f(rm, rci)} | {_f(gm, gci)} |")
    base = {(r["component"], int(r["index"])): float(r["reward"]) for r in cells.get((0, 0), [])}
    if base:
        out += ["", "## Retention of the early phase", "",
                "Paired over the same phase-0 evaluation tasks: R[i][0] - R[0][0] (mean ± 95% CI).", "",
                "| memory | R[i][0] - R[0][0] | tasks whose reward changed |", "|---|---|---|"]
        for m in sorted({m for m, j in cells if j == 0 and m > 0}):
            cur = {(r["component"], int(r["index"])): float(r["reward"]) for r in cells[(m, 0)]}
            keys = sorted(set(base) & set(cur))
            dm, dci = mean_ci([cur[k] - base[k] for k in keys])
            out.append(f"| {m} ({s.phases[m].name}) | {_f(dm, dci)} | {sum(1 for k in keys if cur[k] != base[k])} |")
    out += ["", "## Per component", "", "| memory | evaluated on | component | n | feasible | LLM reward | greedy |",
            "|---|---|---|---|---|---|---|"]
    for (m, j) in sorted(cells, key=lambda k: (k[1] != 0, k[0], k[1])):
        by: Dict[str, List[Dict[str, Any]]] = {}
        for r in cells[(m, j)]:
            by.setdefault(r["component"], []).append(r)
        for comp, g in by.items():
            lm, lci = mean_ci([float(r["reward"]) for r in g])
            gm, gci = mean_ci([float(r["greedy_reward"]) for r in g])
            out.append(f"| {m} | {j} | {comp} | {len(g)} | {sum(int(r['feasible']) for r in g)} | {_f(lm, lci)} | "
                       f"{_f(gm, gci)} |")
    return "\n".join(out) + "\n"


def _f(m: Optional[float], ci: Optional[float]) -> str:
    if m is None:
        return "n/a"
    return f"{m:.3f}" if ci is None else f"{m:.3f} ± {ci:.3f}"


def _read(path: Path) -> List[Dict[str, str]]:
    if not path.exists():
        return []
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def main(argv: Optional[List[str]] = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--base-url")
    p.add_argument("--model")
    p.add_argument("--api-key", default=os.environ.get("OPSGYM_LLM_API_KEY"))
    p.add_argument("--label", required=True)
    p.add_argument("--stream", default="ScaleDrift")
    p.add_argument("--stream-seed", type=int, default=0)
    p.add_argument("--per-component", type=int, default=5, help="evaluation tasks per component (the first N)")
    p.add_argument("--shots", type=int, default=1, help="worked examples per family in the context")
    p.add_argument("--diagonal", action="store_true", help="also evaluate phase i with memory i (R[i][i])")
    p.add_argument("--max-tokens", type=int, default=768)
    p.add_argument("--time-limit", type=float, default=60.0)
    p.add_argument("--out-dir", default=str(OUT))
    p.add_argument("--note", action="append", default=[], metavar="KEY=VALUE")
    p.add_argument("--summary-only", action="store_true")
    a = p.parse_args(argv)
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    csv_path, jsonl_path, meta_path = (out / f"{a.label}.{x}" for x in ("csv", "jsonl", "meta.json"))
    rows: List[Dict[str, Any]] = _read(csv_path)
    if a.summary_only:
        meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}
        (out / f"{a.label}.md").write_text(summarise(rows, meta, a.stream))
        return 0
    if not a.base_url or not a.model:
        p.error("give --base-url and --model")
    import ortools

    s = get_stream(a.stream)
    meta: Dict[str, Any] = {
        "model": a.model,
        "stream": f"{s.name} v{s.version}, stream seed {a.stream_seed}",
        "evaluation": f"the first {a.per_component} tasks of each component of the sealed evaluation sets",
        "context": f"{a.shots} worked example(s) per family from the memory phase's training generator "
                   "(prompt, then the exact reference answer as the assistant turn)",
        "template": f"{TEMPLATE} (sha256 {template_sha256(TEMPLATE)}), worked examples as prior turns",
        "decoding": f"temperature 0, top_p 1, max_tokens {a.max_tokens}, seed 0",
        "opsgym": f"{opsgym.__version__} (commit {_git()})",
        "python": platform.python_version(),
        "ortools": ortools.__version__,
    }
    for note in a.note:
        k, _, v = note.partition("=")
        meta[k.strip()] = v.strip()
    done = {(r["memory"], r["eval_phase"], r["component"], r["index"]) for r in rows}
    if not csv_path.exists():
        with csv_path.open("w", newline="") as f:
            csv.DictWriter(f, fieldnames=FIELDS).writeheader()
    t_start = time.time()
    solved: Dict[Tuple[int, str, int], Any] = {}
    for m, j in plan(a.stream, a.diagonal):
        evals = [sp for sp in s.eval_specs(j) if sp.index < a.per_component]
        demos = demo_specs(a.stream, m, a.stream_seed, a.shots) if m >= 0 else {}
        demo_tasks = {f: [sp.task() for sp in specs] for f, specs in demos.items()}
        for d in (t for ts in demo_tasks.values() for t in ts):
            d.solve(a.time_limit)
        for sp in evals:
            key = (str(m), str(j), sp.component, str(sp.index))
            if key in done:
                continue
            if (j, sp.component, sp.index) not in solved:
                solved[(j, sp.component, sp.index)] = sp.task()
                solved[(j, sp.component, sp.index)].solve(a.time_limit)
            task = solved[(j, sp.component, sp.index)]
            ctx = demo_tasks.get(task.family, [])
            t0 = time.time()
            reply = chat_completion(a.base_url, a.model, messages_for(task, ctx), api_key=a.api_key,
                                    max_tokens=a.max_tokens, seed=0)
            dt = time.time() - t0
            score = opsgym.verify(task, reply["text"]) if reply["error"] is None else None
            rnd, grd = baselines(task)
            row = {"stream": s.name, "memory": m, "eval_phase": j, "component": sp.component, "family": task.family,
                   "difficulty": task.difficulty, "seed": task.seed, "index": sp.index,
                   "outcome": "error" if score is None else outcome_of(score),
                   "feasible": int(bool(score and score.feasible)),
                   "gap": "" if score is None or score.gap is None else f"{score.gap:.6f}",
                   "reward": f"{(score.reward if score else 0.0):.6f}", "random_reward": f"{rnd:.6f}",
                   "greedy_reward": f"{grd:.6f}", "demo_seeds": " ".join(str(t.seed) for t in ctx),
                   "prompt_tokens": reply.get("prompt_tokens") or "", "completion_tokens": reply.get("completion_tokens") or "",
                   "finish_reason": reply.get("finish_reason") or "", "seconds": f"{dt:.2f}"}
            rows.append(row)
            with csv_path.open("a", newline="") as f:
                csv.DictWriter(f, fieldnames=FIELDS).writerow(row)
            with jsonl_path.open("a") as f:
                f.write(json.dumps({"memory": m, "eval_phase": j, "component": sp.component, "index": sp.index,
                                    "id": task.id, "error": reply["error"], "reply": reply["text"]}) + "\n")
            print(f"memory {m} -> phase {j} {task.id}: {row['outcome']} reward={row['reward']} {dt:.0f}s", flush=True)
    meta["wall time (this invocation)"] = f"{time.time() - t_start:.0f} s"
    meta_path.write_text(json.dumps(meta, indent=2) + "\n")
    (out / f"{a.label}.md").write_text(summarise(rows, meta, a.stream))
    return 0


def _git() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=HERE, capture_output=True, text=True,
                              check=True).stdout.strip()
    except Exception:
        return "unknown"


if __name__ == "__main__":
    sys.exit(main())
