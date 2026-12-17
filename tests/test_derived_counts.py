"""The derived counts quoted in docs/baselines.md and docs/environment.md match the
committed files (CLAIMS.md points at benchmarks/derived_counts.py for them)."""

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _counts():
    spec = importlib.util.spec_from_file_location("derived_counts", ROOT / "benchmarks" / "derived_counts.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.all_counts()


def test_documented_counts():
    c = _counts()
    # docs/baselines.md: "The no-op repair is infeasible on all 180 repair instances."
    assert c["baselines_v0"] == {"noop_repair_instances": 180, "noop_feasible": 0}
    llm = c["llm_direct_v0"]
    # docs/baselines.md, language-model baselines.
    assert (llm["tasks"], llm["feasible"], llm["bad_format"], llm["truncated"]) == (210, 2, 60, 0)
    assert llm["feasible_gaps_pct"] == [9.4, 38.6]
    assert (llm["roster_single_string"], llm["roster_one_row_too_many"], llm["roster_other_shape"]) == (43, 16, 1)
    assert llm["knapsack_most_common_identical_reply"] == 28 and llm["knapsack_over_weight_capacity"] == 30
    assert llm["order_batching_one_batch"] == 26 and llm["order_batching_over_capacity"] == 28
    assert llm["jobshop_job0_all_zero"] == 30
    assert (llm["cvrp_depot_listed"], llm["cvrp_overloaded"]) == (19, 11)
    assert llm["jobshop_repair_resubmits_current_plan"] == 29
    assert round(llm["request_seconds_total"] / 3600, 1) == 2.0  # "The 210 easy tasks took 2.0 hours."
    p = c["prompts"]
    # docs/environment.md: "Prompts are 700 to 2,600 characters"; docs/baselines.md: hard is 1.3-1.9 times easy.
    assert 700 <= p["prompt_chars_min"] and p["prompt_chars_max"] <= 2_650
    assert round(p["hard_over_easy_median_chars_min"], 1) == 1.3 and round(p["hard_over_easy_median_chars_max"], 1) == 1.9
