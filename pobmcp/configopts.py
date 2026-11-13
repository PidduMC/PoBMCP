"""Opzioni della scheda Configuration di PoB, lette da Modules/ConfigOptions.lua."""
from __future__ import annotations

import re
from functools import lru_cache

from . import config

_opt_re = re.compile(r'\{ var = "([^"]+)",(.*?)$', re.M)


@lru_cache(maxsize=1)
def load() -> list[dict]:
    root = config.data_root()
    f = root / "Modules" / "ConfigOptions.lua"
    if not f.is_file():
        f = config.POB_INSTALL / "Modules" / "ConfigOptions.lua"
    src = f.read_text(encoding="utf-8")
    out = []
    for m in _opt_re.finditer(src):
        var, rest = m.groups()
        t = re.search(r'type = "([^"]+)"', rest)
        typ = t.group(1) if t else None
        lab = re.search(r'label = "([^"]*)"', rest)
        tip = re.search(r'tooltip = "([^"]*)"', rest)
        vals = re.findall(r'\{val\s*=\s*"?([^",}]+)"?,\s*label\s*=\s*"([^"]*)"\}', rest)
        o = {"var": var, "type": typ, "label": re.sub(r"\^x?[0-9A-Fa-f]{1,6}", "", lab.group(1)) if lab else None}
        if tip:
            o["tooltip"] = tip.group(1)[:200]
        if vals:
            o["values"] = [{"val": v, "label": l} for v, l in vals]
        out.append(o)
    return out


def search(query: str, limit: int = 30) -> list[dict]:
    q = query.lower()
    def score(o):
        if q in o["var"].lower(): return 0
        if q in (o["label"] or "").lower(): return 1
        if q in (o.get("tooltip") or "").lower(): return 2
        return None
    res = [(score(o), i, o) for i, o in enumerate(load()) if score(o) is not None]
    return [o for _, _, o in sorted(res, key=lambda x: (x[0], x[1]))][:limit]
