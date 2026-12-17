"""Trainer interfaces: rows, the TRL-style reward function, the TRL environment_factory
contract (checked directly; TRL itself is not installed in CI) and the phase dataset."""

import inspect
import json

import pytest

from opsgym.streams import SealedSeedError, sealed
from opsgym.streams.llm import PhaseDataset, environment_factory, reward_func, stream_rows


def test_rows_and_reward_func():
    rows = list(stream_rows("Recurring", stream_seed=0, episodes_per_phase=2))
    assert len(rows) == 8 and rows[0]["prompt"][0]["role"] == "user"
    from opsgym.streams import TaskSpec

    good = []
    for r in rows[:3]:
        ref = TaskSpec.from_dict(json.loads(r["task_spec"])).task().solve()
        good.append([{"role": "assistant", "content": "```json\n" + json.dumps(ref.solution) + "\n```"}])
    specs = [r["task_spec"] for r in rows[:3]]
    assert reward_func(good, specs) == [1.0, 1.0, 1.0]
    assert reward_func(["no answer", "{}", ""], specs) == [0.0, 0.0, 0.0]
    plain = list(stream_rows("Recurring", episodes_per_phase=1, conversational=False))
    assert isinstance(plain[0]["prompt"], str)


def test_environment_factory_contract():
    factory = environment_factory("ScaleDrift", stream_seed=0, sampler="curriculum", episodes_per_phase=2)
    env = factory()
    # TRL: a callable reset, and every other public function is a tool with type hints and an Args docstring.
    tools = [n for n, _ in inspect.getmembers(type(env), predicate=inspect.isfunction)
             if n not in ("reset", "get_reward") and not n.startswith("_")]
    assert sorted(tools) == ["check", "submit"]
    for name in tools:
        fn = getattr(type(env), name)
        sig = inspect.signature(fn)
        assert sig.parameters["answer"].annotation in (str, "str") and sig.return_annotation in (str, "str")
        assert "Args:" in fn.__doc__ and "answer:" in fn.__doc__ and "Returns:" in fn.__doc__
    prompt = env.reset(prompt=[{"role": "user", "content": ""}])
    assert isinstance(prompt, str) and "check tool" in prompt and env.phase == 0
    assert env.get_reward() == 0.0
    task = env._task
    ref = task.solve()
    fb = env.check(json.dumps(ref.solution))
    assert "Feasible: yes" in fb and "Reference" not in fb
    fb = env.submit(json.dumps(ref.solution))
    assert "Reward: 1.000000" in fb and env.get_reward() == 1.0
    assert env.submit("{}") == "No open task."


def test_environment_factory_advances_phases_and_feeds_sampler():
    factory = environment_factory("Recurring", stream_seed=3, sampler="curriculum", episodes_per_phase=2)
    envs = [factory() for _ in range(3)]
    phases = []
    for k in range(8):
        e = envs[k % 3]
        e.reset()
        phases.append(e.phase)
        e.submit("{}")
    assert phases == [0, 0, 1, 1, 2, 2, 3, 3]
    assert all(e.task_spec.phase <= e.phase for e in envs)  # replay draws from phases seen so far
    stats = factory.shared.feed.sampler.stats
    assert sum(s.n for s in stats.values()) == 8


def test_environment_reset_with_task_spec_row():
    rows = list(stream_rows("FamilyShift", episodes_per_phase=1))
    env = environment_factory("FamilyShift")()
    prompt = env.reset(**rows[2])
    assert rows[2]["prompt"][0]["content"] in prompt and env.phase == 2


def test_phase_dataset():
    ds = PhaseDataset("ConstraintDrift", phase=2, split="train", size=3)
    entry = ds[1]
    assert len(ds) == 3 and ds.score_answer(entry["answer"], entry) == 1.0
    assert ds.score_answer(None, entry) == 0.0
    ev = PhaseDataset("ConstraintDrift", phase=2, split="eval")
    assert len(ev) == 90 and ev.spec(0).split == "eval"
    with sealed(), pytest.raises(SealedSeedError):
        PhaseDataset("ConstraintDrift", phase=2, split="eval")
