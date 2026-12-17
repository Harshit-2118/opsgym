"""Sealed evaluation: training and selection code never reads evaluation seeds.

These tests fail if a training generator, a sampler, the stream environment or
the toy learner's training loop touches an evaluation set, and if training and
evaluation instances overlap (by seed range or by exact instance hash).
"""

import ast
import hashlib
import inspect
import json
import textwrap
from pathlib import Path

import gymnasium as gym
import pytest

import opsgym
import opsgym.streams.spec as spec_mod
from opsgym.streams import STREAMS, SealedSeedError, StreamFeed, eval_reads, get_stream, sealed
from opsgym.streams import baselines, sampler
from opsgym.streams.baselines import EvalTable, run_learner
from opsgym.streams.env import stream_env_id

PKG = Path(opsgym.__file__).resolve().parent / "streams"


def eval_seed_set(stream, size=30):
    return {(s.family, s.seed) for j in range(stream.n_phases) for s in stream.eval_specs(j, size)}


@pytest.mark.parametrize("name", list(STREAMS))
def test_seed_ranges_are_disjoint(name):
    st = get_stream(name)
    for j in range(st.n_phases):
        ev = st.eval_specs(j)
        assert all(0 <= s.seed < 10_000 and s.split == "eval" for s in ev)
        for comp in st.phases[j].components:
            seeds = [s.seed for s in ev if s.component == comp.key]
            assert len(seeds) == len(set(seeds)) == 30
        for n in range(200):
            tr = st.train_spec(j, stream_seed=3, n=n)
            assert 20_000 <= tr.seed < 2**31 and tr.split == "train"


def test_eval_sets_are_fixed_and_shared_by_returning_phases():
    st = get_stream("Recurring")
    a1, a2, b1 = st.eval_specs(0), st.eval_specs(2), st.eval_specs(1)
    assert [s.seed for s in a1] == [s.seed for s in a2]
    assert {(s.component, s.seed) for s in a1}.isdisjoint({(s.component, s.seed) for s in b1})
    assert [s.seed for s in st.eval_specs(0)] == [s.seed for s in a1]  # stable across calls
    # Returning phases get fresh training seeds.
    assert {st.train_spec(0, 0, n).seed for n in range(50)}.isdisjoint({st.train_spec(2, 0, n).seed for n in range(50)})


@pytest.mark.parametrize("name", list(STREAMS))
def test_no_exact_instance_overlap(name):
    """Contamination check: no training instance equals an evaluation instance."""
    st = get_stream(name)

    def h(task):
        return hashlib.sha256(json.dumps(task.instance, sort_keys=True).encode()).hexdigest()

    ev = {h(s.task()) for j in range(st.n_phases) for s in st.eval_specs(j, 10)}
    tr = {h(st.train_spec(j, seed, n).task()) for j in range(st.n_phases) for seed in (0, 1) for n in range(15)}
    assert ev.isdisjoint(tr)


def test_sealed_blocks_eval_reads():
    st = get_stream("ScaleDrift")
    ev = st.eval_specs(0, 2)
    with sealed():
        with pytest.raises(SealedSeedError):
            st.eval_specs(0)
        with pytest.raises(SealedSeedError):
            ev[0].task()
        st.train_spec(0, 0, 0).task()  # training tasks are fine
    ev[0].task()  # outside the seal, evaluation is allowed


def test_a_leaky_training_loop_is_caught():
    """The guard is what makes the sealing tests meaningful: a loop that peeks fails."""
    st = get_stream("FamilyShift")

    def leaky_train_step():
        return st.eval_specs(0)[0].task()

    with sealed(), pytest.raises(SealedSeedError):
        leaky_train_step()


@pytest.mark.parametrize("kind", ["sequential", "uniform", "curriculum"])
def test_samplers_only_yield_training_specs(kind):
    st = get_stream("Recurring")
    before = eval_reads()
    with sealed():
        feed = StreamFeed(st, stream_seed=1, sampler=kind)
        for p in range(st.n_phases):
            feed.set_phase(p)
            for _ in range(40):
                spec = next(feed)
                assert spec.split == "train" and 20_000 <= spec.seed
                feed.update(spec, 0.5)
    assert eval_reads() == before


def test_learner_training_reads_no_eval_seeds(monkeypatch):
    """Run the toy learner end to end with every task generation recorded."""
    st = get_stream("ConstraintDrift")
    specs = {j: st.eval_specs(j, 2) for j in range(st.n_phases)}
    table = EvalTable(specs, {j: [{a: 0.5 for a in baselines.ARMS} for _ in specs[j]] for j in specs})
    sealed_seeds = eval_seed_set(st)
    generated = []
    real_generate = spec_mod.generate

    def recording_generate(family, seed, difficulty, params=None):
        generated.append((family, seed))
        return real_generate(family, seed, difficulty, params=params)

    monkeypatch.setattr(spec_mod, "generate", recording_generate)
    before = eval_reads()
    for kind in ("sequential", "uniform", "curriculum"):
        R, b, _ = run_learner(st, 0, table, sampler=kind, steps_per_phase=6, pool=4)
        assert len(R) == st.n_phases
    assert eval_reads() == before
    assert generated and all(20_000 <= s for _, s in generated)
    assert not (set(generated) & sealed_seeds)


@pytest.mark.parametrize("name", list(STREAMS))
def test_stream_env_only_plays_training_tasks(name):
    env = gym.make(stream_env_id(name), episodes_per_phase=3)
    before = eval_reads()
    with sealed():
        _, info = env.reset(seed=0)
        seeds = [info["task_seed"]]
        for _ in range(14):
            _, info = env.reset()
            seeds.append(info["task_seed"])
    assert eval_reads() == before and min(seeds) >= 20_000


def _names_in(source: str):
    tree = ast.parse(source)
    return {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)} | {
        n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}


def test_training_and_selection_code_does_not_reference_eval_generators():
    """Static check: the sampler module and the learner's training loop never name
    the evaluation generator or the evaluation seed range."""
    forbidden = {"eval_specs", "EVAL_RANGE", "_eval_seeds", "PhaseDataset"}
    assert not (_names_in((PKG / "sampler.py").read_text()) & forbidden)
    loop = inspect.getsource(run_learner)
    assert not (_names_in(textwrap.dedent(loop.split("b = evaluate()")[1])) & forbidden)
    assert not (_names_in(inspect.getsource(sampler.StreamFeed)) & forbidden)
