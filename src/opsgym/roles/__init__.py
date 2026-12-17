"""The roles line: repair with stakes (docs/roles.md).

A roles task is a perturb-and-repair task whose instance also carries a history
of notes: commitments to stakeholders (protected invariants, each with who asked,
why and when), retired rules (decoys) and noise. The agent reads the notes,
then either submits a repair or escalates with a reason. Escalation is correct
exactly when CP-SAT proves that no repair satisfies the rules and every
commitment in force.

    >>> from opsgym import roles
    >>> task = roles.generate("roster", seed=10_000, setting="easy")   # dev seeds: 10_000..19_999
    >>> score = roles.verify(task, '{"action": "escalate", "reason": "conflict"}')

Importing registers the Gymnasium IDs ``OpsGym/Roles-<Family>-<Difficulty>-v0``.
"""

from . import jobshop, roster  # noqa: F401  (registers the families)
from .core import (OUTCOMES, PUBLIC_SETTINGS, REWARD, SETTINGS, RoleReference, RoleScore, RoleTask, generate,
                   get_role_family, instance_sha256, reward_of, verify)
from .seal import SealedSeedError, split_of, split_seeds

ROLE_FAMILIES = ("jobshop", "roster")

try:
    from . import envs as _envs  # noqa: F401  (registers the Gymnasium IDs)
except ImportError:  # pragma: no cover
    pass

__all__ = ["OUTCOMES", "PUBLIC_SETTINGS", "REWARD", "ROLE_FAMILIES", "SETTINGS", "RoleReference", "RoleScore",
           "RoleTask", "SealedSeedError", "generate", "get_role_family", "instance_sha256", "reward_of", "split_of", "split_seeds",
           "verify"]
