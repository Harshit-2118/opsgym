"""benchmarks/streams_llm.py: the in-context stream run. Its worked examples come
from training generators only, and they are correct answers."""

import importlib.util
from pathlib import Path

import opsgym
from opsgym.streams import get_stream

ROOT = Path(__file__).resolve().parents[1]


def _mod():
    spec = importlib.util.spec_from_file_location("streams_llm", ROOT / "benchmarks" / "streams_llm.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_plan_and_memory_use_training_seeds_only():
    m = _mod()
    assert m.plan("ScaleDrift", False) == [(-1, 0), (0, 0), (1, 0), (2, 0), (3, 0)]
    assert m.plan("ScaleDrift", True)[-3:] == [(1, 1), (2, 2), (3, 3)]
    st = get_stream("ScaleDrift")
    eval_seeds = {(s.family, s.seed) for j in range(st.n_phases) for s in st.eval_specs(j)}
    for phase in range(st.n_phases):
        mem = m.demo_specs("ScaleDrift", phase, 0, 2)
        assert set(mem) == {"jobshop", "cvrp", "rostering"}
        for specs in mem.values():
            assert len(specs) == 2 and all(s.split == "train" and s.phase == phase for s in specs)
            assert not {(s.family, s.seed) for s in specs} & eval_seeds


def test_worked_examples_are_reference_answers_and_precede_the_task():
    m = _mod()
    demos = [s.task() for s in m.demo_specs("ScaleDrift", 0, 0, 1)["rostering"]]
    for d in demos:
        d.solve(60)
        assert opsgym.verify(d, m.answer_text(d.reference.solution)).reward == 1.0
    task = get_stream("ScaleDrift").train_spec(0, 1, 5, component="rostering/easy").task()
    msgs = m.messages_for(task, demos)
    assert [x["role"] for x in msgs] == ["system", "user", "assistant", "user"]
    assert demos[0].prompt in msgs[1]["content"] and task.prompt in msgs[3]["content"]
    assert m.messages_for(task, [])[-1] == msgs[-1]
