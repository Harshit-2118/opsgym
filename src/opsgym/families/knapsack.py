"""0/1 knapsack, with one or two capacity dimensions (maximise value).

Instance: ``n_items`` items with integer ``values`` and ``weights[d][i]`` for each
capacity dimension ``d`` (one dimension: weight; two: weight and volume), and one
integer capacity per dimension.
"""

from __future__ import annotations

import random
import time
from typing import Any, Dict, List, Tuple

from ..core import Check, Family, Reference, register_family
from ._util import ANSWER_FOOTER, Violations, fmt_table, int_list

Instance = Dict[str, Any]
DIM_NAMES = ("weight", "volume")


def check_items(inst: Instance, answer: Any) -> Check:
    v = Violations()
    if not isinstance(answer, dict) or "items" not in answer:
        return Check(['answer must be a JSON object with key "items"'], None)
    items = answer["items"]
    n = inst["n_items"]
    if not int_list(items):
        return Check(['"items" must be a list of item indices'], None)
    for i in items:
        if i < 0 or i >= n:
            v.add(f"{i} is not an item index (items are 0..{n - 1})")
    if len(set(items)) != len(items):
        v.add("an item is listed more than once")
    if v.total:
        return Check(v.finish(), None)
    for d, (w, cap) in enumerate(zip(inst["weights"], inst["capacities"])):
        used = sum(w[i] for i in items)
        if used > cap:
            v.add(f"total {DIM_NAMES[d]} {used} exceeds capacity {cap}")
    return Check(v.finish(), sum(inst["values"][i] for i in items), {"n_selected": len(items)})


def solve_knapsack(inst: Instance) -> Reference:
    """Exact dynamic programming over (remaining) capacities. Pure Python."""
    t0 = time.perf_counter()
    n, vals, ws, caps = inst["n_items"], inst["values"], inst["weights"], inst["capacities"]
    if len(caps) == 1:
        c0 = caps[0]
        best = [0] * (c0 + 1)
        take = [[False] * (c0 + 1) for _ in range(n)]
        for i in range(n):
            w, val = ws[0][i], vals[i]
            for c in range(c0, w - 1, -1):
                if best[c - w] + val > best[c]:
                    best[c] = best[c - w] + val
                    take[i][c] = True
        items, c = [], c0
        for i in range(n - 1, -1, -1):
            if take[i][c]:
                items.append(i)
                c -= ws[0][i]
        obj = best[c0]
    else:
        c0, c1 = caps[0], caps[1]
        width = c1 + 1
        best = [0] * ((c0 + 1) * width)
        take2: List[bytearray] = []
        for i in range(n):
            w0, w1, val = ws[0][i], ws[1][i], vals[i]
            tk = bytearray((c0 + 1) * width)
            for a in range(c0, w0 - 1, -1):
                row, prev = a * width, (a - w0) * width
                for b in range(c1, w1 - 1, -1):
                    cand = best[prev + b - w1] + val
                    if cand > best[row + b]:
                        best[row + b] = cand
                        tk[row + b] = 1
            take2.append(tk)
        items, a, b = [], c0, c1
        for i in range(n - 1, -1, -1):
            if take2[i][a * width + b]:
                items.append(i)
                a -= ws[0][i]
                b -= ws[1][i]
        obj = best[c0 * width + c1]
    items.sort()
    return Reference(
        objective=obj,
        solution={"items": items},
        proven_optimal=True,
        solver="dp",
        bound=obj,
        seconds=round(time.perf_counter() - t0, 4),
    )


def _fits(inst: Instance, used: List[int], i: int) -> bool:
    return all(u + w[i] <= cap for u, w, cap in zip(used, inst["weights"], inst["capacities"]))


def _pack(inst: Instance, order: List[int]) -> Dict[str, Any]:
    used = [0] * len(inst["capacities"])
    items = []
    for i in order:
        if _fits(inst, used, i):
            items.append(i)
            used = [u + w[i] for u, w in zip(used, inst["weights"])]
    return {"items": sorted(items)}


def greedy_ratio(inst: Instance) -> Dict[str, Any]:
    """Items by decreasing value / (sum over dimensions of weight / capacity), added
    whenever they fit; ties by index."""
    caps = inst["capacities"]

    def density(i: int) -> float:
        load = sum(w[i] / cap for w, cap in zip(inst["weights"], caps))
        return inst["values"][i] / load

    order = sorted(range(inst["n_items"]), key=lambda i: (-density(i), i))
    return _pack(inst, order)


def random_pack(inst: Instance, rng: random.Random) -> Dict[str, Any]:
    """Items in random order, added whenever they fit. Always feasible."""
    order = list(range(inst["n_items"]))
    rng.shuffle(order)
    return _pack(inst, order)


class Knapsack(Family):
    name = "knapsack"
    title = "0/1 knapsack"
    sense = "max"
    objective_name = "total value"
    presets = {
        "easy": {"n_items": 8, "dims": 1, "max_weight": 20, "correlated": False, "capacity_ratio": 0.4},
        "medium": {"n_items": 15, "dims": 1, "max_weight": 30, "correlated": True, "capacity_ratio": 0.4},
        "hard": {"n_items": 25, "dims": 2, "max_weight": 30, "correlated": True, "capacity_ratio": 0.35},
    }

    def generate_instance(self, rng: random.Random, p: Dict[str, Any]) -> Instance:
        n, dims, wmax = p["n_items"], p["dims"], p["max_weight"]
        if n < 1 or dims not in (1, 2) or wmax < 1:
            raise ValueError("need n_items >= 1, dims in {1, 2}, max_weight >= 1")
        weights = [[rng.randint(1, wmax) for _ in range(n)] for _ in range(dims)]
        if p["correlated"]:
            # Value close to the item's (mean) size: the classic hard "weakly correlated" family.
            values = [max(1, sum(w[i] for w in weights) // dims + rng.randint(-3, 8)) for i in range(n)]
        else:
            values = [rng.randint(1, 3 * wmax // 2) for _ in range(n)]
        caps = [max(max(w), int(p["capacity_ratio"] * sum(w))) for w in weights]
        return {"n_items": n, "values": values, "weights": weights, "capacities": caps}

    def render_prompt(self, inst: Instance) -> str:
        dims = len(inst["capacities"])
        header = ["item", "value"] + list(DIM_NAMES[:dims])
        rows = [[i, inst["values"][i]] + [w[i] for w in inst["weights"]] for i in range(inst["n_items"])]
        caps = " and ".join(f"{DIM_NAMES[d]} capacity {c}" for d, c in enumerate(inst["capacities"]))
        limit = (
            "the total weight of the chosen items must not exceed the capacity"
            if dims == 1
            else "the total weight and the total volume of the chosen items must each stay within their capacity"
        )
        return "\n\n".join(
            [
                f"0/1 knapsack. Choose a subset of {inst['n_items']} items (numbered from 0) for a knapsack "
                f"with {caps}.",
                fmt_table(header, rows),
                f"Rules: each item is taken at most once; {limit}.",
                "Objective: maximise the total value of the chosen items.",
                'Answer format: {"items": [...]}, the indices of the chosen items, e.g. {"items": [0, 3, 4]}.',
                ANSWER_FOOTER,
            ]
        )

    def answer_keys(self) -> Tuple[str, ...]:
        return ("items",)

    def check(self, inst: Instance, answer: Any) -> Check:
        return check_items(inst, answer)

    def solve(self, inst: Instance, time_limit: float) -> Reference:
        return solve_knapsack(inst)

    def heuristic(self, inst: Instance) -> Dict[str, Any]:
        return greedy_ratio(inst)

    def random_solution(self, inst: Instance, rng: random.Random) -> Dict[str, Any]:
        return random_pack(inst, rng)


register_family(Knapsack())
