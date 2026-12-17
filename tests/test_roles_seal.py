"""The sealed evaluation set of the roles line (quality bar Q5).

* The generator refuses sealed tasks (test split, ``heldout`` setting) unless the
  caller unseals.
* The generator and the selection code (the dev path of the benchmark, which was
  used to choose the presets and the label mix, and every adapter's default) do
  not touch a sealed task: a tripwire records every sealed request.
* Only the final benchmark (and the final evaluation of a trained checkpoint,
  ``train/eval_checkpoint.py``) may call ``unseal`` or set the unseal variable: a
  scan of every tracked Python file fails on any other call site.
"""

import ast
import importlib.util
import subprocess
from pathlib import Path

import pytest

from opsgym import roles
from opsgym.roles import seal

ROOT = Path(__file__).resolve().parents[1]
#: Files allowed to unseal: the seal itself, the final benchmark and the final
#: evaluation of a trained checkpoint (the training code itself may not: see
#: tests/test_train_seal.py).
ALLOWED = {"src/opsgym/roles/seal.py", "benchmarks/roles_benchmark.py", "train/eval_checkpoint.py"}


def test_sealed_tasks_are_refused(monkeypatch):
    monkeypatch.delenv(seal.UNSEAL_ENV, raising=False)
    for fam in roles.ROLE_FAMILIES:
        with pytest.raises(seal.SealedSeedError):
            roles.generate(fam, 0, "easy")
        with pytest.raises(seal.SealedSeedError):
            roles.generate(fam, 9_999, "hard")
        with pytest.raises(seal.SealedSeedError):
            roles.generate(fam, 10_000, "heldout")  # heldout is sealed for every seed
    with seal.unseal("test of the seal itself"):
        assert roles.generate("roster", 0, "easy").seed == 0
    with pytest.raises(seal.SealedSeedError):
        roles.generate("roster", 0, "easy")


def test_generator_and_selection_code_never_touch_sealed_tasks(monkeypatch):
    monkeypatch.delenv(seal.UNSEAL_ENV, raising=False)
    spec = importlib.util.spec_from_file_location("roles_benchmark", ROOT / "benchmarks" / "roles_benchmark.py")
    bench = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bench)
    with seal.watch() as seen:
        # Generation on dev and train seeds, including the internal rejection loop.
        for fam in roles.ROLE_FAMILIES:
            for s in ("easy", "medium"):
                roles.generate(fam, 10_000, s)
                roles.generate(fam, 20_000, s)
        # The selection path: the benchmark on the dev split.
        g = bench.gen_cell(("roster", "easy", "dev", 10_001, 30.0))
        bench.score_cell((g["task"], g["task"]["instance"]["notes"], "dev", 30.0))
        # Adapter defaults: Gymnasium (train split) and the reasoning-gym dataset.
        import gymnasium as gym

        env = gym.make("OpsGym/Roles-Roster-Easy-v0")
        env.reset(seed=0)
        from opsgym.integrations.reasoning_gym import RolesConfig, RolesDataset

        RolesDataset(RolesConfig(size=1))[0]
    assert seen == []


def _tracked_python_files():
    out = subprocess.run(["git", "ls-files", "*.py"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    return [p for p in out.split() if (ROOT / p).exists()]


def test_only_the_final_benchmark_unseals():
    offenders = []
    for rel in _tracked_python_files():
        if rel in ALLOWED or rel.startswith("tests/"):
            continue
        src = (ROOT / rel).read_text()
        for node in ast.walk(ast.parse(src)):
            # Code that reads or sets the unseal variable (prose in docstrings is fine).
            if isinstance(node, ast.Constant) and node.value == seal.UNSEAL_ENV:
                offenders.append(f"{rel}:{node.lineno}: uses {seal.UNSEAL_ENV}")
            if isinstance(node, (ast.Attribute, ast.Name)) and getattr(node, "attr", getattr(node, "id", "")) == "UNSEAL_ENV":
                offenders.append(f"{rel}:{node.lineno}: uses UNSEAL_ENV")
            if isinstance(node, ast.ImportFrom) and any(a.name == "unseal" for a in node.names):
                offenders.append(f"{rel}:{node.lineno}: imports unseal")
            if isinstance(node, ast.Call):
                f = node.func
                name = f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", "")
                if name == "unseal":
                    offenders.append(f"{rel}:{node.lineno}: calls unseal()")
    assert offenders == [], offenders


def test_split_table():
    assert seal.split_of(0) == "test" and seal.split_of(9_999) == "test"
    assert seal.split_of(10_000) == "dev" and seal.split_of(20_000) == "train"
    assert list(seal.split_seeds("dev", 2)) == [10_000, 10_001]
