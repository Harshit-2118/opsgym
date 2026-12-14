"""Warehouse order batching with S-shape picker routing (minimise travel).

Instance: a single-block warehouse with ``n_aisles`` parallel aisles of length
``aisle_length`` spaced ``aisle_spacing`` apart, the depot at the front of aisle
0, ``n_orders`` orders whose lines are pick locations ``[aisle, depth]`` with
``1 <= depth < aisle_length``, and a picker capacity in order lines. Orders are
grouped into batches; each batch is picked in one tour whose length is given by
the S-shape routing formula (``tour_length``), so travel is exact and closed-form.
"""

from __future__ import annotations

import random
import time
from typing import Any, Dict, List, Sequence, Tuple

from ..core import Check, Family, Reference, register_family
from ._util import ANSWER_FOOTER, Violations, int_list

Instance = Dict[str, Any]


def tour_length(inst: Instance, orders: Sequence[int]) -> int:
    """S-shape tour length for picking ``orders`` together.

    Let A be the aisles containing at least one pick, k = |A| and r = max(A).
    Horizontal travel is 2 * aisle_spacing * r. If k is even, every aisle in A is
    traversed end to end: vertical travel is k * aisle_length. If k is odd, the
    last aisle (r) is entered from the front and left the same way: vertical travel
    is (k - 1) * aisle_length + 2 * (deepest pick in aisle r).
    """
    deepest: Dict[int, int] = {}
    for o in orders:
        for a, y in inst["orders"][o]:
            if y > deepest.get(a, 0):
                deepest[a] = y
    if not deepest:
        return 0
    k = len(deepest)
    r = max(deepest)
    horizontal = 2 * inst["aisle_spacing"] * r
    if k % 2 == 0:
        vertical = k * inst["aisle_length"]
    else:
        vertical = (k - 1) * inst["aisle_length"] + 2 * deepest[r]
    return horizontal + vertical


def lines(inst: Instance, orders: Sequence[int]) -> int:
    return sum(len(inst["orders"][o]) for o in orders)


def check_batches(inst: Instance, answer: Any) -> Check:
    v = Violations()
    if not isinstance(answer, dict) or "batches" not in answer:
        return Check(['answer must be a JSON object with key "batches"'], None)
    batches = answer["batches"]
    n = inst["n_orders"]
    if not isinstance(batches, list) or not all(int_list(b) for b in batches):
        return Check(['"batches" must be a list of lists of order numbers'], None)
    seen: Dict[int, int] = {}
    for i, b in enumerate(batches):
        for o in b:
            if o < 0 or o >= n:
                v.add(f"batch {i}: {o} is not an order (orders are 0..{n - 1})")
            else:
                seen[o] = seen.get(o, 0) + 1
    for o in range(n):
        if seen.get(o, 0) == 0:
            v.add(f"order {o} is not in any batch")
        elif seen[o] > 1:
            v.add(f"order {o} appears in {seen[o]} batches")
    if v.total:
        return Check(v.finish(), None)
    for i, b in enumerate(batches):
        ln = lines(inst, b)
        if ln > inst["capacity"]:
            v.add(f"batch {i}: {ln} lines exceed the picker capacity {inst['capacity']}")
    total = sum(tour_length(inst, b) for b in batches)
    return Check(v.finish(), total, {"batches": sum(1 for b in batches if b)})


def solve_batching(inst: Instance) -> Reference:
    """Exact set-partition DP over all capacity-feasible subsets of orders."""
    t0 = time.perf_counter()
    n, cap = inst["n_orders"], inst["capacity"]
    full = (1 << n) - 1
    INF = float("inf")
    cost = [INF] * (full + 1)
    for mask in range(1, full + 1):
        members = [o for o in range(n) if mask >> o & 1]
        if lines(inst, members) <= cap:
            cost[mask] = tour_length(inst, members)
    f = [INF] * (full + 1)
    choice = [0] * (full + 1)
    f[0] = 0
    for mask in range(1, full + 1):
        low = mask & -mask
        best, arg = INF, 0
        sub = mask
        while sub:
            if sub & low:
                c = cost[sub]
                if c < INF:
                    t = c + f[mask ^ sub]
                    if t < best:
                        best, arg = t, sub
            sub = (sub - 1) & mask
        f[mask], choice[mask] = best, arg
    batches = []
    mask = full
    while mask:
        sub = choice[mask]
        batches.append([o for o in range(n) if sub >> o & 1])
        mask ^= sub
    batches.sort()
    obj = int(f[full])
    return Reference(
        objective=obj,
        solution={"batches": batches},
        proven_optimal=True,
        solver="dp (set partition)",
        bound=obj,
        seconds=round(time.perf_counter() - t0, 4),
    )


def seed_batching(inst: Instance) -> Dict[str, Any]:
    """Seed algorithm: open a batch with the unassigned order reaching the farthest
    aisle (ties: more lines, then lower number), then repeatedly add the fitting
    order with the smallest increase in tour length (ties: lower number)."""
    n, cap = inst["n_orders"], inst["capacity"]
    left = set(range(n))
    batches = []
    far = {o: max(a for a, _ in inst["orders"][o]) for o in range(n)}
    while left:
        seed = min(left, key=lambda o: (-far[o], -len(inst["orders"][o]), o))
        batch = [seed]
        left.discard(seed)
        while True:
            used = lines(inst, batch)
            base = tour_length(inst, batch)
            fits = [o for o in left if used + len(inst["orders"][o]) <= cap]
            if not fits:
                break
            o = min(fits, key=lambda o: (tour_length(inst, batch + [o]) - base, o))
            batch.append(o)
            left.discard(o)
        batches.append(sorted(batch))
    return {"batches": batches}


def random_batching(inst: Instance, rng: random.Random) -> Dict[str, Any]:
    """Orders in random order, closing the current batch when the next order does
    not fit. Always feasible."""
    order = list(range(inst["n_orders"]))
    rng.shuffle(order)
    batches: List[List[int]] = [[]]
    used = 0
    for o in order:
        ln = len(inst["orders"][o])
        if used + ln > inst["capacity"]:
            batches.append([])
            used = 0
        batches[-1].append(o)
        used += ln
    return {"batches": batches}


class OrderBatching(Family):
    name = "order_batching"
    title = "Warehouse order batching"
    sense = "min"
    objective_name = "total travel distance"
    presets = {
        "easy": {"n_orders": 6, "n_aisles": 4, "aisle_length": 10, "aisle_spacing": 3, "max_lines": 3, "capacity": 6},
        "medium": {"n_orders": 9, "n_aisles": 6, "aisle_length": 10, "aisle_spacing": 3, "max_lines": 3, "capacity": 8},
        "hard": {"n_orders": 12, "n_aisles": 8, "aisle_length": 12, "aisle_spacing": 3, "max_lines": 4, "capacity": 10},
    }

    def generate_instance(self, rng: random.Random, p: Dict[str, Any]) -> Instance:
        n, na, L = p["n_orders"], p["n_aisles"], p["aisle_length"]
        if not 1 <= n <= 16 or na < 1 or L < 2 or p["max_lines"] > p["capacity"]:
            raise ValueError("need 1 <= n_orders <= 16, n_aisles >= 1, aisle_length >= 2, max_lines <= capacity")
        orders = []
        for _ in range(n):
            k = rng.randint(1, p["max_lines"])
            orders.append([[rng.randrange(na), rng.randint(1, L - 1)] for _ in range(k)])
        return {
            "n_orders": n,
            "n_aisles": na,
            "aisle_length": L,
            "aisle_spacing": p["aisle_spacing"],
            "capacity": p["capacity"],
            "orders": orders,
        }

    def render_prompt(self, inst: Instance) -> str:
        olines = "\n".join(
            f"Order {o}: " + ", ".join(f"(aisle {a}, depth {y})" for a, y in locs)
            for o, locs in enumerate(inst["orders"])
        )
        L, W = inst["aisle_length"], inst["aisle_spacing"]
        return "\n\n".join(
            [
                f"Warehouse order batching. A picker collects {inst['n_orders']} orders (numbered from 0) in a "
                f"warehouse with {inst['n_aisles']} parallel aisles (numbered 0..{inst['n_aisles'] - 1} from the "
                f"depot side). Aisles are {L} long and {W} apart; a cross-aisle runs along the front and the back. "
                f"The depot is at the front of aisle 0. Each order line is a pick at (aisle, depth), depth measured "
                f"from the front. The picker can carry at most {inst['capacity']} order lines per tour.",
                olines,
                "Rules: every order is in exactly one batch and is never split; a batch has at most "
                f"{inst['capacity']} order lines in total; each batch is picked in one tour from and back to the depot.",
                "Tour length (S-shape routing): let A be the set of aisles holding picks of the batch, k = |A| and "
                f"r = the highest aisle number in A. The tour length is 2 * {W} * r plus, if k is even, k * {L}; "
                f"if k is odd, (k - 1) * {L} + 2 * (deepest pick depth in aisle r).",
                "Objective: minimise the total tour length over all batches.",
                'Answer format: {"batches": [[...], ...]}, one list of order numbers per batch, e.g. '
                '{"batches": [[0, 3], [1, 2, 4]]}.',
                ANSWER_FOOTER,
            ]
        )

    def answer_keys(self) -> Tuple[str, ...]:
        return ("batches",)

    def check(self, inst: Instance, answer: Any) -> Check:
        return check_batches(inst, answer)

    def solve(self, inst: Instance, time_limit: float) -> Reference:
        return solve_batching(inst)

    def heuristic(self, inst: Instance) -> Dict[str, Any]:
        return seed_batching(inst)

    def random_solution(self, inst: Instance, rng: random.Random) -> Dict[str, Any]:
        return random_batching(inst, rng)


register_family(OrderBatching())
