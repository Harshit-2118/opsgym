"""OpsGym/Stream-<Name>-v0: env checker, phase schedule, determinism and episodes."""

import json

import gymnasium as gym
import pytest
from gymnasium.utils.env_checker import check_env

import opsgym
from opsgym.streams import STREAMS, all_stream_env_ids, get_stream
from opsgym.streams.env import stream_env_id
from opsgym.streams.llm import stream_rows

IDS = all_stream_env_ids()


def test_ids_registered():
    assert IDS == [f"OpsGym/Stream-{n}-v0" for n in ("FamilyShift", "ScaleDrift", "ConstraintDrift", "Recurring")]
    assert all(i in gym.registry for i in IDS)


@pytest.mark.parametrize("eid", IDS)
def test_check_env(eid):
    env = gym.make(eid)
    check_env(env.unwrapped, skip_render_check=True)
    env.close()


@pytest.mark.parametrize("name", list(STREAMS))
def test_phase_schedule_and_info(name):
    T = get_stream(name).n_phases
    env = gym.make(stream_env_id(name), episodes_per_phase=3)
    _, info = env.reset(seed=1)
    phases = [info["phase"]]
    for _ in range(3 * T + 4):
        _, info = env.reset()
        phases.append(info["phase"])
        assert info["n_phases"] == T and info["stream"] == name and info["stream_seed"] == 1
        assert info["phase_name"] == get_stream(name).phases[info["phase"]].name
        assert info["phase_episode"] == info["stream_episode"] - 3 * info["phase"]
    # 3 episodes per phase, then the last phase holds.
    assert phases == [p for p in range(T) for _ in range(3)] + [T - 1] * 5


def test_uneven_schedule():
    env = gym.make("OpsGym/Stream-Recurring-v0", episodes_per_phase=[1, 2, 1, 1])
    env.reset(seed=0)
    phases = [env.unwrapped.task_spec.phase]
    for _ in range(5):
        env.reset()
        phases.append(env.unwrapped.task_spec.phase)
    assert phases == [0, 1, 1, 2, 3, 3]
    with pytest.raises(ValueError):
        gym.make("OpsGym/Stream-Recurring-v0", episodes_per_phase=[1, 2])


@pytest.mark.parametrize("eid", ["OpsGym/Stream-ScaleDrift-v0", "OpsGym/Stream-ConstraintDrift-v0"])
def test_determinism(eid):
    def run(seed):
        env = gym.make(eid, episodes_per_phase=2)
        obs, info = env.reset(seed=seed)
        out = [(obs, info["task_id"], info["phase"])]
        for _ in range(9):
            obs, info = env.reset()
            out.append((obs, info["task_id"], info["phase"]))
        return out
    a, b, c = run(11), run(11), run(12)
    assert a == b and a != c


def test_episode_option_resumes():
    env = gym.make("OpsGym/Stream-FamilyShift-v0", episodes_per_phase=2)
    env.reset(seed=4)
    ids = [env.unwrapped.task.id]
    for _ in range(6):
        env.reset()
        ids.append(env.unwrapped.task.id)
    env2 = gym.make("OpsGym/Stream-FamilyShift-v0", episodes_per_phase=2)
    env2.reset(seed=4)
    _, info = env2.reset(options={"episode": 5})
    assert info["task_id"] == ids[5] and info["stream_episode"] == 5


def test_episode_with_reference_answer():
    env = gym.make("OpsGym/Stream-ConstraintDrift-v0", episodes_per_phase=1)
    env.reset(seed=0)
    for _ in range(3):
        _, info = env.reset()
    assert info["phase"] == 3 and info["constraints"]
    task = env.unwrapped.task
    ref = task.solve()
    obs, reward, term, trunc, info = env.step("```json\n" + json.dumps(ref.solution) + "\n```")
    assert reward == 1.0 and term and not trunc and info["phase"] == 3
    with pytest.raises(RuntimeError):
        env.step("{}")


def test_rows_match_env_order():
    rows = list(stream_rows("ScaleDrift", stream_seed=5, episodes_per_phase=2))
    env = gym.make("OpsGym/Stream-ScaleDrift-v0", episodes_per_phase=2)
    _, info = env.reset(seed=5)
    ids = [info["task_id"]]
    for _ in range(len(rows) - 1):
        _, info = env.reset()
        ids.append(info["task_id"])
    assert [r["task_id"] for r in rows] == ids
    assert [r["phase"] for r in rows] == [0, 0, 1, 1, 2, 2, 3, 3]


def test_custom_components_are_marked():
    st = get_stream("ScaleDrift")
    task = st.train_spec(3, 0, 0, component="jobshop/hard+").task()
    assert task.custom and task.instance["n_jobs"] == 10 and task.instance["n_machines"] == 7
    assert opsgym.get_family("jobshop").check(task.instance, opsgym.get_family("jobshop").heuristic(task.instance)).feasible
