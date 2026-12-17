"""The training recipe (train/, docs/training.md) never touches a sealed task.

* Every committed training config resolves to public settings on train seeds only,
  and building its task pool requests no sealed roles task and no base test seed
  (a tripwire records every sealed request).
* The seal check refuses test seeds, dev seeds, the held-out settings and unknown
  families, also when the unseal switch for evaluation harnesses is set.
* The reward function and both samplers (uniform and band-prioritised) run on the
  pool alone; the sampler keeps TRL's RepeatSampler structure.
* No file under train/ other than eval_checkpoint.py unseals, names a sealed
  setting or the test split, or imports the evaluation script.

These tests need neither torch nor TRL: they import train/recipe.py only.
"""

import ast
import importlib.util
import json
import sys
from pathlib import Path

import pytest

import opsgym
from opsgym import roles
from opsgym.roles import seal

ROOT = Path(__file__).resolve().parents[1]
TRAIN = ROOT / "train"
CONFIGS = sorted((TRAIN / "configs").glob("*.toml"))
#: The only file under train/ that may unseal (final evaluation).
EVAL = "eval_checkpoint.py"

pytest.importorskip("tomllib" if sys.version_info >= (3, 11) else "tomli")


def _recipe():
    spec = importlib.util.spec_from_file_location("opsgym_train_recipe", TRAIN / "recipe.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


recipe = _recipe()


def test_there_are_configs():
    names = {p.name for p in CONFIGS}
    assert "roles_qwen2.5-3b.toml" in names and "smoke_cpu_qwen2.5-0.5b.toml" in names


@pytest.mark.parametrize("path", CONFIGS, ids=lambda p: p.name)
def test_configs_train_on_public_train_seeds_only(path):
    for arm in recipe.ARMS:
        cfg = recipe.load_config(path, arm=arm)
        assert cfg["data"]["split"] == "train"
        assert set(cfg["data"]["settings"]) <= {"easy", "medium"}
        cells = recipe.training_cells(cfg)
        assert cells
        for fam, setting, seed in cells:
            assert seed >= 20_000 and roles.split_of(seed) == "train" and opsgym.splits.split_of(seed) == "train"
            assert not seal.is_sealed(seed, setting)
        # The model is pinned to a revision (a 40-hex commit).
        rev = cfg["model"]["revision"]
        assert len(rev) == 40 and all(c in "0123456789abcdef" for c in rev)


def test_building_the_pool_touches_no_sealed_task(monkeypatch, tmp_path):
    monkeypatch.delenv(seal.UNSEAL_ENV, raising=False)
    cfg = recipe.load_config(TRAIN / "configs" / "smoke_cpu_qwen2.5-0.5b.toml")
    cfg["data"]["pool_per_cell"] = 1
    cfg["data"]["jobs"] = 1  # in-process, so the tripwires see every request
    with seal.watch() as seen, opsgym.splits.watch() as seen_base:
        pool = recipe.build_pool(cfg, cache=tmp_path / "pool.jsonl", log=lambda s: None)
        rows = recipe.build_rows(pool, cfg["data"]["template"])
        # Reward: the oracle's answer scores 1 on every task; garbage scores 0.
        reward = recipe.RolesReward(pool)
        answers = []
        for r in rows:
            t = pool[r["task_key"]]
            ref = t.solve()
            if t.must_escalate:
                answers.append(json.dumps({"action": "escalate", "reason": "conflict"}))
            else:
                answers.append(json.dumps({"action": "repair", **ref.solution}))
        assert reward(completions=answers, task_key=[r["task_key"] for r in rows]) == [1.0] * len(rows)
        conv = [[{"role": "assistant", "content": "no idea"}]] * len(rows)
        assert reward(completions=conv, task_key=[r["task_key"] for r in rows]) == [0.0] * len(rows)
        # The cache reloads the same tasks.
        again = recipe.build_pool(cfg, cache=tmp_path / "pool.jsonl", log=lambda s: None)
        assert recipe.pool_sha256(again) == recipe.pool_sha256(pool)
    assert seen == [] and seen_base == []
    assert len(pool) == 4 and {r["domain"] for r in rows} == {
        "roles_jobshop:easy", "roles_jobshop:medium", "roles_roster:easy", "roles_roster:medium"}


@pytest.mark.parametrize("unseal_env", [False, True])
def test_the_seal_check_refuses_sealed_and_non_train_tasks(monkeypatch, unseal_env):
    if unseal_env:  # an evaluation harness's switch does not open training
        monkeypatch.setenv(seal.UNSEAL_ENV, "1")
    else:
        monkeypatch.delenv(seal.UNSEAL_ENV, raising=False)
    recipe.check_training_cells([("roster", "easy", 20_000), ("jobshop", "medium", 2**31 - 1)])
    bad = [("roster", "easy", 0), ("jobshop", "medium", 9_999), ("roster", "easy", 10_000),
           ("jobshop", "easy", 19_999), ("nope", "easy", 20_000)]
    bad += [(f, s, 20_000) for f in roles.ROLE_FAMILIES for s in seal.SEALED_SETTINGS]
    for cell in bad:
        with pytest.raises(ValueError):
            recipe.check_training_cells([cell])
    for split in ("test", "dev"):
        with pytest.raises(ValueError):
            recipe.check_training_cells([("roster", "easy", 20_000)], split=split)
    cfg = recipe.load_config(TRAIN / "configs" / "roles_qwen2.5-3b.toml")
    for key, value in (("split", "test"), ("split", "dev"), ("settings", ["easy", seal.SEALED_SETTINGS[0]]),
                       ("settings", [seal.SEALED_SETTINGS[-1]])):
        c = json.loads(json.dumps(cfg))
        c["data"][key] = value
        c["data"]["pool_per_cell"] = 2
        with pytest.raises(ValueError):
            recipe.training_cells(c)


def _rows():
    rows = []
    for d, n in (("roles_jobshop:easy", 3), ("roles_jobshop:medium", 3), ("roles_roster:easy", 3),
                 ("roles_roster:medium", 3)):
        rows += [{"domain": d, "task_key": f"{d}|{i}"} for i in range(n)]
    return rows


@pytest.mark.parametrize("arm", ["uniform", "prioritized"])
def test_domain_sampler_keeps_the_repeat_structure(arm):
    rows = _rows()
    s = recipe.DomainRepeatSampler(rows, arm=arm, mini_repeat_count=4, batch_size=2, repeat_count=3, seed=0,
                                   config=recipe.PrioritizedConfig(pass_threshold=0.5))
    out = list(s)
    assert len(out) == len(s) == (12 // 2) * 2 * 4 * 3
    block = 2 * 4 * 3
    for b in range(0, len(out), block):
        chunk = out[b:b + block]
        once = chunk[: 2 * 4]
        assert chunk == once * 3  # the generation batch is repeated repeat_count times
        assert once[0:4] == [once[0]] * 4 and once[4:8] == [once[4]] * 4  # each prompt G times
    assert all(0 <= i < len(rows) for i in out)
    # Deterministic for a seed.
    again = recipe.DomainRepeatSampler(rows, arm=arm, mini_repeat_count=4, batch_size=2, repeat_count=3, seed=0,
                                       config=recipe.PrioritizedConfig(pass_threshold=0.5))
    assert list(again) == out


def test_prioritized_arm_learns_from_feedback():
    rows = _rows()
    s = recipe.DomainRepeatSampler(rows, arm="prioritized", mini_repeat_count=1, batch_size=1, seed=0,
                                   config=recipe.PrioritizedConfig(pass_threshold=0.5, ema=0.5))
    for _ in range(40):
        s.update("roles_jobshop:easy", 1.0)  # solved: high band
        s.update("roles_roster:medium", -1.0)  # failing: low band
    p = s.probabilities()
    assert p["roles_roster:medium"] > p["roles_jobshop:easy"]
    u = recipe.DomainRepeatSampler(rows, arm="uniform", mini_repeat_count=1, seed=0)
    u.update("roles_jobshop:easy", 1.0)
    assert set(u.probabilities().values()) == {0.25}


def _train_files():
    return sorted(p for p in TRAIN.glob("*.py"))


def test_only_the_evaluation_script_may_unseal_or_name_sealed_sets():
    assert (TRAIN / EVAL).exists()
    forbidden_strings = {"test", "heldout", *seal.SEALED_SETTINGS}
    offenders = []
    for path in _train_files():
        tree = ast.parse(path.read_text())
        for node in ast.walk(tree):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                mods = [a.name for a in node.names] + [getattr(node, "module", None) or ""]
                if any("eval_checkpoint" in m for m in mods):
                    offenders.append(f"{path.name}:{node.lineno}: imports the evaluation script")
            if path.name == EVAL:
                continue
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value in forbidden_strings:
                offenders.append(f"{path.name}:{node.lineno}: names {node.value!r}")
            if isinstance(node, ast.Constant) and node.value == seal.UNSEAL_ENV:
                offenders.append(f"{path.name}:{node.lineno}: uses the unseal variable")
            name = getattr(node, "attr", None) or getattr(node, "id", None)
            if isinstance(node, (ast.Attribute, ast.Name)) and name in ("unseal", "UNSEAL_ENV"):
                offenders.append(f"{path.name}:{node.lineno}: uses {name}")
            if isinstance(node, ast.ImportFrom) and any(a.name in ("unseal", "UNSEAL_ENV") for a in node.names):
                offenders.append(f"{path.name}:{node.lineno}: imports the unseal switch")
    assert offenders == [], offenders
