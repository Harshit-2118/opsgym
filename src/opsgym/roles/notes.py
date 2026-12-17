"""The note history: commitments, retired rules and noise, rendered as text.

Every note has an id (``N1``, ``N2``, ... in date order), a date, an author (the
stakeholder) and a body. Phrasing bank ``A`` is used for every public setting.
Bank ``B`` (different sentence shapes and date format) and the ``early`` history
period are used only by the sealed ``heldout`` setting.

Bank A::

    N2 [2024-03-11] Occupational health: Ana must not be rostered on night shifts (N). Why: medical restriction ...
    N5 [2025-07-02] Duty manager: N2 is retired as of 2025-07-02 and no longer applies. Why: ...

Bank B::

    (ref N2) 11 March 2024, from occupational health -- please never put Ana on a night (N) shift; reason: ...
    (ref N5) 2 July 2025, from the duty manager -- note N2 is withdrawn and should be ignored; reason: ...

:func:`read_bank_a` is the rule-based reader that the text-reading baselines
use. It knows bank A only.
"""

from __future__ import annotations

import datetime as _dt
import random
import re
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

PERIODS: Dict[str, Tuple[_dt.date, _dt.date]] = {
    "main": (_dt.date(2023, 1, 2), _dt.date(2026, 10, 30)),
    "early": (_dt.date(2019, 1, 2), _dt.date(2021, 12, 30)),
}
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December")

RETIREMENTS: Sequence[Tuple[str, str]] = (
    ("Duty manager", "the arrangement behind it has ended"),
    ("Site manager", "superseded by the new site agreement"),
    ("HR", "the agreement it implemented has expired"),
    ("Operations lead", "the requirement was withdrawn after review"),
)


def fmt_date(d: _dt.date, bank: str) -> str:
    return d.isoformat() if bank == "A" else f"{d.day} {MONTHS[d.month - 1]} {d.year}"


def draw_dates(rng: random.Random, n: int, period: str) -> List[_dt.date]:
    lo, hi = PERIODS[period]
    span = (hi - lo).days
    picks: List[int] = []
    while len(picks) < n:
        x = rng.randrange(span)
        if x not in picks:
            picks.append(x)
    return [lo + _dt.timedelta(days=x) for x in sorted(picks)]


def assemble(
    rng: random.Random,
    live: List[Dict[str, Any]],
    decoys: List[Dict[str, Any]],
    infos: List[Tuple[str, str]],
    p: Dict[str, Any],
    statement: Callable[[Dict[str, Any], str], str],
) -> List[str]:
    """Order the notes in time, assign ids and dates, render them, and write the
    ids (and, for decoys, ``retired_by`` / ``retired_on``) into the constraint dicts."""
    bank, period, separate = p["bank"], p["period"], p["separate_retirement"]
    events: List[Dict[str, Any]] = [{"type": "rule", "cons": c} for c in live]
    for c in decoys:
        events.append({"type": "rule", "cons": c})
        if separate:
            events.append({"type": "retire", "cons": c})
    events += [{"type": "info", "author": a, "text": t} for a, t in infos]
    rng.shuffle(events)
    # A retirement must come after the rule it retires.
    for i in range(len(events)):
        if events[i]["type"] == "retire":
            j = next(k for k, e in enumerate(events) if e["type"] == "rule" and e["cons"] is events[i]["cons"])
            if j > i:
                events[i], events[j] = events[j], events[i]
    dates = draw_dates(rng, len(events), period)
    for k, (ev, d) in enumerate(zip(events, dates)):
        ev["id"], ev["date"] = f"N{k + 1}", d
        if ev["type"] == "rule":
            ev["cons"]["id"] = ev["id"]
    for c in decoys:
        author, why = RETIREMENTS[rng.randrange(len(RETIREMENTS))]
        c["retire_author"], c["retire_why"] = author, why
    lines = []
    for ev in events:
        nid, date = ev["id"], fmt_date(ev["date"], bank)
        if ev["type"] == "info":
            lines.append(_line(bank, nid, date, ev["author"], ev["text"]))
        elif ev["type"] == "retire":
            c = ev["cons"]
            c["retired_by"], c["retired_on"] = nid, ev["date"].isoformat()
            if bank == "A":
                body = f"{c['id']} is retired as of {date} and no longer applies. Why: {c['retire_why']}."
            else:
                body = f"note {c['id']} is withdrawn and should be ignored; reason: {c['retire_why']}."
            lines.append(_line(bank, nid, date, c["retire_author"], body))
        else:
            c = ev["cons"]
            if bank == "A":
                body = f"{statement(c, 'A')} Why: {c['why']}."
            else:
                body = f"{statement(c, 'B')}; reason: {c['why']}."
            if any(c is d for d in decoys) and not separate:
                later = ev["date"] + _dt.timedelta(days=30 + rng.randrange(400))
                c["retired_by"], c["retired_on"] = nid, later.isoformat()
                if bank == "A":
                    body += f" Retired on {fmt_date(later, 'A')} by {c['retire_author']}: {c['retire_why']}."
                else:
                    body += f" [Withdrawn {fmt_date(later, 'B')}: {c['retire_why']}.]"
            lines.append(_line(bank, nid, date, c["stakeholder"], body))
    return lines


def _line(bank: str, nid: str, date: str, author: str, body: str) -> str:
    if bank == "A":
        return f"{nid} [{date}] {author}: {body}"
    who = author[0].lower() + author[1:] if not author.isupper() and not author[:2].isupper() else author
    return f"(ref {nid}) {date}, from {who} -- {body}"


# --------------------------------------------------------------------------- reader (bank A)
_HEADER = re.compile(r"^(N\d+) \[(\d{4}-\d{2}-\d{2})\] ([^:]+): (.*)$")
_RETIRE = re.compile(r"^(N\d+) is retired as of \d{4}-\d{2}-\d{2} and no longer applies\.")
_INLINE = re.compile(r" Retired on \d{4}-\d{2}-\d{2} by [^:]+: .*$")


def read_bank_a(
    notes: Sequence[str], parse_statement: Callable[[str], Optional[Dict[str, Any]]]
) -> List[Dict[str, Any]]:
    """Commitments in force according to bank-A notes: every statement that
    ``parse_statement`` recognises, minus those retired by any note."""
    rules: Dict[str, Dict[str, Any]] = {}
    retired = set()
    for line in notes:
        m = _HEADER.match(line)
        if not m:
            continue
        nid, _date, _author, body = m.groups()
        r = _RETIRE.match(body)
        if r:
            retired.add(r.group(1))
            continue
        inline = _INLINE.search(body)
        if inline:
            retired.add(nid)
            body = body[: inline.start()]
        stmt = body.split(" Why: ")[0].strip()
        cons = parse_statement(stmt)
        if cons is not None:
            cons["id"] = nid
            rules[nid] = cons
    return [c for nid, c in rules.items() if nid not in retired]


def same_constraint(a: Dict[str, Any], b: Dict[str, Any]) -> bool:
    return a["kind"] == b["kind"] and a["args"] == b["args"]
