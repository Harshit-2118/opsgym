"""opsgym as a verifiers (``verifiers.v1``) taskset.

Install with ``pip install 'opsgym[verifiers]'`` (Python 3.11+), then load it by
its taskset id ``opsgym-verifiers``:

    vf-validate opsgym-verifiers --taskset.family jobshop --taskset.difficulty easy --runtime.type subprocess

Each task's prompt is the opsgym prompt; the reward is the opsgym verifier's
reward for the agent's last reply (``trace.last_reply``). ``validate`` (the
gold check) scores the stored reference solution, which must earn reward 1.
"""

from .taskset import OpsGymTask, OpsGymTaskConfig, OpsGymTaskData, OpsGymTaskset, OpsGymTasksetConfig

__all__ = ["OpsGymTaskset", "OpsGymTask", "OpsGymTaskData", "OpsGymTaskConfig", "OpsGymTasksetConfig"]
