"""Trainer-agnostic task samplers over domains, and a phase-aware stream feed.

A **domain** is any source of task specs, for example one component of one
stream phase. A sampler picks a domain, takes that domain's next task spec, and
learns from the rewards the trainer reports back:

    feed = StreamFeed(get_stream("ScaleDrift"), stream_seed=0, sampler="curriculum")
    for phase in range(feed.stream.n_phases):
        feed.set_phase(phase)
        for _ in range(steps):
            spec = next(feed)              # a TaskSpec (train split only)
            reward = my_trainer_step(spec.task())
            feed.update(spec, reward)

:class:`PrioritizedSampler` is the reference curriculum. For each domain ``d`` it
keeps an exponential moving average ``p_d`` of the pass indicator
(``reward >= pass_threshold``), and samples domains with probability

    P(d) = (1 - floor) * w_d / sum_e w_e + floor / K
    w_d  = band_weight[band(p_d)] * (1 + staleness_boost * s_d) * (1 + uncertainty_boost * u_d)

where ``band(p)`` is ``low`` if ``p < low_cut``, ``high`` if ``p > high_cut`` and
``mid`` otherwise (a domain with no observations is ``mid``); ``s_d`` is the
staleness ``min(1, steps since d was last sampled / staleness_horizon)``;
``u_d = 1 / sqrt(1 + n_d)`` with ``n_d`` the observations of ``d``; and ``K`` is
the number of active domains. The ``floor`` term guarantees every active domain a
probability of at least ``floor / K`` (anti-starvation).

This follows the structure of prioritised level replay (Jiang, Grefenstette and
Rocktaschel, 2021): a score-based distribution mixed with a staleness term so that
estimates of rarely seen levels are refreshed. The score here is a band of the
pass-rate estimate, as in teacher-student and learning-progress curricula
(Graves et al., 2017; Matiisen et al., 2019; Portelas et al., 2020), rather than
PLR's value-loss score, so that it needs nothing from the learner but rewards.

:class:`UniformSampler` (uniform over active domains) is the control.
"""

from __future__ import annotations

import math
import random
from dataclasses import asdict, dataclass, field
from typing import Callable, Dict, Iterator, List, Optional, Union

from ..core import derive_seed
from .spec import Stream, TaskSpec

#: A domain source: called with the domain's draw counter, returns a task spec.
Source = Callable[[int], TaskSpec]


@dataclass
class PrioritizedConfig:
    pass_threshold: float = 0.95
    ema: float = 0.1
    low_cut: float = 1 / 3
    high_cut: float = 2 / 3
    band_weights: Dict[str, float] = field(default_factory=lambda: {"low": 3.0, "mid": 2.0, "high": 1.0})
    staleness_boost: float = 1.0
    staleness_horizon: int = 50
    uncertainty_boost: float = 1.0
    floor: float = 0.1

    def __post_init__(self) -> None:
        if not 0 < self.ema <= 1:
            raise ValueError("ema must be in (0, 1]")
        if not 0 <= self.low_cut <= self.high_cut <= 1:
            raise ValueError("need 0 <= low_cut <= high_cut <= 1")
        if not 0 <= self.floor <= 1:
            raise ValueError("floor must be in [0, 1]")
        if self.staleness_horizon < 1:
            raise ValueError("staleness_horizon must be >= 1")
        if set(self.band_weights) != {"low", "mid", "high"} or min(self.band_weights.values()) <= 0:
            raise ValueError("band_weights needs positive low, mid and high weights")


@dataclass
class DomainStats:
    n: int = 0
    pass_ema: Optional[float] = None
    reward_ema: Optional[float] = None
    last_sampled: int = -1
    sampled: int = 0
    draws: int = 0


class _Base:
    """Common bookkeeping: active domains, their sources and their statistics."""

    def __init__(self, seed: int = 0) -> None:
        self._rng = random.Random(derive_seed("opsgym-streams-sampler", type(self).__name__, seed))
        self.sources: Dict[str, Source] = {}
        self.stats: Dict[str, DomainStats] = {}
        self.active: List[str] = []
        self.t = 0

    def add_domain(self, name: str, source: Source) -> None:
        if name not in self.sources:
            self.sources[name] = source
            self.stats[name] = DomainStats()
        if name not in self.active:
            self.active.append(name)

    def set_active(self, names: List[str]) -> None:
        for n in names:
            if n not in self.sources:
                raise KeyError(f"unknown domain {n!r}")
        self.active = list(names)

    def probabilities(self) -> Dict[str, float]:
        raise NotImplementedError

    def sample_domain(self) -> str:
        if not self.active:
            raise RuntimeError("no active domains")
        probs = self.probabilities()
        u = self._rng.random()
        acc = 0.0
        for name in self.active:
            acc += probs[name]
            if u < acc:
                return name
        return self.active[-1]

    def __iter__(self) -> Iterator[TaskSpec]:
        return self

    def __next__(self) -> TaskSpec:
        name = self.sample_domain()
        st = self.stats[name]
        spec = self.sources[name](st.draws)
        st.draws += 1
        st.sampled += 1
        st.last_sampled = self.t
        self.t += 1
        return spec

    def update(self, domain: Union[str, TaskSpec], reward: float) -> None:
        """Report the reward a trainer obtained on a task from ``domain``."""
        name = domain.domain if isinstance(domain, TaskSpec) else domain
        st = self.stats[name]
        st.n += 1
        self._update(st, float(reward))

    def _update(self, st: DomainStats, reward: float) -> None:
        pass

    def state(self) -> Dict[str, dict]:
        return {k: asdict(v) for k, v in self.stats.items()}


class UniformSampler(_Base):
    """The control: every active domain with equal probability."""

    def probabilities(self) -> Dict[str, float]:
        k = len(self.active)
        return {n: 1.0 / k for n in self.active}


class PrioritizedSampler(_Base):
    """Pass-rate-banded prioritised sampling with staleness and uncertainty boosts
    and an anti-starvation floor (formulas in the module docstring)."""

    def __init__(self, seed: int = 0, config: Optional[PrioritizedConfig] = None) -> None:
        super().__init__(seed)
        self.config = config or PrioritizedConfig()

    def _update(self, st: DomainStats, reward: float) -> None:
        c = self.config
        passed = 1.0 if reward >= c.pass_threshold else 0.0
        st.pass_ema = passed if st.pass_ema is None else (1 - c.ema) * st.pass_ema + c.ema * passed
        st.reward_ema = reward if st.reward_ema is None else (1 - c.ema) * st.reward_ema + c.ema * reward

    def band(self, name: str) -> str:
        p = self.stats[name].pass_ema
        if p is None:
            return "mid"
        if p < self.config.low_cut:
            return "low"
        if p > self.config.high_cut:
            return "high"
        return "mid"

    def weight(self, name: str) -> float:
        c, st = self.config, self.stats[name]
        since = self.t - st.last_sampled if st.last_sampled >= 0 else c.staleness_horizon
        stale = min(1.0, since / c.staleness_horizon)
        unc = 1.0 / math.sqrt(1 + st.n)
        return c.band_weights[self.band(name)] * (1 + c.staleness_boost * stale) * (1 + c.uncertainty_boost * unc)

    def probabilities(self) -> Dict[str, float]:
        k = len(self.active)
        w = {n: self.weight(n) for n in self.active}
        total = sum(w.values())
        f = self.config.floor
        return {n: (1 - f) * w[n] / total + f / k for n in self.active}


class SequentialSampler(UniformSampler):
    """Naive sequential training: only the current phase's domains are active.
    (``StreamFeed`` handles the activation; sampling within the phase is uniform.)"""


SAMPLERS = {"uniform": UniformSampler, "curriculum": PrioritizedSampler, "sequential": SequentialSampler}


class StreamFeed:
    """A phase-aware iterator of training task specs for one stream and stream seed.

    ``sampler`` is ``"sequential"`` (current phase only), ``"uniform"`` (uniform
    over every domain seen so far: replay) or ``"curriculum"`` (prioritised over
    every domain seen so far), or a sampler instance. Only training generators are
    used. ``pool`` limits each (phase, component) to a finite set of training
    seeds (see ``Stream.train_spec``).
    """

    def __init__(
        self,
        stream: Stream,
        stream_seed: int = 0,
        sampler: Union[str, _Base] = "curriculum",
        pool: Optional[int] = None,
        config: Optional[PrioritizedConfig] = None,
    ) -> None:
        self.stream = stream
        self.stream_seed = stream_seed
        self.pool = pool
        if isinstance(sampler, str):
            if sampler not in SAMPLERS:
                raise ValueError(f"sampler must be one of {sorted(SAMPLERS)}")
            self.kind = sampler
            cls = SAMPLERS[sampler]
            seed = derive_seed(stream.name, stream_seed) % 2**31
            self.sampler = cls(seed, config) if cls is PrioritizedSampler else cls(seed)
        else:
            self.kind = type(sampler).__name__
            self.sampler = sampler
        self.phase = -1
        self.set_phase(0)

    def _source(self, phase: int, comp_key: str) -> Source:
        stream, seed, pool = self.stream, self.stream_seed, self.pool
        return lambda n: stream.train_spec(phase, seed, n, component=comp_key, pool=pool)

    def set_phase(self, phase: int) -> None:
        """Advance to ``phase``: its domains become active (replay samplers keep
        earlier domains active too). A domain draws from the training generator
        of the latest phase (up to ``phase``) that contains it, so a returning
        phase gets fresh training seeds."""
        ph = self.stream.phases[phase]
        latest: Dict[str, tuple] = {}
        for i in range(phase + 1):
            p = self.stream.phases[i]
            for c in p.components:
                latest[f"{p.distribution}:{c.key}"] = (i, c.key)
        for name, (i, key) in latest.items():
            self.sampler.add_domain(name, self._source(i, key))
            self.sampler.sources[name] = self._source(i, key)
        if self.kind == "sequential":
            self.sampler.set_active([f"{ph.distribution}:{c.key}" for c in ph.components])
        self.phase = phase

    def __iter__(self) -> Iterator[TaskSpec]:
        return self

    def __next__(self) -> TaskSpec:
        return next(self.sampler)

    def update(self, spec: TaskSpec, reward: float) -> None:
        self.sampler.update(spec, reward)

    def probabilities(self) -> Dict[str, float]:
        return self.sampler.probabilities()
