"""opsgym: procedural operations tasks with exact, solver-checked verifiers.

    >>> import opsgym
    >>> task = opsgym.generate("jobshop", seed=0, difficulty="easy")
    >>> score = opsgym.verify(task, '{"start_times": [[0, 9, 18], [0, 9, 18], [0, 9, 18]]}')

Importing the package also registers the Gymnasium environments ``OpsGym/*-v0``
(including the continual-learning streams ``OpsGym/Stream-<Name>-v0`` and the roles
line ``OpsGym/Roles-*-v0``: ``opsgym.roles``, docs/roles.md).
"""

from .api import REWARD_MODES, gap_of, generate, reward_of, verify
from .core import DIFFICULTIES, Check, Family, Reference, Score, Task, get_family, list_families
from .families import FAMILIES
from .parsing import extract_answer
from .splits import SPLITS, split_of, split_seeds

__version__ = "0.2.0"

__all__ = [
    "DIFFICULTIES",
    "FAMILIES",
    "REWARD_MODES",
    "SPLITS",
    "Check",
    "Family",
    "Reference",
    "Score",
    "Task",
    "extract_answer",
    "gap_of",
    "generate",
    "get_family",
    "list_families",
    "reward_of",
    "split_of",
    "split_seeds",
    "verify",
    "__version__",
]

try:  # Gymnasium is a core dependency, but keep `import opsgym` usable without it.
    from . import envs as _envs  # noqa: F401
    from . import streams as _streams  # noqa: F401  (registers OpsGym/Stream-*-v0)
except ImportError:  # pragma: no cover
    pass

from . import roles  # noqa: E402, F401  (the roles line; registers OpsGym/Roles-* when Gymnasium is present)
