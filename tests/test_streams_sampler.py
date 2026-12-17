"""The curriculum sampler, the uniform control and the phase-aware stream feed."""

import math

import pytest

from opsgym.streams import (
    PrioritizedConfig,
    PrioritizedSampler,
    StreamFeed,
    TaskSpec,
    UniformSampler,
    get_stream,
)


def fake_source(name):
    def src(n):
        return TaskSpec(stream="t", stream_version=0, phase=0, phase_name="p", distribution="d", component=name,
                        family="knapsack", difficulty="easy", seed=20_000 + n, index=n)
    return src


def make(cls, names, **kw):
    s = cls(seed=0, **kw)
    for n in names:
        s.add_domain(f"d:{n}", fake_source(n))
    return s


def test_uniform_is_uniform():
    s = make(UniformSampler, ["a", "b", "c", "e"])
    assert s.probabilities() == {f"d:{n}": 0.25 for n in "abce"}


def test_probabilities_sum_to_one_and_respect_floor():
    cfg = PrioritizedConfig(floor=0.2)
    s = make(PrioritizedSampler, ["a", "b", "c"], config=cfg)
    for i in range(200):
        spec = next(s)
        s.update(spec.domain, 1.0 if spec.component == "a" else 0.0)
        p = s.probabilities()
        assert math.isclose(sum(p.values()), 1.0)
        assert min(p.values()) >= cfg.floor / 3 - 1e-12


def test_low_band_gets_more_samples_than_high_band():
    s = make(PrioritizedSampler, ["easy", "hard"])
    for _ in range(30):
        s.update("d:easy", 1.0)  # always passes: high band
        s.update("d:hard", 0.0)  # never passes: low band
    assert s.band("d:easy") == "high" and s.band("d:hard") == "low"
    # Equalise staleness so that only the band and the counts differ.
    s.stats["d:easy"].last_sampled = s.stats["d:hard"].last_sampled = s.t
    p = s.probabilities()
    assert p["d:hard"] > p["d:easy"]
    c = s.config
    w_hard = c.band_weights["low"] * (1 + c.uncertainty_boost / math.sqrt(31))
    w_easy = c.band_weights["high"] * (1 + c.uncertainty_boost / math.sqrt(31))
    assert p["d:hard"] == pytest.approx((1 - c.floor) * w_hard / (w_hard + w_easy) + c.floor / 2)


def test_unobserved_domain_is_mid_band():
    s = make(PrioritizedSampler, ["a"])
    assert s.band("d:a") == "mid"


def test_staleness_boost():
    s = make(PrioritizedSampler, ["a", "b"])
    for _ in range(5):
        s.update("d:a", 0.5)
        s.update("d:b", 0.5)
    s.t = 100
    s.stats["d:a"].last_sampled = 99  # sampled just now
    s.stats["d:b"].last_sampled = 0   # stale
    assert s.weight("d:b") > s.weight("d:a")


def test_uncertainty_boost():
    s = make(PrioritizedSampler, ["a", "b"])
    for _ in range(50):
        s.update("d:a", 0.5)
    s.update("d:b", 0.5)
    s.stats["d:a"].last_sampled = s.stats["d:b"].last_sampled = s.t
    assert s.band("d:a") == s.band("d:b") == "low"  # both never pass at threshold 0.95
    assert s.weight("d:b") > s.weight("d:a")


def test_anti_starvation():
    """A domain that always passes is still sampled at the floor rate."""
    s = make(PrioritizedSampler, ["a", "b", "c", "e"], config=PrioritizedConfig(floor=0.2))
    counts = {}
    for _ in range(4000):
        spec = next(s)
        counts[spec.component] = counts.get(spec.component, 0) + 1
        s.update(spec, 1.0 if spec.component == "a" else 0.0)
    assert counts["a"] >= 0.2 / 4 * 4000 * 0.8


def test_sampler_is_deterministic():
    def run():
        s = make(PrioritizedSampler, ["a", "b", "c"])
        out = []
        for i in range(100):
            spec = next(s)
            s.update(spec, (i % 7) / 7)
            out.append((spec.component, spec.seed))
        return out
    assert run() == run()


def test_feed_sequential_vs_replay_domains():
    st = get_stream("ScaleDrift")
    seq = StreamFeed(st, 0, sampler="sequential")
    rep = StreamFeed(st, 0, sampler="uniform")
    for f in (seq, rep):
        f.set_phase(2)
    assert set(seq.probabilities()) == {"hard:jobshop/hard", "hard:cvrp/hard", "hard:rostering/hard"}
    assert len(rep.probabilities()) == 9
    assert {next(seq).phase for _ in range(30)} == {2}
    assert {next(rep).phase for _ in range(200)} == {0, 1, 2}


def test_feed_returning_phase_uses_current_phase_generator():
    st = get_stream("Recurring")
    f = StreamFeed(st, 0, sampler="uniform")
    f.set_phase(2)  # A returns
    assert set(f.probabilities()) == {"A:jobshop/easy", "A:rostering/easy", "B:jobshop/hard", "B:rostering/hard"}
    phases = {s.phase for s in (next(f) for _ in range(100)) if s.distribution == "A"}
    assert phases == {2}


def test_config_validation():
    with pytest.raises(ValueError):
        PrioritizedConfig(ema=0)
    with pytest.raises(ValueError):
        PrioritizedConfig(low_cut=0.8, high_cut=0.2)
    with pytest.raises(ValueError):
        PrioritizedConfig(band_weights={"low": 1.0, "mid": 1.0})
    with pytest.raises(ValueError):
        StreamFeed(get_stream("Recurring"), 0, sampler="nope")
