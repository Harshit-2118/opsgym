"""The reasoning-gym-compatible dataset, with and without the real library."""

import json

import pytest

from opsgym.integrations.reasoning_gym import OpsGymConfig, OpsGymDataset


def test_protocol_without_registry():
    ds = OpsGymDataset(OpsGymConfig(family="order_batching", difficulty="easy", seed=0, size=3))
    assert len(ds) == 3
    items = list(ds)
    assert [e["metadata"]["source_index"] for e in items] == [0, 1, 2]
    for e in items:
        assert set(e) >= {"question", "answer", "metadata"}
        assert ds.score_answer(e["answer"], e) == 1.0
        assert ds.score_answer(None, e) == 0.0
        assert ds.score_answer("I give up", e) == 0.0
    # Items are deterministic (no wall-clock fields).
    assert ds[1] == OpsGymDataset(OpsGymConfig(family="order_batching", difficulty="easy", seed=0, size=3))[1]
    assert "seconds" not in ds[1]["metadata"]["task"]["reference"]


def test_real_reasoning_gym_registry():
    rg = pytest.importorskip("reasoning_gym")
    from opsgym.integrations.reasoning_gym import HAVE_REASONING_GYM, register

    assert HAVE_REASONING_GYM
    names = register()
    assert register() == names  # idempotent
    assert "opsgym_jobshop" in names
    ds = rg.create_dataset("opsgym_jobshop", difficulty="easy", seed=0, size=4)
    assert isinstance(ds, rg.dataset.ProceduralDataset)
    entry = ds[2]
    assert entry["metadata"]["task_id"] == "opsgym/jobshop-v0/easy/2"
    assert ds.score_answer(entry["answer"], entry) == 1.0
    worse = json.loads(entry["answer"])
    worse["start_times"] = [[s + 100 for s in row] for row in worse["start_times"]]
    r = ds.score_answer(json.dumps(worse), entry)
    assert 0.0 <= r < 1.0
    score_fn = rg.get_score_answer_fn("opsgym_cvrp")
    e = rg.create_dataset("opsgym_cvrp", seed=5, size=1)[0]
    assert score_fn(e["answer"], e) == 1.0
