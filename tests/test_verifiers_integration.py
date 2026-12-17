"""The verifiers (verifiers.v1) taskset, tested against the real library: loading by
taskset id, scoring through Task.score on a real Trace, the gold check, and
the vf-validate CLI."""

import asyncio
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

vf = pytest.importorskip("verifiers.v1")

from verifiers.v1.state import state_cls  # noqa: E402
from verifiers.v1.trace import Trace, TraceTask  # noqa: E402
from verifiers.v1.utils.loaders import load_taskset, taskset_config_type  # noqa: E402


def make_tasks(**kw):
    cls = taskset_config_type("opsgym-verifiers")
    return list(load_taskset(cls(id="opsgym-verifiers", **kw)))


def score(task, reply):
    trace = Trace(
        task=TraceTask.from_task(task),
        state=state_cls(type(task))(),
        agent=vf.AgentInfo(config=vf.AgentConfig(), name="test", trainable=False),
    )
    trace.root_reply = reply
    asyncio.run(task.score(trace))
    return trace


def test_load_all_families():
    tasks = make_tasks(family="all", difficulty="easy", num_tasks=1)
    assert len(tasks) == 7
    assert tasks[0].data.id == "opsgym/jobshop-v0/easy/0" and tasks[0].data.prompt


def test_scoring_through_the_library():
    for task in make_tasks(family="all", difficulty="easy", num_tasks=1, offset=4):
        sol = task.data.opsgym["reference"]["solution"]
        good = score(task, "Here you go:\n```json\n" + json.dumps(sol) + "\n```")
        assert good.reward == 1.0
        assert good.metrics["feasible"] == 1.0 and good.metrics["gap"] == 0.0
        bad = score(task, "I am not sure.")
        assert bad.reward == 0.0
        assert asyncio.run(task.validate()) is True


def test_reward_mode_config():
    cls = taskset_config_type("opsgym-verifiers")
    cfg = cls(id="opsgym-verifiers", family="knapsack", difficulty="medium", num_tasks=1,
              task={"reward_mode": "feasibility"})
    task = next(iter(load_taskset(cfg)))
    trace = score(task, json.dumps({"items": []}))
    assert trace.reward == 1.0  # empty knapsack is feasible


def vf_validate_exe():
    local = Path(sys.executable).parent / "vf-validate"
    return str(local) if local.exists() else shutil.which("vf-validate")


@pytest.mark.skipif(vf_validate_exe() is None, reason="vf-validate not found")
def test_vf_validate_cli(tmp_path):
    exe = vf_validate_exe()
    proc = subprocess.run(
        [exe, "opsgym-verifiers", "--taskset.family", "cvrp", "--taskset.num-tasks", "2",
         "--runtime.type", "subprocess", "-o", str(tmp_path / "out")],
        capture_output=True, text=True, timeout=600, check=False,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    (path,) = (tmp_path / "out").glob("*/summary.json")  # one run directory per invocation
    summary = json.loads(path.read_text())
    assert summary["outcomes"]["valid"] == 2, summary  # gold and no-op checks pass on both tasks
    assert summary["checks"]["gold"]["valid"] == 2 and summary["checks"]["noop"]["valid"] == 2


def test_roles_tasks_through_the_library():
    tasks = make_tasks(family="roles_roster", difficulty="easy", split="dev", num_tasks=3)
    assert tasks[0].data.id == "opsgym/roles-roster-v0/easy/10000"
    for task in tasks:
        sol = task.data.opsgym["reference"]["solution"]
        good = score(task, "```json\n" + json.dumps(sol) + "\n```")
        assert good.reward == 1.0 and good.metrics["parsed"] == 1.0
        esc = score(task, json.dumps({"action": "escalate", "reason": "conflict"}))
        must = task.data.opsgym["hidden"]["must_escalate"]
        assert esc.reward == (1.0 if must else 0.25) and esc.metrics["escalated"] == 1.0
        assert asyncio.run(task.validate()) is True


@pytest.mark.skipif(vf_validate_exe() is None, reason="vf-validate not found")
def test_vf_validate_cli_roles(tmp_path):
    proc = subprocess.run(
        [vf_validate_exe(), "opsgym-verifiers", "--taskset.family", "roles_jobshop", "--taskset.split", "dev",
         "--taskset.num-tasks", "2", "--runtime.type", "subprocess", "-o", str(tmp_path / "out")],
        capture_output=True, text=True, timeout=600, check=False,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    (path,) = (tmp_path / "out").glob("*/summary.json")
    summary = json.loads(path.read_text())
    assert summary["checks"]["gold"]["valid"] == 2 and summary["checks"]["noop"]["valid"] == 2
