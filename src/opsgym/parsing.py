"""Extracting the answer object from free-form model output.

The rule (also in ``docs/tasks.md#answer-extraction``):

1. If the text contains ``<answer>...</answer>``, only the last such block is
   searched.
2. Otherwise, if it contains fenced code blocks (```` ``` ````), they are searched
   from last to first.
3. Otherwise the whole text is searched.

Within the searched text, the answer is the last JSON object that has all of the
family's required top-level keys. If no object has them, the last JSON object
found is returned (and the checker reports the missing key). At most
``MAX_SCAN_CHARS`` characters from the end of each searched region are examined.
"""

from __future__ import annotations

import json
import re
from typing import Any, Iterable, List, Optional, Tuple

MAX_SCAN_CHARS = 100_000
MAX_DECODE_ATTEMPTS = 2_000

_ANSWER_TAG = re.compile(r"<answer>(.*?)</answer>", re.DOTALL | re.IGNORECASE)
_FENCE = re.compile(r"```[a-zA-Z0-9_-]*\s*\n?(.*?)```", re.DOTALL)
_DECODER = json.JSONDecoder()


def _objects(text: str) -> List[dict]:
    """JSON objects that start at a ``{`` in ``text``, in order of their start
    position from last to first."""
    text = text[-MAX_SCAN_CHARS:]
    found: List[dict] = []
    attempts = 0
    pos = len(text)
    while attempts < MAX_DECODE_ATTEMPTS:
        pos = text.rfind("{", 0, pos)
        if pos < 0:
            break
        attempts += 1
        try:
            obj, _ = _DECODER.raw_decode(text, pos)
        except (ValueError, RecursionError):
            continue
        if isinstance(obj, dict):
            found.append(obj)
    return found


def _regions(text: str) -> List[str]:
    tags = _ANSWER_TAG.findall(text)
    if tags:
        return [tags[-1]]
    fences = _FENCE.findall(text)
    if fences:
        return list(reversed(fences))
    return [text]


def extract_answer(text: Any, keys: Iterable[str]) -> Tuple[Optional[dict], Optional[str]]:
    """Return ``(answer_object, error)``. ``answer_object`` is ``None`` when no
    JSON object can be found; ``error`` then says why."""
    if isinstance(text, dict):
        return text, None
    if not isinstance(text, str):
        return None, f"answer must be a string or a dict, got {type(text).__name__}"
    keys = tuple(keys)
    fallback: Optional[dict] = None
    for region in _regions(text):
        objs = _objects(region)
        for obj in objs:
            if all(k in obj for k in keys):
                return obj, None
        if objs and fallback is None:
            fallback = objs[0]
    if fallback is not None:
        return fallback, None
    return None, "no JSON object found in the answer"
