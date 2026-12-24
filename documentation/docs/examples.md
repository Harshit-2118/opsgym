# Examples and notebook

## Colab quickstart

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/skelf-labs/opsgym/blob/main/examples/notebooks/quickstart.ipynb)

[`examples/notebooks/quickstart.ipynb`](https://github.com/skelf-labs/opsgym/blob/main/examples/notebooks/quickstart.ipynb)
installs opsgym from GitHub, generates a seeded task, scores answers with the exact
verifier, and runs a few Gymnasium episodes with the shipped random and greedy baselines,
printing each episode's reward and the mean. It runs on a free Colab CPU runtime, and CI
executes it top to bottom.

## Install locally

```bash
git clone https://github.com/skelf-labs/opsgym.git
cd opsgym
python -m venv .venv && . .venv/bin/activate     # Python 3.11–3.13
pip install -e .                                  # installs gymnasium and ortools
```

The README's [Quickstart](../../README.md#quickstart) walks through the same API with its
expected output.

## Scripts

All in [`examples/python/`](https://github.com/skelf-labs/opsgym/tree/main/examples/python):

| script | what it does |
|---|---|
| [`quickstart.py`](https://github.com/skelf-labs/opsgym/blob/main/examples/python/quickstart.py) | the README quickstart: generate, verify, one Gymnasium episode (CI checks its output against the README) |
| [`trl_grpo.py`](https://github.com/skelf-labs/opsgym/blob/main/examples/python/trl_grpo.py) | GRPO with TRL on the base families, scored by `opsgym.verify` (experimental; a starting point, not a tuned recipe) |
| [`inspect_eval.py`](https://github.com/skelf-labs/opsgym/blob/main/examples/python/inspect_eval.py) | an Inspect AI evaluation (offline by default) |
| [`openenv_client.py`](https://github.com/skelf-labs/opsgym/blob/main/examples/python/openenv_client.py) | a scripted agent for the OpenEnv server (no model involved) |

The GRPO recipe for the roles line lives in
[`train/`](https://github.com/skelf-labs/opsgym/tree/main/train) and is described under
[Training](../../docs/training.md).
