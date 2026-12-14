"""Answer extraction from free text."""

import json

from hypothesis import given, settings
from hypothesis import strategies as st

import opsgym
from opsgym import extract_answer

KEYS = ("routes",)


def test_fenced_block_last_wins():
    text = 'first ```json\n{"routes": [[1]]}\n``` then ```json\n{"routes": [[2]]}\n```'
    assert extract_answer(text, KEYS)[0] == {"routes": [[2]]}


def test_answer_tag_takes_priority():
    text = '<answer>{"routes": [[3]]}</answer> ```json\n{"routes": [[2]]}\n```'
    assert extract_answer(text, KEYS)[0] == {"routes": [[3]]}


def test_bare_json_with_trailing_text_and_nested_objects():
    text = 'I think {"note": {"a": 1}} and the answer is {"routes": [[1, 2]], "meta": {"x": 1}}. Done.'
    assert extract_answer(text, KEYS)[0] == {"routes": [[1, 2]], "meta": {"x": 1}}


def test_object_without_keys_is_fallback():
    assert extract_answer('{"foo": 1}', KEYS)[0] == {"foo": 1}


def test_no_json():
    obj, err = extract_answer("nothing here", KEYS)
    assert obj is None and "no JSON" in err


def test_dict_passthrough_and_bad_type():
    assert extract_answer({"routes": []}, KEYS)[0] == {"routes": []}
    assert extract_answer(42, KEYS)[0] is None


@settings(max_examples=200, deadline=None)
@given(st.text(max_size=400))
def test_extract_never_raises(text):
    extract_answer(text, KEYS)


json_values = st.recursive(
    st.none() | st.booleans() | st.integers(-5, 20) | st.floats(allow_nan=False) | st.text(max_size=5),
    lambda inner: st.lists(inner, max_size=5) | st.dictionaries(st.sampled_from(
        ["start_times", "routes", "items", "roster", "batches", "x"]), inner, max_size=4),
    max_leaves=30,
)


@settings(max_examples=150, deadline=None)
@given(family=st.sampled_from(opsgym.FAMILIES), value=json_values)
def test_verify_never_raises_on_arbitrary_json(family, value):
    task = opsgym.generate(family, 0, "easy")
    s = opsgym.verify(task, json.dumps(value), reward_mode="feasibility")
    assert s.reward in (0.0, 1.0)
