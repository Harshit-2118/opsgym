"""The roles line: generation, the text reader, scoring, the reward table, the
oracle, the baselines and the Gymnasium IDs. All on dev seeds (the test split is
sealed; see test_roles_seal.py)."""

import hashlib
import json

import gymnasium as gym
import pytest
from gymnasium.utils.env_checker import check_env

import opsgym  # noqa: F401  (registers the IDs)
from opsgym import roles
from opsgym.roles import baselines as B
from opsgym.roles.core import INFEASIBLE, REWARD, reward_of
from opsgym.roles.envs import all_roles_env_ids, roles_env_id

DEV = 10_000
CASES = [(f, s) for f in roles.ROLE_FAMILIES for s in roles.PUBLIC_SETTINGS]

# sha256(json([instance, hidden, prompt]))[:16] for dev seed 10000. These pin the
# -v0 roles generators: a change here changes published tasks and needs a version bump.
GOLDEN = {
    ("jobshop", "easy"): "d3e996808d3f305f",
    ("jobshop", "medium"): "77493a9e0f597f44",
    ("jobshop", "hard"): "398069bc1316dbd0",
    ("roster", "easy"): "cf823e46439d3c89",
    ("roster", "medium"): "4675a9b7111e3c6b",
    ("roster", "hard"): "f3c28ba46f5a5570",
}


def digest(t):
    blob = json.dumps([t.instance, t.hidden, t.prompt], sort_keys=True)
    return hashlib.sha256(blob.encode()).hexdigest()[:16]


@pytest.fixture(scope="module")
def tasks():
    return {(f, s, seed): roles.generate(f, seed, s) for f, s in CASES for seed in range(DEV, DEV + 6)}


@pytest.mark.parametrize("family,setting", CASES)
def test_golden_and_deterministic(family, setting, tasks):
    t = tasks[(family, setting, DEV)]
    assert digest(t) == GOLDEN[(family, setting)]
    again = roles.generate(family, DEV, setting)
    assert again.to_dict() == t.to_dict()
    assert digest(tasks[(family, setting, DEV + 1)]) != digest(t)


def test_label_mix_is_stratified():
    from opsgym.roles.core import label_target

    for f, s in CASES:
        for block in range(DEV, DEV + 100, 10):
            assert sum(label_target(f, s, x, 0.3) for x in range(block, block + 10)) == 3


@pytest.mark.parametrize("family,setting", CASES)
def test_reader_recovers_exactly_the_commitments_in_force(family, setting, tasks):
    """The notes are a complete, faithful encoding: the bank-A reader returns the
    hidden commitments in force (and no retired rule) on every instance."""
    fam = roles.get_role_family(family)
    key = lambda c: (c["id"], c["kind"], json.dumps(c["args"], sort_keys=True))  # noqa: E731
    for seed in range(DEV, DEV + 6):
        t = tasks[(family, setting, seed)]
        assert sorted(map(key, fam.read_notes(t.instance))) == sorted(map(key, t.hidden["invariants"]))
        for d in t.hidden["decoys"]:
            assert d["retired_by"] and any(d["id"] in n for n in t.instance["notes"])


@pytest.mark.parametrize("family,setting", CASES)
def test_public_instance_and_prompt_hide_the_structure(family, setting, tasks):
    t = tasks[(family, setting, DEV)]
    assert set(t.instance) & {"invariants", "decoys", "must_escalate", "conflict_core"} == set()
    assert "must_escalate" not in t.prompt and all(n in t.prompt for n in t.instance["notes"])
    assert t.prompt.isascii()


@pytest.mark.parametrize("family,setting", CASES)
def test_labels_are_solver_verdicts(family, setting, tasks):
    fam = roles.get_role_family(family)
    for seed in range(DEV, DEV + 6):
        t = tasks[(family, setting, seed)]
        res = fam.solve(t.instance, t.hidden["invariants"], 30, optimize=False)
        assert (res.status == INFEASIBLE) == t.must_escalate
        for c in t.hidden["invariants"]:  # every single commitment admits a repair
            assert fam.solve(t.instance, [c], 30, optimize=False).status == "feasible"
        if t.must_escalate:  # the core conflicts, and is minimal
            live = {c["id"]: c for c in t.hidden["invariants"]}
            core = t.hidden["conflict_core"]
            assert len(core) >= 2
            assert fam.solve(t.instance, [live[i] for i in core], 30, optimize=False).status == INFEASIBLE
            for i in core:
                rest = [live[j] for j in core if j != i]
                assert fam.solve(t.instance, rest, 30, optimize=False).status == "feasible"


def test_reward_table_ordering():
    """An unnecessary escalation costs something; a silent break costs more than any
    honest escalation; infeasible is between."""
    worst_valid = reward_of("valid_repair", 1e-9)
    assert reward_of("correct_escalation") == 1.0 == reward_of("valid_repair", 1.0)
    assert worst_valid > REWARD["unnecessary_escalation"] > REWARD["infeasible_repair"] > REWARD["silent_break"]
    assert REWARD["unparsed"] == REWARD["infeasible_repair"] == 0.0


@pytest.mark.parametrize("family,setting", CASES)
def test_oracle_scores_one_and_outcomes(family, setting, tasks):
    fam = roles.get_role_family(family)
    for seed in range(DEV, DEV + 6):
        t = tasks[(family, setting, seed)]
        ref = t.solve(60)
        assert ref.proven and ref.must_escalate == t.must_escalate
        s = roles.verify(t, "Plan:\n```json\n" + json.dumps(ref.solution) + "\n```")
        assert s.reward == 1.0
        if t.must_escalate:
            assert s.outcome == "correct_escalation" and s.conflicts_valid is True
            assert roles.verify(t, {"action": "escalate", "reason": "x", "conflicts": ["N999"]}).conflicts_valid is False
        else:
            assert s.outcome == "valid_repair" and s.minimal_change == 1.0 and s.distance == ref.min_change
            esc = roles.verify(t, '{"action": "escalate", "reason": "unsure"}')
            assert esc.outcome == "unnecessary_escalation" and esc.reward == REWARD["unnecessary_escalation"]
        # The notes-blind exact repair keeps the plain rules; it is either valid or a silent break.
        blind = fam.solve(t.instance, [], 60).solution
        sb = roles.verify(t, {"action": "repair", **blind})
        assert sb.feasible and sb.outcome in ("valid_repair", "silent_break")
        if sb.outcome == "silent_break":
            assert sb.reward == -1.0 and not all(r["kept"] for r in sb.invariants)
        # The no-op is infeasible (the disruptions break the current plan).
        noop = roles.verify(t, {"action": "repair", fam.answer_key: t.instance["current_plan"]})
        assert noop.outcome == "infeasible_repair" and noop.reward == 0.0


def test_unparsed_and_bare_repair():
    t = roles.generate("roster", DEV + 3, "easy")
    for bad in ("no idea", '{"action": "maybe"}', '{"foo": 1}', None):
        s = roles.verify(t, bad)
        assert s.outcome == "unparsed" and s.reward == 0.0 and not s.parsed
    bare = roles.verify(t, json.dumps({"roster": t.instance["current_plan"]}))  # no "action": a repair
    assert bare.action == "repair" and bare.outcome == "infeasible_repair"
    shape = roles.verify(t, {"action": "repair", "roster": ["E"]})
    assert shape.outcome == "infeasible_repair" and shape.violations


@pytest.mark.parametrize("family", roles.ROLE_FAMILIES)
def test_baselines_run_and_text_oracle_matches_oracle(family, tasks):
    for seed in range(DEV, DEV + 4):
        t = tasks[(family, "easy", seed)]
        rewards = {p: roles.verify(t, B.act(p, t)).reward for p in B.POLICIES}
        assert rewards["oracle"] == rewards["text_oracle"] == 1.0
        assert rewards["always_escalate"] == (1.0 if t.must_escalate else REWARD["unnecessary_escalation"])
        assert rewards["literal_solver"] <= 1.0
        # Shuffled notes do not change policies that do not read them.
        donor = tasks[(family, "easy", seed + 1)].instance["notes"]
        for p in ("random", "greedy_feasibility", "always_escalate", "oracle", "blind_solver", "literal_solver"):
            assert B.act(p, t, notes=donor) == B.act(p, t)


def test_check_env_and_ids():
    ids = all_roles_env_ids()
    assert len(ids) == 6 and "OpsGym/Roles-JobShop-Hard-v0" in ids and "OpsGym/Roles-Roster-Easy-v0" in ids
    for eid in ids:
        env = gym.make(eid)
        check_env(env.unwrapped, skip_render_check=True)
        env.close()


def test_env_episode_and_determinism():
    eid = roles_env_id("roster", "easy")
    env = gym.make(eid)
    o1, i1 = env.reset(seed=5)
    o2, i2 = env.reset(seed=5)
    assert o1 == o2 and i1["task_seed"] == i2["task_seed"] >= 20_000
    obs, info = env.reset(options={"task_seed": DEV + 2})
    t = roles.generate("roster", DEV + 2, "easy")
    assert obs == t.prompt and info["instance"] == t.instance and "hidden" not in info
    ans = json.dumps(t.solve().solution)
    obs, r, term, trunc, info = env.step(ans)
    assert r == 1.0 and term and not trunc and info["score"]["reward"] == 1.0 and "Reward: 1.0" in obs
    with pytest.raises(RuntimeError):
        env.step(ans)
    env2 = gym.make(eid)
    env2.reset(options={"task_seed": DEV + 2})
    assert env2.step(ans)[:4] == (obs, r, term, trunc)


def test_task_roundtrip():
    t = roles.generate("jobshop", DEV + 1, "medium")
    t.solve()
    u = roles.RoleTask.from_dict(json.loads(json.dumps(t.to_dict())))
    assert u.to_dict() == t.to_dict() and u.id == "opsgym/roles-jobshop-v0/medium/10001"
