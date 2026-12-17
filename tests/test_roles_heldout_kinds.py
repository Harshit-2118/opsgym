"""The held-out generator variant of the roles line (quality bar Q5).

``heldout_kinds`` draws commitment kinds that no public setting draws (roster:
``apart``, ``min_days``; jobshop: ``order``, ``release``). It must be usable only as
a sealed evaluation set:

* every seed of the setting is sealed, and so is any task whose parameters can draw
  a held-out kind (custom ``params`` included);
* public settings never draw a held-out kind, and the rule-based reader (selection
  code tuned on dev seeds) does not know them;
* no tracked Python file outside the generator, the seal and the final benchmark
  refers to the variant, so no selection or tuning code can select on it.

The kinds' semantics (statement, check, solver) are tested here on public dev
instances with hand-written commitments; no sealed task is generated.
"""

import ast
import subprocess
from pathlib import Path

import pytest

from opsgym import roles
from opsgym.roles import seal
from opsgym.roles.core import FEASIBLE, INFEASIBLE

ROOT = Path(__file__).resolve().parents[1]
#: Files that may name the variant: the generator, the seal and the final benchmark.
ALLOWED = {"src/opsgym/roles/core.py", "src/opsgym/roles/seal.py", "src/opsgym/roles/jobshop.py",
           "src/opsgym/roles/roster.py", "benchmarks/roles_benchmark.py"}
NAMES = ("heldout_kinds", "HELDOUT_KINDS", "HELDOUT_KIND_WEIGHTS", "require_kinds", "kind_weights")


def test_variant_is_sealed_for_every_seed(monkeypatch):
    monkeypatch.delenv(seal.UNSEAL_ENV, raising=False)
    assert "heldout_kinds" in seal.SEALED_SETTINGS and "heldout_kinds" not in roles.PUBLIC_SETTINGS
    for fam in roles.ROLE_FAMILIES:
        f = roles.get_role_family(fam)
        assert f.heldout_kinds and f.uses_heldout_kinds(f.presets["heldout_kinds"])
        for seed in (0, 10_000, 20_000, 2**31 - 1):
            with pytest.raises(seal.SealedSeedError):
                roles.generate(fam, seed, "heldout_kinds")
        # Public settings cannot be given the variant's knobs, and custom parameters on
        # the variant itself stay sealed.
        kw = [[k, 1] for k in f.heldout_kinds]
        with pytest.raises(ValueError, match="unknown parameter"):
            roles.generate(fam, 10_000, "medium", params={"kind_weights": kw})
        with pytest.raises(ValueError, match="unknown parameter"):
            roles.generate(fam, 10_000, "easy", params={"require_kinds": list(f.heldout_kinds)})
        with pytest.raises(seal.SealedSeedError):
            roles.generate(fam, 10_000, "heldout_kinds", params={"n_info": 0, "kind_weights": kw})


@pytest.mark.parametrize("family", roles.ROLE_FAMILIES)
def test_public_settings_never_draw_heldout_kinds(family):
    f = roles.get_role_family(family)
    for st in roles.PUBLIC_SETTINGS + ("heldout",):
        assert not f.uses_heldout_kinds(f.presets[st])
    for st in roles.PUBLIC_SETTINGS:
        for seed in (10_000, 10_001):
            t = roles.generate(family, seed, st)
            kinds = {c["kind"] for c in t.hidden["invariants"] + t.hidden["decoys"]}
            assert not kinds & set(f.heldout_kinds)


def _dev(family):
    return roles.generate(family, 10_000, "medium")


def _heldout_commitments(family, pub):
    plan = pub["current_plan"]
    if family == "roster":
        ne, nd = pub["n_employees"], pub["n_days"]
        a, b = next((a, b) for a in range(ne) for b in range(a + 1, ne)
                    if not any(plan[a][d] != "-" and plan[a][d] == plan[b][d] for d in range(nd)))
        e = max(range(ne), key=lambda e: sum(ch != "-" for ch in plan[e]))
        return [{"id": "N90", "kind": "apart", "args": {"employees": [a, b]}},
                {"id": "N91", "kind": "min_days", "args": {"employee": e, "min": sum(ch != "-" for ch in plan[e])}}]
    jobs, m = pub["jobs"], 0
    on = sorted((plan[j][k], j) for j in range(pub["n_jobs"]) for k, (mm, _) in enumerate(jobs[j]) if mm == m)
    return [{"id": "N90", "kind": "order", "args": {"machine": m, "first": on[0][1], "then": on[1][1]}},
            {"id": "N91", "kind": "release", "args": {"job": 0, "operation": 1, "time": plan[0][1]}}]


@pytest.mark.parametrize("family", roles.ROLE_FAMILIES)
def test_heldout_kinds_semantics_and_reader_ignorance(family):
    f = roles.get_role_family(family)
    t = _dev(family)
    pub = t.instance
    cons = _heldout_commitments(family, pub)
    res = f.solve(pub, cons, 30.0, optimize=True)
    assert res.status == FEASIBLE and res.proven
    assert all(f.holds(pub, c, res.solution) for c in cons)
    blind = f.solve(pub, [], 30.0, optimize=True)
    assert res.objective >= blind.objective
    # Statements render in both banks, and the rule-based reader knows none of them.
    for c in cons:
        for bank in ("A", "B"):
            assert f.statement(pub, c, bank)
        note = f"N1 [2024-01-02] HR: {f.statement(pub, c, 'A')} Why: test."
        assert f.read_notes(pub, [note]) == []
    # Contradictory held-out commitments are proven infeasible.
    if family == "roster":
        e = cons[1]["args"]["employee"]
        bad = [{"kind": "min_days", "args": {"employee": e, "min": pub["n_days"] + 1}}]
    else:
        bad = [{"kind": "order", "args": {**cons[0]["args"]}},
               {"kind": "order", "args": {"machine": 0, "first": cons[0]["args"]["then"], "then": cons[0]["args"]["first"]}}]
    assert f.solve(pub, bad, 30.0, optimize=False).status == INFEASIBLE


def _tracked_python_files():
    out = subprocess.run(["git", "ls-files", "*.py"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    return [p for p in out.split() if (ROOT / p).exists()]


def test_no_selection_code_refers_to_the_variant():
    offenders = []
    for rel in _tracked_python_files():
        if rel in ALLOWED or rel.startswith("tests/"):
            continue
        for node in ast.walk(ast.parse((ROOT / rel).read_text())):
            # Identifiers and string constants in code (prose in docstrings is fine).
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value in NAMES:
                offenders.append(f"{rel}:{node.lineno}: {node.value!r}")
            name = getattr(node, "attr", None) or getattr(node, "id", None)
            if isinstance(node, (ast.Attribute, ast.Name)) and name in NAMES:
                offenders.append(f"{rel}:{node.lineno}: {name}")
    assert offenders == [], offenders
