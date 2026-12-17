"""Stream baselines: evaluation matrices R and retention metrics over stream seeds.

For every stream and stream seed it records the evaluation matrix R[i][j] (score
on phase j's sealed evaluation set after training through phase i) and the
initial scores b[j] for:

* fixed policies with no training: random, greedy, oracle (identical rows);
* the toy learning reference (a heuristic-choosing bandit, opsgym.streams.baselines)
  trained with three schedules: sequential (current phase only), uniform replay
  over all phases seen so far, and the prioritised curriculum sampler.

Scores are mean linear verifier rewards. Outputs (in --out-dir):

* streams_eval_v0.csv    one row per evaluation task: every arm's reward and the oracle's
* streams_R_v0.csv       one row per (stream, stream seed, method, row, phase); row "b" is b[j]
* streams_metrics_v0.csv one row per (stream, stream seed, method): ACC, BWT, FWT, forgetting, AURC, TTD
* streams_v0.md          means with 95% CIs, mean R matrices, and curriculum - uniform paired differences

    python benchmarks/streams_benchmark.py --seeds 30 --jobs 8
    python benchmarks/streams_benchmark.py --seeds 1 --streams Recurring --check-committed
"""

from __future__ import annotations

import argparse
import csv
import os
import platform
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import opsgym
from opsgym.streams import STREAMS, get_stream, mean_ci95, retention_metrics, run_learner
from opsgym.streams.baselines import ARMS, EvalTable, evaluate_eval_spec
from opsgym.streams.spec import EVAL_SIZE, TaskSpec

HERE = Path(__file__).resolve().parent
FIXED = ("random", "greedy", "oracle")
SCHEDULES = ("sequential", "uniform", "curriculum")
METHODS = FIXED + tuple(f"bandit-{s}" for s in SCHEDULES)
METRICS = ("acc", "bwt", "fwt", "forgetting", "aurc", "ttd", "ttd_decayed")
R_FIELDS = ["stream", "stream_seed", "method", "row", "phase", "score"]
M_FIELDS = ["stream", "stream_seed", "method"] + list(METRICS)
E_FIELDS = ["stream", "distribution", "component", "task_seed", "task_id"] + list(ARMS) + ["oracle"]


def eval_job(args: Tuple[dict, List[str], float]) -> Dict[str, float]:
    spec, salts, time_limit = args
    return evaluate_eval_spec(TaskSpec.from_dict(spec), salts, time_limit)


def build_tables(streams: List[str], salts: List[str], eval_size: int, jobs: int, time_limit: float):
    """Evaluate every distinct evaluation task once (shared by returning phases)."""
    work, index = [], {}
    for name in streams:
        st = get_stream(name)
        for j in range(st.n_phases):
            for spec in st.eval_specs(j, eval_size):
                key = (name, spec.distribution, spec.component, spec.seed)
                if key not in index:
                    index[key] = len(work)
                    work.append(spec)
    args = [(s.to_dict(), salts, time_limit) for s in work]
    if jobs > 1:
        with ProcessPoolExecutor(jobs) as ex:
            results = list(ex.map(eval_job, args, chunksize=4))
    else:
        results = [eval_job(a) for a in args]
    tables, rows = {}, []
    for name in streams:
        st = get_stream(name)
        specs, arms = {}, {}
        for j in range(st.n_phases):
            specs[j] = st.eval_specs(j, eval_size)
            arms[j] = [results[index[(name, s.distribution, s.component, s.seed)]] for s in specs[j]]
        tables[name] = EvalTable(specs, arms)
    for (name, dist, comp, seed), k in index.items():
        spec, res = work[k], results[k]
        rows.append({"stream": name, "distribution": dist, "component": comp, "task_seed": seed,
                     "task_id": spec.task().id, **{a: f"{res[a]:.6f}" for a in ARMS}, "oracle": f"{res['oracle']:.6f}"})
    return tables, rows


def stream_seed_job(args) -> List[dict]:
    """All methods for one (stream, stream seed): R matrices and b."""
    name, seed, table, steps, pool, time_limit = args
    st = get_stream(name)
    T = st.n_phases
    out = []
    fixed = {
        "random": lambda s: f"random@{seed}",
        "greedy": lambda s: "greedy",
        "oracle": lambda s: "oracle",
    }
    for method, choose in fixed.items():
        row = [table.score(st, j, choose) for j in range(T)]
        out.append({"stream": name, "stream_seed": seed, "method": method, "R": [row] * T, "b": row})
    cache: Dict[str, Dict[str, float]] = {}
    for sched in SCHEDULES:
        R, b, _ = run_learner(st, seed, table, sampler=sched, steps_per_phase=steps, pool=pool,
                              train_cache=cache, time_limit=time_limit)
        out.append({"stream": name, "stream_seed": seed, "method": f"bandit-{sched}", "R": R, "b": b})
    return out


def f6(x: Optional[float]) -> str:
    return "" if x is None else f"{x:.6f}"


def fmt(m: float, hw: Optional[float]) -> str:
    return f"{m:.3f}" if hw is None else f"{m:.3f} ± {hw:.3f}"


def summarise(results: List[dict], metric_rows: List[dict], meta: Dict[str, str], streams: List[str]) -> str:
    out = ["# opsgym stream baselines v0 (generated)", ""]
    out += [f"- {k}: {v}" for k, v in meta.items()]
    out += ["", "Mean ± 95% CI (Student t) over stream seeds. Scores are mean linear verifier rewards on each "
            "phase's sealed evaluation set. TTD is censored at T - j for phases that never decay (a lower bound); "
            "`decayed` is the mean number of phases (of T - 1) that decayed. Fixed policies have identical rows, "
            "so their BWT, FWT and forgetting are exactly 0, and greedy and oracle are deterministic (CI 0).", ""]
    by = {}
    for r in metric_rows:
        by.setdefault((r["stream"], r["method"]), []).append(r)
    for name in streams:
        st = get_stream(name)
        out += [f"## {name}", "", st.description, "",
                "Phases: " + " → ".join(f"`{p.name}`" for p in st.phases), "",
                "| method | ACC | BWT | FWT | forgetting | AURC | TTD (δ=0.05) | decayed |",
                "|---|---|---|---|---|---|---|---|"]
        for method in METHODS:
            g = by.get((name, method), [])
            if not g:
                continue
            cells = [fmt(*mean_ci95([float(r[m]) for r in g])) for m in METRICS]
            out.append(f"| {method} | " + " | ".join(cells) + " |")
        out += ["", "Mean R (rows: after training through phase i; columns: phase j) for the bandit:", ""]
        for sched in SCHEDULES:
            rs = [r for r in results if r["stream"] == name and r["method"] == f"bandit-{sched}"]
            T = st.n_phases
            mean = [[sum(r["R"][i][j] for r in rs) / len(rs) for j in range(T)] for i in range(T)]
            b = [sum(r["b"][j] for r in rs) / len(rs) for j in range(T)]
            out += [f"`bandit-{sched}`", "", "| | " + " | ".join(p.name for p in st.phases) + " |",
                    "|---|" + "---|" * T, "| b (untrained) | " + " | ".join(f"{x:.3f}" for x in b) + " |"]
            out += [f"| after {st.phases[i].name} | " + " | ".join(f"{x:.3f}" for x in mean[i]) + " |" for i in range(T)]
            out.append("")
        cur = {int(r["stream_seed"]): r for r in by.get((name, "bandit-curriculum"), [])}
        uni = {int(r["stream_seed"]): r for r in by.get((name, "bandit-uniform"), [])}
        seeds = sorted(set(cur) & set(uni))
        if seeds:
            out += ["Paired difference, curriculum − uniform replay (same stream seeds):", "",
                    "| metric | curriculum − uniform |", "|---|---|"]
            for m in ("acc", "bwt", "forgetting", "aurc"):
                out.append(f"| {m.upper() if m != 'forgetting' else m} | "
                           + fmt(*mean_ci95([float(cur[s][m]) - float(uni[s][m]) for s in seeds])) + " |")
            out.append("")
    return "\n".join(out) + "\n"


def git_commit() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=HERE, capture_output=True,
                              text=True, check=True).stdout.strip()
    except Exception:
        return "unknown"


def main(argv: Optional[List[str]] = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--seeds", type=int, default=30, help="stream seeds 0..N-1")
    p.add_argument("--streams", default=",".join(STREAMS))
    p.add_argument("--steps-per-phase", type=int, default=150)
    p.add_argument("--pool", type=int, default=32, help="training seeds per (phase, component) per stream seed")
    p.add_argument("--eval-size", type=int, default=EVAL_SIZE)
    p.add_argument("--jobs", type=int, default=1)
    p.add_argument("--time-limit", type=float, default=60.0)
    p.add_argument("--out-dir", default=str(HERE / "results" / "streams"))
    p.add_argument("--check-committed", action="store_true",
                   help="compare R and metric rows with the committed CSVs instead of writing files")
    a = p.parse_args(argv)
    os.environ.setdefault("OPSGYM_SOLVER_WORKERS", "1")
    streams = a.streams.split(",")
    seeds = list(range(a.seeds))
    t0 = time.time()
    tables, eval_rows = build_tables(streams, [str(s) for s in seeds], a.eval_size, a.jobs, a.time_limit)
    t_eval = time.time() - t0
    jobs = [(n, s, tables[n], a.steps_per_phase, a.pool, a.time_limit) for n in streams for s in seeds]
    results: List[dict] = []
    if a.jobs > 1:
        with ProcessPoolExecutor(a.jobs) as ex:
            for r in ex.map(stream_seed_job, jobs, chunksize=1):
                results += r
    else:
        for j in jobs:
            results += stream_seed_job(j)
    elapsed = time.time() - t0
    r_rows, m_rows = [], []
    for r in results:
        T = len(r["b"])
        for j in range(T):
            r_rows.append({"stream": r["stream"], "stream_seed": r["stream_seed"], "method": r["method"],
                           "row": "b", "phase": j, "score": f6(r["b"][j])})
        for i in range(T):
            for j in range(T):
                r_rows.append({"stream": r["stream"], "stream_seed": r["stream_seed"], "method": r["method"],
                               "row": i, "phase": j, "score": f6(r["R"][i][j])})
        m = retention_metrics(r["R"], r["b"]).to_dict()
        m_rows.append({"stream": r["stream"], "stream_seed": r["stream_seed"], "method": r["method"],
                       **{k: f6(m[k]) if k != "ttd_decayed" else m[k] for k in METRICS}})
    out = Path(a.out_dir)
    if a.check_committed:
        bad = 0
        for fname, rows, keys in (("streams_R_v0.csv", r_rows, ("stream", "stream_seed", "method", "row", "phase")),
                                  ("streams_metrics_v0.csv", m_rows, ("stream", "stream_seed", "method"))):
            with (out / fname).open() as f:
                ref = {tuple(row[k] for k in keys): row for row in csv.DictReader(f)}
            for row in rows:
                old = ref.get(tuple(str(row[k]) for k in keys))
                if old is None or any(str(row[k]) != old[k] for k in row):
                    bad += 1
                    print("MISMATCH", fname, {k: (row[k], old and old.get(k)) for k in row}, file=sys.stderr)
            print(f"checked {len(rows)} rows against {fname}")
        print(f"{bad} mismatches")
        return 1 if bad else 0
    out.mkdir(parents=True, exist_ok=True)
    for fname, rows, fields in (("streams_eval_v0.csv", eval_rows, E_FIELDS), ("streams_R_v0.csv", r_rows, R_FIELDS),
                                ("streams_metrics_v0.csv", m_rows, M_FIELDS)):
        with (out / fname).open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(rows)
    import ortools

    meta = {
        "stream seeds": f"0..{a.seeds - 1}",
        "evaluation set": f"{a.eval_size} sealed test-split tasks per component per phase (returning phases share theirs)",
        "training": f"{a.steps_per_phase} steps per phase; pool of {a.pool} training seeds per (phase, component) "
                    "per stream seed",
        "bandit": "epsilon 0.2, alpha 0.1 (unbiased constant step size), keyed by family, arms " + ", ".join(ARMS),
        "opsgym": f"{opsgym.__version__} (commit {git_commit()})",
        "python": platform.python_version(),
        "ortools": ortools.__version__,
        "wall time": f"{elapsed:.0f} s ({t_eval:.0f} s evaluation tables) with {a.jobs} processes",
    }
    (out / "streams_v0.md").write_text(summarise(results, m_rows, meta, streams))
    print(f"wrote {len(r_rows)} R rows and {len(m_rows)} metric rows to {out} in {elapsed:.0f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
