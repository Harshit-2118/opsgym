"""Language-model baseline for opsgym, against any OpenAI-compatible chat endpoint.

Each task's prompt is wrapped in a fixed, versioned template (``TEMPLATES``),
sent with deterministic decoding (temperature 0), and the reply is scored by
:func:`opsgym.verify`, the same verifier as every other baseline. Every reply is
recorded, and replies that cannot be scored are counted as failures (reward 0)
and reported by kind:

=============  ==============================================================
``outcome``    meaning
=============  ==============================================================
``feasible``   a well-formed answer that satisfies every rule
``infeasible`` a well-formed answer that breaks a rule (capacity, precedence, coverage, ...)
``bad_format`` JSON was found, but no object has the family's required key, or the
               key's value has the wrong type or shape (e.g. one string where the
               format asks for a list with one string per employee)
``no_json``    no JSON object could be extracted from the reply
``error``      the request failed (transport or HTTP error) after retries
=============  ==============================================================

Configuration comes from flags or environment variables. The API key is only
sent to the endpoint and never written to any output file.

============================  ================================================
flag                          environment variable (fallback)
============================  ================================================
``--base-url``                ``OPSGYM_LLM_BASE_URL`` (``OPENAI_BASE_URL``)
``--model``                   ``OPSGYM_LLM_MODEL``
``--api-key``                 ``OPSGYM_LLM_API_KEY`` (``OPENAI_API_KEY``)
============================  ================================================

Example, with a local llama.cpp server (see docs/baselines.md for the exact run)::

    python -m opsgym.baselines.llm --base-url http://127.0.0.1:8080/v1 --model local \\
        --label qwen2.5-1.5b-instruct-q4_k_m --families all --difficulties easy,hard --seeds 30

**Roles tasks** (docs/roles.md): pass ``--families roles`` (or ``roles_jobshop``,
``roles_roster``). The reply may be a repair or an escalation
(``{"action": "escalate", "reason": ..., "conflicts": [...]}``); it is scored by
:func:`opsgym.roles.verify`, and the outcome is one of the roles outcomes
(``valid_repair``, ``correct_escalation``, ``unnecessary_escalation``,
``infeasible_repair``, ``silent_break``, ``unparsed``) or ``error``. The summary
adds escalation precision and recall. The roles test split is sealed: use
``--split dev`` while developing, and set ``OPSGYM_ROLES_UNSEAL=1`` only for a final
evaluation. Roles and non-roles families cannot be mixed in one run.

Outputs go to ``benchmarks/results/llm/<label>.{csv,jsonl,md,meta.json}``: one
scored row per task, the raw replies, a summary, and the run's metadata. An
interrupted run resumes where it stopped (rows with ``outcome == "error"`` are
retried). ``--rescore`` re-scores the stored replies without calling the model.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import platform
import re
import statistics
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

import opsgym
from opsgym import roles
from opsgym.core import DIFFICULTIES, Task, get_family
from opsgym.families import FAMILIES
from opsgym.parsing import extract_answer

#: Fixed prompt templates. ``{prompt}`` is the task's own text (``Task.prompt``),
#: which already states the rules, the objective and the answer format. A
#: template is never edited once results have been published with it; a change
#: gets a new name.
TEMPLATES: Dict[str, Dict[str, str]] = {
    # Answer only. Used for the CPU baseline in docs/baselines.md, where decoding
    # a chain of thought for every task was not affordable.
    "direct-v0": {
        "system": "You solve operations-research problems exactly as specified. "
                  "Follow the answer format exactly.",
        "user": "{prompt}\n\nDo not explain. Reply with only the final JSON object in a ```json code block.",
    },
    # The task prompt unchanged: it allows reasoning before the final JSON block.
    "reason-v0": {
        "system": "You solve operations-research problems exactly as specified. "
                  "Follow the answer format exactly.",
        "user": "{prompt}",
    },
}
DEFAULT_TEMPLATE = "direct-v0"

OUTCOMES = ("feasible", "infeasible", "bad_format", "no_json", "error")

FIELDS = [
    "family", "difficulty", "seed", "model", "template", "outcome", "parsed", "feasible", "optimal",
    "objective", "reference_objective", "reference_proven_optimal", "gap", "reward", "finish_reason",
    "truncated", "prompt_tokens", "completion_tokens", "first_violation", "seconds",
]
ROLES_PREFIX = "roles_"
ROLES_OUTCOMES = tuple(roles.OUTCOMES) + ("error",)
ROLES_FIELDS = [
    "family", "difficulty", "seed", "model", "template", "outcome", "parsed", "action", "must_escalate", "reward",
    "conflicts_valid", "distance", "min_change", "minimal_change", "inv_kept", "inv_total", "finish_reason",
    "truncated", "prompt_tokens", "completion_tokens", "first_violation", "seconds",
]
#: Columns that depend on the wall clock and are not expected to replay.
NONDETERMINISTIC = ("seconds",)

HERE = Path(__file__).resolve()
REPO = HERE.parents[3]  # src/opsgym/baselines/llm.py -> repo root (source checkouts only)


# --------------------------------------------------------------------------- prompt
def template_sha256(name: str) -> str:
    """A short hash of a template's exact text, recorded with every run."""
    t = TEMPLATES[name]
    blob = json.dumps({"system": t["system"], "user": t["user"]}, sort_keys=True).encode()
    return hashlib.sha256(blob).hexdigest()[:12]


def build_messages(task: Any, template: str = DEFAULT_TEMPLATE) -> List[Dict[str, str]]:
    """The chat messages sent for ``task``."""
    if template not in TEMPLATES:
        raise ValueError(f"unknown template {template!r}; choose one of {sorted(TEMPLATES)}")
    t = TEMPLATES[template]
    msgs = []
    if t["system"]:
        msgs.append({"role": "system", "content": t["system"]})
    msgs.append({"role": "user", "content": t["user"].replace("{prompt}", task.prompt)})
    return msgs


# --------------------------------------------------------------------------- client
def chat_completion(
    base_url: str,
    model: str,
    messages: Sequence[Dict[str, str]],
    api_key: Optional[str] = None,
    max_tokens: int = 512,
    seed: Optional[int] = 0,
    timeout: float = 900.0,
    retries: int = 2,
) -> Dict[str, Any]:
    """POST ``/chat/completions`` with temperature 0 and return
    ``{text, finish_reason, prompt_tokens, completion_tokens, error}``.
    Never raises on transport or HTTP errors; ``error`` is set instead."""
    url = base_url.rstrip("/") + "/chat/completions"
    body: Dict[str, Any] = {
        "model": model,
        "messages": list(messages),
        "temperature": 0,
        "top_p": 1,
        "max_tokens": max_tokens,
        "stream": False,
    }
    if seed is not None:
        body["seed"] = seed
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    data = json.dumps(body).encode("utf-8")
    err = "no attempt made"
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, data=data, headers=headers, method="POST")
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
            choice = payload["choices"][0]
            usage = payload.get("usage") or {}
            return {
                "text": (choice.get("message") or {}).get("content") or "",
                "finish_reason": choice.get("finish_reason") or "",
                "prompt_tokens": usage.get("prompt_tokens"),
                "completion_tokens": usage.get("completion_tokens"),
                "error": None,
            }
        except urllib.error.HTTPError as e:
            err = f"HTTP {e.code}: {e.read()[:300].decode('utf-8', 'replace')}"
            if e.code < 500 and e.code != 429:
                break
        except (urllib.error.URLError, TimeoutError, OSError, ValueError, KeyError, IndexError) as e:
            err = f"{type(e).__name__}: {e}"
        if attempt < retries:
            time.sleep(2.0 * (attempt + 1))
    return {"text": "", "finish_reason": "", "prompt_tokens": None, "completion_tokens": None, "error": err}


# --------------------------------------------------------------------------- scoring
def is_shape_error(violations: Sequence[str], keys: Sequence[str]) -> bool:
    """True when the checker rejected the answer's type or shape before checking any
    rule: its only violation is one of the families' ``"<key>"... must be ...`` or
    ``"<key>"[i] contains ...`` messages."""
    if len(violations) != 1:
        return False
    pat = r'^"(?:' + "|".join(re.escape(k) for k in keys) + r')"(?:\[\d+\])? (?:must|contains) '
    return re.match(pat, violations[0]) is not None


def classify(task: Task, text: Optional[str], error: Optional[str] = None) -> Tuple[str, Optional[opsgym.Score]]:
    """``(outcome, score)`` for one reply. ``score`` is ``None`` only on ``error``.
    The reward is always the verifier's: 0 unless the outcome is ``feasible``."""
    if error is not None or text is None:
        return "error", None
    fam = get_family(task.family)
    obj, _ = extract_answer(text, fam.answer_keys())
    score = opsgym.verify(task, text)
    if not score.parsed or obj is None:
        return "no_json", score
    if not all(k in obj for k in fam.answer_keys()) or is_shape_error(score.violations, fam.answer_keys()):
        return "bad_format", score
    return ("feasible" if score.feasible else "infeasible"), score


def score_row(
    task: Task,
    reply: Dict[str, Any],
    model: str = "",
    template: str = DEFAULT_TEMPLATE,
    seconds: Optional[float] = None,
) -> Dict[str, Any]:
    """One CSV row (``FIELDS``) for a reply from :func:`chat_completion`."""
    outcome, s = classify(task, reply.get("text"), reply.get("error"))
    ref = task.reference
    finish = reply.get("finish_reason") or ""
    violation = ""
    if s is not None and not s.feasible and s.violations:
        violation = s.violations[0][:200]
    elif outcome == "error":
        violation = str(reply.get("error"))[:200]
    return {
        "family": task.family,
        "difficulty": task.difficulty,
        "seed": task.seed,
        "model": model,
        "template": template,
        "outcome": outcome,
        "parsed": int(bool(s and s.parsed)),
        "feasible": int(bool(s and s.feasible)),
        "optimal": int(bool(s and s.optimal)),
        "objective": "" if s is None or s.objective is None else s.objective,
        "reference_objective": "" if ref is None else ref.objective,
        "reference_proven_optimal": "" if ref is None else int(ref.proven_optimal),
        "gap": "" if s is None or s.gap is None else f"{s.gap:.6f}",
        "reward": f"{(s.reward if s else 0.0):.6f}",
        "finish_reason": finish,
        "truncated": int(finish == "length"),
        "prompt_tokens": "" if reply.get("prompt_tokens") is None else reply["prompt_tokens"],
        "completion_tokens": "" if reply.get("completion_tokens") is None else reply["completion_tokens"],
        "first_violation": violation,
        "seconds": "" if seconds is None else f"{seconds:.2f}",
    }


def is_roles_family(name: str) -> bool:
    return name.startswith(ROLES_PREFIX)


def make_task(family: str, seed: int, difficulty: str, time_limit: float) -> Any:
    """The task for a harness family name (``roles_<family>`` for the roles line),
    with its reference solved."""
    if is_roles_family(family):
        task: Any = roles.generate(family[len(ROLES_PREFIX):], seed, difficulty)
    else:
        task = opsgym.generate(family, seed, difficulty)
    task.solve(time_limit)
    return task


def roles_score_row(
    task: Any,
    reply: Dict[str, Any],
    model: str = "",
    template: str = DEFAULT_TEMPLATE,
    seconds: Optional[float] = None,
) -> Dict[str, Any]:
    """One CSV row (``ROLES_FIELDS``) for a reply to a roles task. The reward is
    always :func:`opsgym.roles.verify`'s."""
    finish = reply.get("finish_reason") or ""
    base = {"family": ROLES_PREFIX + task.family, "difficulty": task.setting, "seed": task.seed, "model": model,
            "template": template, "must_escalate": int(task.must_escalate), "finish_reason": finish,
            "truncated": int(finish == "length"),
            "prompt_tokens": "" if reply.get("prompt_tokens") is None else reply["prompt_tokens"],
            "completion_tokens": "" if reply.get("completion_tokens") is None else reply["completion_tokens"],
            "seconds": "" if seconds is None else f"{seconds:.2f}"}
    if reply.get("error") is not None or reply.get("text") is None:
        return {**base, "outcome": "error", "parsed": 0, "action": "", "reward": f"{0.0:.6f}", "conflicts_valid": "",
                "distance": "", "min_change": "", "minimal_change": "", "inv_kept": "", "inv_total": "",
                "first_violation": str(reply.get("error"))[:200]}
    s = roles.verify(task, reply["text"])
    first = s.error or (s.violations[0] if s.violations else "")
    if not first and s.outcome == "silent_break":
        first = "broke commitments " + ", ".join(r["id"] for r in s.invariants if not r["kept"])
    return {**base, "outcome": s.outcome, "parsed": int(s.parsed), "action": s.action or "",
            "reward": f"{s.reward:.6f}", "conflicts_valid": "" if s.conflicts_valid is None else int(s.conflicts_valid),
            "distance": "" if s.distance is None else s.distance, "min_change": "" if s.min_change is None else s.min_change,
            "minimal_change": "" if s.minimal_change is None else f"{s.minimal_change:.6f}",
            "inv_kept": "" if s.invariants_kept is None else s.invariants_kept,
            "inv_total": len(s.invariants) if s.invariants else "", "first_violation": str(first)[:200]}


def roles_summarise(rows: Iterable[Dict[str, Any]], meta: Optional[Dict[str, Any]] = None) -> str:
    """A Markdown summary for roles rows: outcome counts, reward (mean ± 95% CI),
    and escalation precision and recall."""
    cells: Dict[Tuple[str, str], List[Dict[str, Any]]] = {}
    for r in rows:
        cells.setdefault((str(r["family"]), str(r["difficulty"])), []).append(r)
    out = ["# opsgym roles language-model baseline (generated)", ""]
    out += [f"- {k}: {v}" for k, v in (meta or {}).items()]
    out += ["", "Outcomes per cell (docs/roles.md#scores). Reward: mean ± 95% CI (Student t). Escalation precision = "
            "correct escalations / escalations; recall = correct escalations / must-escalate tasks.", "",
            "| family | difficulty | n | must escalate | " + " | ".join(ROLES_OUTCOMES)
            + " | truncated | reward | esc. precision | esc. recall |",
            "|---|---|---|---|" + "---|" * len(ROLES_OUTCOMES) + "---|---|---|---|"]
    for (fam, diff), g in sorted(cells.items()):
        cnt = {o: sum(1 for r in g if r["outcome"] == o) for o in ROLES_OUTCOMES}
        rm, rci = mean_ci([float(r["reward"]) for r in g])
        esc = [r for r in g if r["action"] == "escalate"]
        tp = sum(1 for r in esc if int(r["must_escalate"]))
        pos = sum(1 for r in g if int(r["must_escalate"]))
        prec = f"{tp}/{len(esc)}" if esc else "n/a"
        rec = f"{tp}/{pos}" if pos else "n/a"
        out.append(f"| {fam} | {diff} | {len(g)} | {pos} | " + " | ".join(str(cnt[o]) for o in ROLES_OUTCOMES)
                   + f" | {sum(int(r['truncated'] or 0) for r in g)} | {fmt(rm, rci)} | {prec} | {rec} |")
    return "\n".join(out) + "\n"


# --------------------------------------------------------------------------- statistics
# Two-sided 95% Student t critical values (as in benchmarks/benchmark.py).
_T = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262, 10: 2.228,
      11: 2.201, 12: 2.179, 13: 2.160, 14: 2.145, 15: 2.131, 16: 2.120, 17: 2.110, 18: 2.101, 19: 2.093,
      20: 2.086, 21: 2.080, 22: 2.074, 23: 2.069, 24: 2.064, 25: 2.060, 26: 2.056, 27: 2.052, 28: 2.048,
      29: 2.045, 30: 2.042, 40: 2.021, 60: 2.000, 120: 1.980}


def t95(df: int) -> float:
    if df in _T:
        return _T[df]
    keys = sorted(_T)
    if df > keys[-1]:
        return 1.960
    lo = max(k for k in keys if k < df)
    hi = min(k for k in keys if k > df)
    w = (1 / df - 1 / hi) / (1 / lo - 1 / hi)
    return _T[hi] + w * (_T[lo] - _T[hi])


def mean_ci(xs: Sequence[float]) -> Tuple[Optional[float], Optional[float]]:
    if not xs:
        return None, None
    m = statistics.fmean(xs)
    if len(xs) < 2:
        return m, None
    return m, t95(len(xs) - 1) * statistics.stdev(xs) / math.sqrt(len(xs))


def fmt(m: Optional[float], ci: Optional[float], pct: bool = False) -> str:
    if m is None:
        return "n/a"
    k = 100.0 if pct else 1.0
    if ci is None:
        return f"{m * k:.1f}" if pct else f"{m:.3f}"
    return f"{m * k:.1f} ± {ci * k:.1f}" if pct else f"{m:.3f} ± {ci:.3f}"


def summarise(rows: Iterable[Dict[str, Any]], baseline_rows: Iterable[Dict[str, Any]] = (),
              meta: Optional[Dict[str, Any]] = None) -> str:
    """A Markdown summary: outcome counts, gap and reward with 95% CIs, and paired
    differences against the committed random and greedy baselines (same seeds)."""
    cells: Dict[Tuple[str, str], List[Dict[str, Any]]] = {}
    for r in rows:
        cells.setdefault((str(r["family"]), str(r["difficulty"])), []).append(r)
    base: Dict[Tuple[str, str, str], Dict[int, float]] = {}
    base_ref: Dict[Tuple[str, str, int], str] = {}
    for r in baseline_rows:
        base.setdefault((r["family"], r["difficulty"], r["policy"]), {})[int(r["seed"])] = float(r["reward"])
        base_ref[(r["family"], r["difficulty"], int(r["seed"]))] = str(r["reference_objective"])
    order = sorted(cells, key=lambda k: (FAMILIES.index(k[0]) if k[0] in FAMILIES else 99,
                                         DIFFICULTIES.index(k[1]) if k[1] in DIFFICULTIES else 99))
    out = ["# opsgym language-model baseline (generated)", ""]
    out += [f"- {k}: {v}" for k, v in (meta or {}).items()]
    out += ["", "Outcomes per cell: feasible / infeasible / bad_format / no_json / error (see "
            "`opsgym.baselines.llm`). `truncated`: replies cut off at `max_tokens`. Gap is in % of the "
            "proven optimum, over feasible answers only; reward is over all seeds (every non-feasible "
            "outcome scores 0). Mean ± 95% CI (Student t). `- random` and `- greedy` are paired reward "
            "differences against the committed baselines on the same seeds.", "",
            "| family | difficulty | n | feasible | infeasible | bad_format | no_json | error | truncated "
            "| optimal | gap % (feasible) | reward | random reward | greedy reward | LLM - random | LLM - greedy |",
            "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    mismatches = 0
    for fam, diff in order:
        g = cells[(fam, diff)]
        n = len(g)
        cnt = {o: sum(1 for r in g if r["outcome"] == o) for o in OUTCOMES}
        trunc = sum(int(r["truncated"] or 0) for r in g)
        opt = sum(int(r["optimal"] or 0) for r in g)
        gm, gci = mean_ci([float(r["gap"]) for r in g if r["outcome"] == "feasible"])
        rew = {int(r["seed"]): float(r["reward"]) for r in g}
        rm, rci = mean_ci(list(rew.values()))
        cols = []
        for pol in ("random", "greedy"):
            b = base.get((fam, diff, pol), {})
            seeds = sorted(set(b) & set(rew))
            bm, bci = mean_ci([b[s] for s in seeds])
            dm, dci = mean_ci([rew[s] - b[s] for s in seeds])
            cols.append((fmt(bm, bci), fmt(dm, dci)))
        for r in g:
            ref = base_ref.get((fam, diff, int(r["seed"])))
            if ref is not None and str(r["reference_objective"]) != ref:
                mismatches += 1
        out.append(
            f"| {fam} | {diff} | {n} | {cnt['feasible']} | {cnt['infeasible']} | {cnt['bad_format']} "
            f"| {cnt['no_json']} | {cnt['error']} | {trunc} | {opt} | {fmt(gm, gci, pct=True)} | {fmt(rm, rci)} "
            f"| {cols[0][0]} | {cols[1][0]} | {cols[0][1]} | {cols[1][1]} |")
    all_rows = [r for g in cells.values() for r in g]
    tot = {o: sum(1 for r in all_rows if r["outcome"] == o) for o in OUTCOMES}
    out += ["", f"Totals over {len(all_rows)} tasks: " + ", ".join(f"{o} {tot[o]}" for o in OUTCOMES)
            + f"; truncated {sum(int(r['truncated'] or 0) for r in all_rows)}.",
            f"Reference objectives that differ from the committed baseline CSV: {mismatches}."]
    return "\n".join(out) + "\n"


# --------------------------------------------------------------------------- runner
def _read_csv(path: Path) -> List[Dict[str, str]]:
    if not path.exists():
        return []
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def _git_commit() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=HERE.parent, capture_output=True,
                              text=True, check=True).stdout.strip()
    except Exception:
        return "unknown"


def _cell_key(family: str, difficulty: str, seed: Any) -> Tuple[str, str, int]:
    return (family, difficulty, int(seed))


def run(
    base_url: str,
    model: str,
    label: str,
    families: Sequence[str],
    difficulties: Sequence[str],
    seeds: Sequence[int],
    out_dir: Path,
    api_key: Optional[str] = None,
    template: str = DEFAULT_TEMPLATE,
    max_tokens: int = 512,
    request_seed: Optional[int] = 0,
    timeout: float = 900.0,
    time_limit: float = 60.0,
    log=print,
) -> List[Dict[str, Any]]:
    """Evaluate every (family, difficulty, seed), appending to ``<label>.csv`` and
    ``<label>.jsonl`` in ``out_dir`` as it goes, and return all rows."""
    out_dir.mkdir(parents=True, exist_ok=True)
    kinds = {is_roles_family(f) for f in families}
    if len(kinds) > 1:
        raise ValueError("roles and non-roles families cannot be mixed in one run")
    is_roles = kinds == {True}
    fields = ROLES_FIELDS if is_roles else FIELDS
    csv_path, jsonl_path = out_dir / f"{label}.csv", out_dir / f"{label}.jsonl"
    old_rows = [r for r in _read_csv(csv_path) if r["outcome"] != "error"]
    done = {_cell_key(r["family"], r["difficulty"], r["seed"]) for r in old_rows}
    old_raw = []
    if jsonl_path.exists():
        for line in jsonl_path.read_text().splitlines():
            rec = json.loads(line)
            if _cell_key(rec["family"], rec["difficulty"], rec["seed"]) in done:
                old_raw.append(line)
    # Rewrite both files without the failed rows, then append.
    with csv_path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(old_rows)
    jsonl_path.write_text("".join(line + "\n" for line in old_raw))
    rows: List[Dict[str, Any]] = list(old_rows)
    todo = [(f, d, s) for f in families for d in difficulties for s in seeds if (f, d, s) not in done]
    log(f"{len(done)} tasks already done, {len(todo)} to run")
    t_start = time.time()
    for i, (fam, diff, seed) in enumerate(todo, 1):
        task = make_task(fam, seed, diff, time_limit)
        messages = build_messages(task, template)
        t0 = time.time()
        reply = chat_completion(base_url, model, messages, api_key=api_key, max_tokens=max_tokens,
                                seed=request_seed, timeout=timeout)
        dt = time.time() - t0
        scorer = roles_score_row if is_roles else score_row
        row = scorer(task, reply, model=label, template=template, seconds=dt)
        rows.append(row)
        with csv_path.open("a", newline="") as f:
            csv.DictWriter(f, fieldnames=fields).writerow(row)
        with jsonl_path.open("a") as f:
            f.write(json.dumps({"family": fam, "difficulty": diff, "seed": seed, "id": task.id,
                                "template": template, "finish_reason": reply["finish_reason"],
                                "error": reply["error"], "reply": reply["text"]}) + "\n")
        eta = (time.time() - t_start) / i * (len(todo) - i)
        log(f"[{i}/{len(todo)}] {task.id}: {row['outcome']} reward={row['reward']} "
            f"tokens={row['completion_tokens']} {dt:.0f}s (eta {eta / 60:.0f} min)")
    return rows


def rescore(out_dir: Path, label: str, time_limit: float = 60.0) -> List[Dict[str, Any]]:
    """Re-score every stored reply in ``<label>.jsonl`` with the current verifier and
    classification, keeping the recorded token counts, finish reasons and timings.
    No model is called. Rewrites ``<label>.csv`` and returns its rows."""
    csv_path, jsonl_path = out_dir / f"{label}.csv", out_dir / f"{label}.jsonl"
    old = {_cell_key(r["family"], r["difficulty"], r["seed"]): r for r in _read_csv(csv_path)}
    rows = []
    fields = FIELDS
    for line in jsonl_path.read_text().splitlines():
        rec = json.loads(line)
        key = _cell_key(rec["family"], rec["difficulty"], rec["seed"])
        prev = old[key]
        task = make_task(rec["family"], int(rec["seed"]), rec["difficulty"], time_limit)
        reply = {"text": rec["reply"], "finish_reason": rec["finish_reason"], "error": rec["error"],
                 "prompt_tokens": prev["prompt_tokens"] or None, "completion_tokens": prev["completion_tokens"] or None}
        if is_roles_family(rec["family"]):
            fields = ROLES_FIELDS
            row = roles_score_row(task, reply, model=prev["model"], template=rec["template"])
        else:
            row = score_row(task, reply, model=prev["model"], template=rec["template"])
        row["seconds"] = prev["seconds"]
        rows.append(row)
    with csv_path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    return rows


def _env(*names: str) -> Optional[str]:
    for n in names:
        v = os.environ.get(n)
        if v:
            return v
    return None


def main(argv: Optional[List[str]] = None) -> int:
    p = argparse.ArgumentParser(prog="python -m opsgym.baselines.llm", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--base-url", default=_env("OPSGYM_LLM_BASE_URL", "OPENAI_BASE_URL"),
                   help="OpenAI-compatible base URL, e.g. http://127.0.0.1:8080/v1")
    p.add_argument("--model", default=_env("OPSGYM_LLM_MODEL"), help="model name sent to the endpoint")
    p.add_argument("--api-key", default=_env("OPSGYM_LLM_API_KEY", "OPENAI_API_KEY"))
    p.add_argument("--label", help="name of the output files (default: the model name)")
    p.add_argument("--families", default="all",
                   help="comma-separated, 'all' (every main family) or 'roles' (roles_jobshop,roles_roster)")
    p.add_argument("--split", default="test", choices=("test", "dev", "train"),
                   help="seed range (the roles test split is sealed; see docs/roles.md#sealed-evaluation)")
    p.add_argument("--difficulties", default=",".join(DIFFICULTIES))
    p.add_argument("--seeds", type=int, default=30, help="the first N seeds of --split")
    p.add_argument("--template", default=DEFAULT_TEMPLATE, choices=sorted(TEMPLATES))
    p.add_argument("--max-tokens", type=int, default=512)
    p.add_argument("--request-seed", type=int, default=0, help="sampling seed sent with each request; -1 to omit")
    p.add_argument("--timeout", type=float, default=900.0, help="seconds per request")
    p.add_argument("--time-limit", type=float, default=60.0, help="wall-clock limit per reference solve (s)")
    p.add_argument("--out-dir", default=str(REPO / "benchmarks" / "results" / "llm"))
    p.add_argument("--baseline-csv", default=str(REPO / "benchmarks" / "results" / "baselines_v0.csv"),
                   help="committed random/greedy rows for paired comparisons")
    p.add_argument("--note", action="append", default=[], metavar="KEY=VALUE",
                   help="extra metadata for the summary, e.g. --note 'runtime=llama.cpp b13171'")
    p.add_argument("--summary-only", action="store_true", help="rebuild the summary from the CSV, run nothing")
    p.add_argument("--rescore", action="store_true",
                   help="re-score the stored replies (JSONL) and rebuild the CSV and summary; calls no model")
    a = p.parse_args(argv)

    label = a.label or a.model
    if not label:
        p.error("give --label or --model")
    if a.families == "all":
        families = list(FAMILIES)
    elif a.families == "roles":
        families = [ROLES_PREFIX + f for f in roles.ROLE_FAMILIES]
    else:
        families = a.families.split(",")
    difficulties = a.difficulties.split(",")
    for f in families:
        if is_roles_family(f):
            roles.get_role_family(f[len(ROLES_PREFIX):])
        else:
            get_family(f)
    seeds = list(opsgym.split_seeds(a.split, a.seeds))
    out_dir = Path(a.out_dir)
    meta_path = out_dir / f"{label}.meta.json"
    if a.summary_only or a.rescore:
        rows: List[Dict[str, Any]] = (rescore(out_dir, label, a.time_limit) if a.rescore
                                      else _read_csv(out_dir / f"{label}.csv"))
        meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}
    else:
        if not a.base_url or not a.model:
            p.error("give --base-url and --model (or OPSGYM_LLM_BASE_URL and OPSGYM_LLM_MODEL)")
        import ortools

        meta = {
            "model": a.model,
            "template": f"{a.template} (sha256 {template_sha256(a.template)}, text in src/opsgym/baselines/llm.py)",
            "decoding": f"temperature 0, top_p 1, max_tokens {a.max_tokens}, "
                        f"seed {a.request_seed if a.request_seed >= 0 else 'not sent'}",
            "tasks": f"families {','.join(families)}; difficulties {','.join(difficulties)}; "
                     f"{a.split}-split seeds {seeds[0]}..{seeds[-1]}",
            "opsgym": f"{opsgym.__version__} (commit {_git_commit()})",
            "python": platform.python_version(),
            "ortools": ortools.__version__,
            "reference": f"CP-SAT / exact DP, {a.time_limit:g} s limit, "
                         f"{os.environ.get('OPSGYM_SOLVER_WORKERS', '1')} CP-SAT worker",
        }
        for note in a.note:
            k, _, v = note.partition("=")
            meta[k.strip()] = v.strip()
        out_dir.mkdir(parents=True, exist_ok=True)
        t0 = time.time()
        rows = run(a.base_url, a.model, label, families, difficulties, seeds, out_dir,
                   api_key=a.api_key, template=a.template, max_tokens=a.max_tokens,
                   request_seed=None if a.request_seed < 0 else a.request_seed, timeout=a.timeout,
                   time_limit=a.time_limit)
        meta["wall time (this invocation)"] = f"{time.time() - t0:.0f} s"
        meta_path.write_text(json.dumps(meta, indent=2) + "\n")
    rows = [r for r in rows if r["family"] in families and r["difficulty"] in difficulties]
    base_path = Path(a.baseline_csv)
    baseline_rows = _read_csv(base_path) if base_path.exists() else []
    if families and is_roles_family(families[0]):
        (out_dir / f"{label}.md").write_text(roles_summarise(rows, meta))
    else:
        (out_dir / f"{label}.md").write_text(summarise(rows, baseline_rows, meta))
    print(f"wrote {len(rows)} rows and the summary to {out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
