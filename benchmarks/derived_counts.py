"""Recompute the derived counts quoted in README.md and docs/ from committed files.

Some numbers in the docs are counts over committed results rather than columns of
them: patterns in the language-model replies, the no-op repair check, prompt
lengths. This script recomputes each from the committed CSV and JSONL files (and
from the deterministic generators), so that CLAIMS.md can point at a command.
No model, solver or network is used.

    python benchmarks/derived_counts.py          # prints JSON
"""

from __future__ import annotations

import csv
import json
import statistics
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict

import opsgym
from opsgym.parsing import extract_answer

RESULTS = Path(__file__).resolve().parent / "results"
LLM_CSV = RESULTS / "llm" / "qwen2.5-1.5b-instruct-q4_k_m.csv"
LLM_JSONL = RESULTS / "llm" / "qwen2.5-1.5b-instruct-q4_k_m.jsonl"


def baseline_counts() -> Dict[str, Any]:
    rows = list(csv.DictReader((RESULTS / "baselines_v0.csv").open()))
    noop = [r for r in rows if r["policy"] == "noop"]
    return {"noop_repair_instances": len(noop), "noop_feasible": sum(int(r["feasible"]) for r in noop)}


def llm_counts() -> Dict[str, Any]:
    rows = list(csv.DictReader(LLM_CSV.open()))
    replies = [json.loads(line) for line in LLM_JSONL.open()]
    c: Counter = Counter()
    for rec in replies:
        fam = rec["family"]
        obj, _ = extract_answer(rec["reply"], opsgym.get_family(fam).answer_keys())
        task = opsgym.generate(fam, rec["seed"], rec["difficulty"])
        if fam == "knapsack":
            c["knapsack_all_8_items"] += obj.get("items") == list(range(8))
        elif fam == "jobshop":
            first = obj["start_times"][0]
            c["jobshop_job0_all_zero"] += first == [0] * len(first)
        elif fam == "jobshop_repair":
            c["jobshop_repair_resubmits_current_plan"] += obj.get("start_times") == task.instance["current_plan"]
        elif fam == "order_batching":
            c["order_batching_one_batch"] += len(obj["batches"]) == 1
        elif fam in ("rostering", "roster_repair"):
            roster, n = obj.get("roster"), len(task.instance["costs"])
            if isinstance(roster, str):
                c["roster_single_string"] += 1
            elif isinstance(roster, list) and len(roster) == n + 1:
                c["roster_one_row_too_many"] += 1
            else:
                c["roster_other_shape"] += 1
    first = Counter()
    for r in rows:
        v = r["first_violation"]
        if r["family"] == "cvrp":
            first["cvrp_depot_listed"] += "0 is not a customer" in v
            first["cvrp_overloaded"] += "exceeds capacity" in v
        if r["family"] == "order_batching":
            first["order_batching_over_capacity"] += "exceed the picker capacity" in v
        if r["family"] == "knapsack":
            first["knapsack_over_weight_capacity"] += v.startswith("total weight") and "exceeds capacity" in v
    knapsack_replies = Counter(rec["reply"] for rec in replies if rec["family"] == "knapsack")
    first["knapsack_most_common_identical_reply"] = knapsack_replies.most_common(1)[0][1]
    feasible = [r for r in rows if r["feasible"] == "1"]
    return {
        "tasks": len(rows),
        "feasible": len(feasible),
        "feasible_gaps_pct": sorted(round(100 * float(r["gap"]), 1) for r in feasible),
        "bad_format": sum(r["outcome"] == "bad_format" for r in rows),
        "truncated": sum(int(r["truncated"]) for r in rows),
        "request_seconds_total": round(sum(float(r["seconds"]) for r in rows)),
        "median_prompt_tokens_per_request_second": round(
            statistics.median(int(r["prompt_tokens"]) / float(r["seconds"]) for r in rows), 1),
        **dict(sorted(c.items())),
        **dict(sorted(first.items())),
    }


def prompt_lengths() -> Dict[str, Any]:
    lens = [len(opsgym.generate(f, s, d).prompt)
            for f in opsgym.FAMILIES for d in opsgym.DIFFICULTIES for s in range(20)]
    ratios = []
    for f in opsgym.FAMILIES:
        easy = statistics.median(len(opsgym.generate(f, s, "easy").prompt) for s in range(30))
        hard = statistics.median(len(opsgym.generate(f, s, "hard").prompt) for s in range(30))
        ratios.append(hard / easy)
    return {"prompt_chars_min": min(lens), "prompt_chars_max": max(lens),
            "hard_over_easy_median_chars_min": round(min(ratios), 2),
            "hard_over_easy_median_chars_max": round(max(ratios), 2)}


def all_counts() -> Dict[str, Any]:
    return {"baselines_v0": baseline_counts(), "llm_direct_v0": llm_counts(), "prompts": prompt_lengths()}


if __name__ == "__main__":
    json.dump(all_counts(), sys.stdout, indent=2)
    print()
