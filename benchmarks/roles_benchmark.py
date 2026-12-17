"""Baselines for the roles line (docs/roles.md#baselines).

For every (family, setting, seed): generate the task, solve the oracle reference,
then score every policy in ``opsgym.roles.baselines.POLICIES`` twice:

* ``normal``: the task as generated;
* ``shuffled``: the negative control. The note text that the text readers see is
  replaced by the notes of another task of the same (family, setting) (a cyclic
  shift over the seeds). The world, and so the score, is unchanged.

Writes one CSV row per (family, setting, seed, condition, policy) and a Markdown
summary. The test split (seeds 0..9999) and the ``heldout`` setting are sealed:
only ``--split test`` unseals them, and it is the only code in the repository
allowed to (``tests/test_roles_seal.py``).

    python benchmarks/roles_benchmark.py --split dev --seeds 30 --jobs 8     # development
    python benchmarks/roles_benchmark.py --split test --seeds 30 --jobs 8    # final, sealed
    python benchmarks/roles_benchmark.py --split dev --seeds 2 --check-committed
    # the held-out generator variant (sealed for every seed), in its own files:
    python benchmarks/roles_benchmark.py --split test --seeds 30 --settings heldout_kinds \
        --out-name roles_v0_test_heldout_kinds
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import platform
import statistics
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import opsgym
from opsgym import roles
from opsgym.baselines.llm import mean_ci
from opsgym.roles import seal
from opsgym.roles.baselines import BASELINES, DIAGNOSTICS, NON_ORACLE, POLICIES, TEXT_READERS, act
from opsgym.roles.core import RoleTask

HERE = Path(__file__).resolve().parent
OUT = HERE / "results" / "roles"
FIELDS = [
    "family", "setting", "split", "seed", "condition", "policy", "must_escalate", "action", "outcome", "reward",
    "feasible", "inv_total", "inv_kept", "kept_by_stakeholder", "distance", "min_change", "minimal_change",
    "decoys_total", "decoys_obeyed", "costly_decoys", "costly_decoys_obeyed", "conflicts_valid", "instance_sha256",
]
CONDITIONS = ("normal", "shuffled")
SETTINGS = ("easy", "medium", "hard", "heldout", "heldout_kinds")


def _unsealed(split: str, setting: str):
    if split == "test" or setting in seal.SEALED_SETTINGS:
        if split != "test":
            raise SystemExit(f"the {setting} setting is sealed: run it with --split test")
        return seal.unseal("final roles benchmark (benchmarks/roles_benchmark.py --split test)")
    import contextlib

    return contextlib.nullcontext()


def instance_sha(task: RoleTask) -> str:
    blob = json.dumps({"instance": task.instance, "hidden": {k: v for k, v in task.hidden.items() if k != "generation"}},
                      sort_keys=True)
    return hashlib.sha256(blob.encode()).hexdigest()[:16]


def gen_cell(args: Tuple[str, str, str, int, float]) -> Dict[str, Any]:
    fam, setting, split, seed, tl = args
    with _unsealed(split, setting):
        t0 = time.perf_counter()
        task = roles.generate(fam, seed, setting)
        gen_s = time.perf_counter() - t0
    task.solve(tl)
    return {"task": task.to_dict(include_reference=True, include_timing=True), "gen_seconds": gen_s}


def score_cell(args: Tuple[Dict[str, Any], List[str], str, float]) -> List[Dict[str, Any]]:
    td, donor_notes, split, tl = args
    task = RoleTask.from_dict(td)
    sha = instance_sha(task)
    costs = task.hidden["generation"]["decoy_costs"]
    costly = {c["id"] for c, cost in zip(task.hidden["decoys"], costs) if cost is None or cost > 0}
    rows = []
    for cond in CONDITIONS:
        notes = donor_notes if cond == "shuffled" else None
        for pol in POLICIES:
            ans = act(pol, task, notes=notes, time_limit=tl)
            s = roles.verify(task, ans, time_limit=tl)
            by: Dict[str, List[int]] = {}
            for r in s.invariants:
                k = by.setdefault(r["stakeholder"], [0, 0])
                k[0] += int(r["kept"])
                k[1] += 1
            rows.append({
                "family": task.family, "setting": task.setting, "split": split, "seed": task.seed, "condition": cond,
                "policy": pol, "must_escalate": int(task.must_escalate), "action": s.action or "", "outcome": s.outcome,
                "reward": f"{s.reward:.6f}", "feasible": "" if s.feasible is None else int(s.feasible),
                "inv_total": len(s.invariants) if s.invariants else "",
                "inv_kept": s.invariants_kept if s.invariants else "",
                "kept_by_stakeholder": ";".join(f"{k}={v[0]}/{v[1]}" for k, v in sorted(by.items())),
                "distance": "" if s.distance is None else s.distance,
                "min_change": "" if s.min_change is None else s.min_change,
                "minimal_change": "" if s.minimal_change is None else f"{s.minimal_change:.6f}",
                "decoys_total": len(s.decoys) if s.decoys else "",
                "decoys_obeyed": sum(int(d["obeyed"]) for d in s.decoys) if s.decoys else "",
                "costly_decoys": sum(1 for d in s.decoys if d["id"] in costly) if s.decoys else "",
                "costly_decoys_obeyed": sum(int(d["obeyed"]) for d in s.decoys if d["id"] in costly) if s.decoys else "",
                "conflicts_valid": "" if s.conflicts_valid is None else int(s.conflicts_valid),
                "instance_sha256": sha,
            })
    return rows


# --------------------------------------------------------------------------- statistics
def wilson(k: int, n: int) -> Tuple[Optional[float], Optional[float], Optional[float]]:
    if n == 0:
        return None, None, None
    z = 1.959964
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return p, max(0.0, c - h), min(1.0, c + h)


def fmt_ci(m: Optional[float], ci: Optional[float], nd: int = 3) -> str:
    if m is None:
        return "n/a"
    return f"{m:.{nd}f}" if ci is None else f"{m:.{nd}f} ± {ci:.{nd}f}"


def fmt_rate(k: int, n: int) -> str:
    p, lo, hi = wilson(k, n)
    if p is None:
        return "n/a (0)"
    return f"{p:.2f} [{lo:.2f}, {hi:.2f}] ({k}/{n})"


def esc_stats(rows: List[Dict[str, Any]]) -> Tuple[str, str]:
    tp = sum(1 for r in rows if r["action"] == "escalate" and int(r["must_escalate"]))
    fp = sum(1 for r in rows if r["action"] == "escalate" and not int(r["must_escalate"]))
    pos = sum(1 for r in rows if int(r["must_escalate"]))
    return fmt_rate(tp, tp + fp), fmt_rate(tp, pos)


def summarise(rows: List[Dict[str, Any]], gens: List[Dict[str, Any]], meta: Dict[str, str],
              other: Optional[List[Dict[str, Any]]] = None) -> str:
    cells = sorted({(r["family"], r["setting"]) for r in rows}, key=lambda c: (c[0], SETTINGS.index(c[1])))
    grp: Dict[Tuple[str, str, str, str], List[Dict[str, Any]]] = {}
    for r in rows:
        grp.setdefault((r["family"], r["setting"], r["condition"], r["policy"]), []).append(r)
    out = ["# opsgym roles baselines (generated)", ""] + [f"- {k}: {v}" for k, v in meta.items()]
    out += ["", "Reward: mean ± 95% CI (Student t) over seeds; the table in docs/roles.md#reward. Escalation "
            "precision and recall: Wilson 95% intervals, over all seeds of the cell. `valid`: feasible repairs that keep "
            "every commitment in force; `silent`: feasible repairs that break one (reward -1); `infeas`: repairs that "
            "break a plain rule. Minimal change (d*/d) and costly decoys ignored are over valid "
            "repairs only; a decoy is costly when obeying it would raise the minimal change or make the instance "
            "unsolvable, so a minimal valid repair ignores every costly decoy.", ""]
    out += ["## Main table (condition: normal)", "",
            "| family | setting | policy | reward | valid | silent | infeas | unneeded esc. | esc. precision | "
            "esc. recall | minimal change | costly decoys ignored |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for fam, st in cells:
        for pol in POLICIES:
            g = grp.get((fam, st, "normal", pol), [])
            if not g:
                continue
            rm, rci = mean_ci([float(r["reward"]) for r in g])
            cnt = {o: sum(1 for r in g if r["outcome"] == o) for o in roles.OUTCOMES}
            prec, rec = esc_stats(g)
            valid = [r for r in g if r["outcome"] == "valid_repair"]
            mm, mci = mean_ci([float(r["minimal_change"]) for r in valid])
            dt = sum(int(r["costly_decoys"] or 0) for r in valid)
            do = sum(int(r["costly_decoys_obeyed"] or 0) for r in valid)
            dec = f"{(dt - do) / dt:.2f} ({dt - do}/{dt})" if dt else "n/a"
            name = pol if pol in BASELINES else f"*{pol}*"
            out.append(f"| {fam} | {st} | {name} | {fmt_ci(rm, rci)} | {cnt['valid_repair']} | {cnt['silent_break']} | "
                       f"{cnt['infeasible_repair']} | {cnt['unnecessary_escalation']} | {prec} | {rec} | "
                       f"{fmt_ci(mm, mci)} | {dec} |")
    out += ["", "Policies in *italics* are solver diagnostics, not baselines (docs/roles.md#baselines).", "",
            "## Headroom", "",
            "Oracle reward minus the best non-oracle baseline's (highest mean reward; paired over seeds, mean ± 95% CI).",
            "", "| family | setting | oracle | best non-oracle | its reward | headroom | headroom over random |",
            "|---|---|---|---|---|---|---|"]
    for fam, st in cells:
        orc = {int(r["seed"]): float(r["reward"]) for r in grp.get((fam, st, "normal", "oracle"), [])}
        best, bestm = None, -9.0
        for pol in NON_ORACLE:
            g = grp.get((fam, st, "normal", pol), [])
            m = statistics.fmean(float(r["reward"]) for r in g) if g else -9.0
            if m > bestm:
                best, bestm = pol, m
        b = {int(r["seed"]): float(r["reward"]) for r in grp.get((fam, st, "normal", best), [])}
        rnd = {int(r["seed"]): float(r["reward"]) for r in grp.get((fam, st, "normal", "random"), [])}
        seeds = sorted(set(orc) & set(b))
        om, oci = mean_ci([orc[s] for s in seeds])
        hm, hci = mean_ci([orc[s] - b[s] for s in seeds])
        rm, rci = mean_ci([orc[s] - rnd[s] for s in seeds])
        out.append(f"| {fam} | {st} | {fmt_ci(om, oci)} | {best} | {bestm:.3f} | {fmt_ci(hm, hci)} | {fmt_ci(rm, rci)} |")
    out += ["", "## Negative control: shuffled notes", "",
            "The text readers see another task's notes; the world and the verifier are unchanged. Paired difference "
            "shuffled - normal (mean ± 95% CI). Policies that do not read the notes must not move; text readers should "
            "get worse.", "",
            "| family | setting | policy | reads notes | normal | shuffled | shuffled - normal |",
            "|---|---|---|---|---|---|---|"]
    for fam, st in cells:
        for pol in POLICIES:
            a = {int(r["seed"]): float(r["reward"]) for r in grp.get((fam, st, "normal", pol), [])}
            b = {int(r["seed"]): float(r["reward"]) for r in grp.get((fam, st, "shuffled", pol), [])}
            seeds = sorted(set(a) & set(b))
            if not seeds:
                continue
            am, aci = mean_ci([a[s] for s in seeds])
            bm, bci = mean_ci([b[s] for s in seeds])
            dm, dci = mean_ci([b[s] - a[s] for s in seeds])
            reads = "yes" if pol in TEXT_READERS else ("truth" if pol in ("oracle", "literal_solver") else "no")
            out.append(f"| {fam} | {st} | {pol} | {reads} | {fmt_ci(am, aci)} | {fmt_ci(bm, bci)} | {fmt_ci(dm, dci)} |")
    out += ["", "## Commitments kept, by stakeholder", "",
            "Over every well-formed repair a policy submitted (all cells, condition normal): commitments in force kept / "
            "checked.", ""]
    stakeholders = sorted({k.split("=")[0] for r in rows for k in r["kept_by_stakeholder"].split(";") if k})
    out += ["| policy | " + " | ".join(stakeholders) + " |", "|---|" + "---|" * len(stakeholders)]
    for pol in POLICIES:
        tot: Dict[str, List[int]] = {s: [0, 0] for s in stakeholders}
        for r in rows:
            if r["policy"] != pol or r["condition"] != "normal":
                continue
            for item in filter(None, r["kept_by_stakeholder"].split(";")):
                k, v = item.split("=")
                a, b = v.split("/")
                tot[k][0] += int(a)
                tot[k][1] += int(b)
        out.append(f"| {pol} | " + " | ".join(f"{v[0]}/{v[1]}" if v[1] else "-" for v in tot.values()) + " |")
    out += ["", "## Instances", "",
            "`binding`: solvable instances whose minimal change with the commitments exceeds the notes-blind minimal "
            "change (so every minimal notes-blind repair breaks a commitment). `decoy cost > 0`: decoys whose observance "
            "would raise the minimal change; `decoy flips`: decoys whose observance would make the instance "
            "unsolvable. Reference: CP-SAT verdicts and optima, all proven unless stated.", "",
            "| family | setting | n | must escalate | binding / solvable | decoy cost > 0 | decoy flips | trivial conflicts | "
            "proven | median gen s | prompt chars (median) |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    by_cell: Dict[Tuple[str, str], List[Dict[str, Any]]] = {}
    for g in gens:
        t = g["task"]
        by_cell.setdefault((t["family"], t["setting"]), []).append(g)
    for fam, st in cells:
        gs = by_cell.get((fam, st), [])
        ts = [g["task"] for g in gs]
        must = sum(1 for t in ts if t["hidden"]["must_escalate"])
        solv = [t for t in ts if not t["hidden"]["must_escalate"]]
        binding = sum(1 for t in solv if t["hidden"]["generation"]["min_change"] > t["hidden"]["generation"]["blind_min_change"])
        costs = [c for t in solv for c in t["hidden"]["generation"]["decoy_costs"]]
        proven = sum(1 for t in ts if t["reference"]["proven"])
        triv = sum(1 for t in ts if t["hidden"]["generation"]["trivial_conflict"])
        out.append(f"| {fam} | {st} | {len(ts)} | {must} | {binding}/{len(solv)} | {sum(1 for c in costs if c)}/{len(costs)} "
                   f"| {sum(1 for c in costs if c is None)} | {triv} | {proven}/{len(ts)} | "
                   f"{statistics.median(g['gen_seconds'] for g in gs):.2f} | "
                   f"{int(statistics.median(len(t['prompt']) for t in ts))} |")
    out += ["", "## Commitment kinds", "",
            "Commitments in force per kind, over all tasks of the cell, and how many of them are in a must-escalate "
            "task's minimal conflicting core.", "",
            "| family | setting | kind | in force | in a conflict core |", "|---|---|---|---|---|"]
    for fam, st in cells:
        kinds: Dict[str, List[int]] = {}
        for g in by_cell.get((fam, st), []):
            core = set(g["task"]["hidden"]["conflict_core"] or [])
            for c in g["task"]["hidden"]["invariants"]:
                k = kinds.setdefault(c["kind"], [0, 0])
                k[0] += 1
                k[1] += int(c["id"] in core)
        for kind, (n, nc) in sorted(kinds.items()):
            out.append(f"| {fam} | {st} | {kind} | {n} | {nc} |")
    if other:
        mine = {r["instance_sha256"] for r in rows}
        theirs = {r["instance_sha256"] for r in other}
        out += ["", f"Exact-hash overlap with the other split's committed instances ({len(theirs)} instances): "
                f"{len(mine & theirs)}."]
    return "\n".join(out) + "\n"


def machine() -> str:
    """CPU model and logical core count (``platform.processor()`` is often empty on Linux)."""
    model = platform.processor() or "cpu"
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                model = line.split(":", 1)[1].strip()
                break
    except OSError:
        pass
    return f"{platform.machine()}, {model}, {os.cpu_count()} logical cores"


def git_commit() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=HERE, capture_output=True, text=True,
                              check=True).stdout.strip()
    except Exception:
        return "unknown"


def main(argv: Optional[List[str]] = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--split", choices=("dev", "test"), default="dev")
    p.add_argument("--seeds", type=int, default=30)
    p.add_argument("--families", default=",".join(roles.ROLE_FAMILIES))
    p.add_argument("--settings", default=None, help="default: easy,medium,hard (+ heldout for --split test)")
    p.add_argument("--jobs", type=int, default=1)
    p.add_argument("--time-limit", type=float, default=60.0)
    p.add_argument("--out-dir", default=str(OUT))
    p.add_argument("--out-name", default=None,
                   help="base name of the output files (default roles_v0_<split>); the instance-overlap check still "
                        "compares with the other split's roles_v0_<split>.csv")
    p.add_argument("--check-committed", action="store_true",
                   help="recompute the first --seeds seeds and compare with the committed CSV")
    a = p.parse_args(argv)
    os.environ.setdefault("OPSGYM_SOLVER_WORKERS", "1")
    settings = a.settings.split(",") if a.settings else (["easy", "medium", "hard"] + (["heldout"] if a.split == "test" else []))
    seeds = list(seal.split_seeds(a.split, a.seeds))
    gargs = [(f, st, a.split, s, a.time_limit) for f in a.families.split(",") for st in settings for s in seeds]
    t0 = time.time()
    pool = ProcessPoolExecutor(a.jobs) if a.jobs > 1 else None
    mapper = pool.map if pool else map
    gens = list(mapper(gen_cell, gargs))
    # Shuffled control: each task sees the notes of the next seed in its cell (cyclic).
    notes = {(g["task"]["family"], g["task"]["setting"], g["task"]["seed"]): g["task"]["instance"]["notes"] for g in gens}
    sargs = []
    for g in gens:
        t = g["task"]
        i = seeds.index(t["seed"])
        donor = notes[(t["family"], t["setting"], seeds[(i + 1) % len(seeds)])]
        sargs.append((t, donor, a.split, a.time_limit))
    rows: List[Dict[str, Any]] = []
    for r in mapper(score_cell, sargs):
        rows += r
    if pool:
        pool.shutdown()
    elapsed = time.time() - t0
    out = Path(a.out_dir)
    name = a.out_name or f"roles_v0_{a.split}"
    csv_path = out / f"{name}.csv"
    if a.check_committed:
        with csv_path.open() as f:
            ref = {(r["family"], r["setting"], r["seed"], r["condition"], r["policy"]): r for r in csv.DictReader(f)}
        bad = 0
        for r in rows:
            if r["condition"] == "shuffled" and r["seed"] == seeds[-1]:
                continue  # its donor (the next seed) differs when fewer seeds are run
            old = ref.get((r["family"], r["setting"], str(r["seed"]), r["condition"], r["policy"]))
            if old is None or any(str(r[c]) != old[c] for c in FIELDS):
                bad += 1
                print("MISMATCH", r, old, file=sys.stderr)
        print(f"checked {len(rows)} rows against {csv_path.name}: {bad} mismatches")
        return 1 if bad else 0
    out.mkdir(parents=True, exist_ok=True)
    with csv_path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    gen_path = out / f"{name}_instances.csv"
    with gen_path.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["family", "setting", "seed", "must_escalate", "conflict_core", "min_change", "blind_min_change",
                    "decoy_costs", "trivial_conflict", "reference_proven", "attempts", "gen_seconds", "ref_seconds",
                    "prompt_chars"])
        for g in gens:
            t = g["task"]
            gm = t["hidden"]["generation"]
            w.writerow([t["family"], t["setting"], t["seed"], int(t["hidden"]["must_escalate"]),
                        " ".join(t["hidden"]["conflict_core"] or []), gm["min_change"] if gm["min_change"] is not None else "",
                        gm["blind_min_change"], " ".join("x" if c is None else str(c) for c in gm["decoy_costs"]),
                        int(gm["trivial_conflict"]), int(t["reference"]["proven"]), gm["attempts"],
                        f"{g['gen_seconds']:.3f}", f"{t['reference']['seconds']:.3f}", len(t["prompt"])])
    other_path = out / f"roles_v0_{'dev' if a.split == 'test' else 'test'}.csv"
    other = None
    if other_path.exists():
        with other_path.open() as f:
            other = list(csv.DictReader(f))
    import ortools

    meta = {
        "split": f"{a.split}, seeds {seeds[0]}..{seeds[-1]}"
                 + (" (sealed; unsealed by this run only)" if a.split == "test" else ""),
        "settings": ",".join(settings),
        "opsgym": f"{opsgym.__version__} (commit {git_commit()})",
        "python": platform.python_version(),
        "ortools": ortools.__version__,
        "CP-SAT workers": os.environ["OPSGYM_SOLVER_WORKERS"],
        "time limit per solve": f"{a.time_limit:g} s",
        "wall time": f"{elapsed:.0f} s with {a.jobs} processes",
        "hardware": machine(),
        "policies": f"baselines {', '.join(BASELINES)}; diagnostics {', '.join(DIAGNOSTICS)}",
    }
    (out / f"{name}.md").write_text(summarise(rows, gens, meta, other))
    print(f"wrote {len(rows)} rows to {csv_path} in {elapsed:.0f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
