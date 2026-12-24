# API reference

Generated from the docstrings in [`src/`](https://github.com/skelf-labs/opsgym/tree/main/src)
by [mkdocstrings](https://mkdocstrings.github.io/) (static analysis; nothing is imported
while the site is built).

| page | module | what it covers |
|---|---|---|
| [opsgym](opsgym.md) | `opsgym.api` | `generate`, `verify`, the reward modes |
| [Core types](core.md) | `opsgym.core` | `Task`, `Score`, `Check`, `Reference`, the `Family` base class and registry |
| [Gymnasium environments](envs.md) | `opsgym.envs` | `OpsGymEnv` and the `OpsGym/*-v0` IDs |
| [Splits and the test seal](splits.md) | `opsgym.splits` | the fixed train/dev/test seed ranges |
| [Roles](roles.md) | `opsgym.roles` | repair with stakes: generation, verification, reward |
| [Streams](streams.md) | `opsgym.streams` | continual-learning streams, retention metrics, samplers |
| [Integrations](integrations.md) | `opsgym.integrations` | TRL and reasoning-gym adapters |

The task, environment and reward contracts themselves are specified in prose under
*Contracts* ([tasks](../../../docs/tasks.md), [environment](../../../docs/environment.md)).
