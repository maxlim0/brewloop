"""The brew journal: one JSONL file, one record per line, appended in order (docs/journal.md).

Record types: `lot`, `water` (merged by id: a later record with the same id updates fields),
`brew`, `recipe` (the recipe for the next brew of a lot and method; the last one is current),
`note` (a finding about a lot and method), `grinder` (a grinder moved without a brew).
The current state is what reading the file to the end gives.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT = Path("data/journal.jsonl")
METHODS = {"v60", "espresso", "dzezva", "mokka", "other"}
GRINDERS = {"comandante", "j-ultra"}
TASTE = {"acidity", "bitterness", "sweetness", "body", "score"}
REQUIRED = {
    "lot": ("id", "name"),
    "water": ("id", "name"),
    "brew": ("id", "date", "lot", "method"),
    "recipe": ("date", "lot", "method", "text"),
    "note": ("lot", "method", "text"),
    "grinder": ("date", "grinder", "grind"),
}
DATE = re.compile(r"\d{4}-\d{2}-\d{2}$")
TIME = re.compile(r"([01]\d|2[0-3]):[0-5]\d$")


def load(path: Path = DEFAULT) -> list[dict]:
    """Every record, in file order; a line that is not JSON raises ValueError with its number."""
    out = []
    for n, line in enumerate(path.read_text().splitlines(), 1):
        if not line.strip():
            continue
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError as e:
            raise ValueError(f"{path}:{n}: not JSON: {e}") from None
    return out


def check(records: list[dict], root: Path | None = None) -> list[str]:
    """Problems found, as text; empty if the journal is consistent. root: repo root for recording paths."""
    errs = []
    lots = {r.get("id") for r in records if r.get("type") == "lot"}
    waters = {r.get("id") for r in records if r.get("type") == "water"}
    brews: set[str] = set()
    for n, r in enumerate(records, 1):
        t = r.get("type")
        where = f"record {n} ({t} {r.get('id') or r.get('date') or ''})".rstrip()
        if t not in REQUIRED:
            errs.append(f"{where}: unknown type")
            continue
        for k in REQUIRED[t]:
            if r.get(k) in (None, ""):
                errs.append(f"{where}: no {k}")
        if r.get("date") is not None and not DATE.match(str(r["date"])):
            errs.append(f"{where}: date must be YYYY-MM-DD")
        if r.get("time") is not None and not TIME.match(str(r["time"])):
            errs.append(f"{where}: time must be HH:MM")
        if t in ("brew", "recipe", "note"):
            if r.get("lot") not in lots:
                errs.append(f"{where}: unknown lot {r.get('lot')!r}")
            if r.get("method") not in METHODS:
                errs.append(f"{where}: unknown method {r.get('method')!r}")
        if t in ("brew", "grinder") or (t == "recipe" and "params" in r):
            g = r.get("grinder") if t != "recipe" else r["params"].get("grinder")
            if g is not None and g not in GRINDERS:
                errs.append(f"{where}: unknown grinder {g!r}")
        w = r.get("water") if t == "brew" else (r.get("params") or {}).get("water") if t == "recipe" else None
        if w is not None and w not in waters:
            errs.append(f"{where}: unknown water {w!r}")
        if t == "brew":
            if r["id"] in brews:
                errs.append(f"{where}: duplicate brew id")
            brews.add(r["id"])
            for k, v in (r.get("taste") or {}).items():
                if k not in TASTE:
                    errs.append(f"{where}: unknown taste field {k!r}")
                elif not (isinstance(v, (int, float)) and 0 <= v <= 10):
                    errs.append(f"{where}: taste {k} must be 0-10")
            if root and r.get("recording") and not (root / r["recording"]).is_file():
                errs.append(f"{where}: recording not found: {r['recording']}")
            elif r.get("recording") and not r.get("time"):
                errs.append(f"{where}: time missing (HH:MM, the recording's start)")
        if t == "recipe" and r.get("after") is not None and r["after"] not in brews:
            errs.append(f"{where}: after {r['after']!r} is not an earlier brew")
        if t == "note" and any(b not in brews for b in r.get("brews", [])):
            errs.append(f"{where}: a brew in brews is not an earlier brew")
    return errs


@dataclass
class State:
    lots: dict[str, dict] = field(default_factory=dict)
    waters: dict[str, dict] = field(default_factory=dict)
    brews: list[dict] = field(default_factory=list)
    recipes: dict[tuple[str, str], list[dict]] = field(default_factory=dict)  # (lot, method) -> in order
    notes: dict[tuple[str, str], list[dict]] = field(default_factory=dict)
    grinders: dict[str, dict] = field(default_factory=dict)  # grinder -> {grind, date, lot, method}

    def recipe(self, lot: str, method: str) -> dict | None:
        """The current recipe: the last one written for this lot and method."""
        rs = self.recipes.get((lot, method))
        return rs[-1] if rs else None

    def brews_of(self, lot: str, method: str | None = None) -> list[dict]:
        return [b for b in self.brews if b["lot"] == lot and (method is None or b["method"] == method)]

    def methods_of(self, lot: str) -> list[str]:
        seen = [m for (l, m) in self.recipes if l == lot] + [b["method"] for b in self.brews_of(lot)]
        order = ["v60", "espresso", "dzezva", "mokka", "other"]
        return sorted(set(seen), key=order.index)


def _move(s: State, grinder: str, pos: dict) -> None:
    """A grinder's position: the latest by date; on the same date, the later line."""
    old = s.grinders.get(grinder)
    if old is None or (pos.get("date") or "") >= (old.get("date") or ""):
        s.grinders[grinder] = pos


def state(records: list[dict]) -> State:
    s = State()
    for r in records:
        t = r.get("type")
        if t in ("lot", "water"):
            box = s.lots if t == "lot" else s.waters
            box.setdefault(r["id"], {}).update({k: v for k, v in r.items() if k != "type"})
        elif t == "brew":
            s.brews.append(r)
            if r.get("grinder") and r.get("grind") is not None:
                _move(s, r["grinder"], {"grind": r["grind"], "date": r["date"], "lot": r["lot"], "method": r["method"]})
        elif t == "recipe":
            s.recipes.setdefault((r["lot"], r["method"]), []).append(r)
        elif t == "note":
            s.notes.setdefault((r["lot"], r["method"]), []).append(r)
        elif t == "grinder":
            _move(s, r["grinder"], {k: r.get(k) for k in ("grind", "date", "lot", "method")})
    for lot in s.lots.values():
        lot.setdefault("in_stock", True)
    for w in s.waters.values():
        w.setdefault("in_stock", True)
    return s
