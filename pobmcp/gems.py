"""Dati delle gemme letti da Data/Skills/*.lua di PoB: livelli, colori, tipi, armi, compatibilita' dei supporti."""
from __future__ import annotations

import re
from functools import lru_cache

from . import config
from .flavor import Flavor

COLORS = {1: "rosso (Str)", 2: "verde (Dex)", 3: "blu (Int)", 4: "bianco"}
OPS = {"AND", "OR", "NOT"}

_block_re = re.compile(r'^skills\["([^"]+)"\] = \{(.*?)^\}', re.S | re.M)


def _types(body: str, field: str) -> list[str] | None:
    m = re.search(field + r" = \{([^}]*)\}", body)
    if not m:
        return None
    return re.findall(r"SkillType\.(\w+)", m.group(1))


def _skill_types(body: str) -> set[str]:
    m = re.search(r"\n\tskillTypes = \{([^\n]*)\}", body)
    return set(re.findall(r"SkillType\.(\w+)\]", m.group(1))) if m else set()


def _weapon_types(body: str) -> list[str] | None:
    m = re.search(r"\n\tweaponTypes = \{(.*?)\n\t\}", body, re.S)
    return re.findall(r'\["([^"]+)"\]', m.group(1)) if m else None


def type_expr_match(expr: list[str], types: set[str]) -> bool:
    """Valuta le liste di tipi di PoB (notazione polacca inversa con AND/OR/NOT)."""
    if not expr:
        return False
    stack: list[bool] = []
    for tok in expr:
        if tok == "OR":
            b, a = stack.pop(), stack.pop(); stack.append(a or b)
        elif tok == "AND":
            b, a = stack.pop(), stack.pop(); stack.append(a and b)
        elif tok == "NOT":
            stack.append(not stack.pop())
        else:
            stack.append(tok in types)
    return any(stack)


# PoB2 ha i file delle skill divisi per attributo (act_str.lua, sup_dex.lua, ecc.)
# ma il formato interno e' lo stesso: skills["X"] = { ... }
# La regex _block_re funziona anche quando i file sono funzioni che popolano la tabella skills.
_stat_set_label_re = re.compile(r'\[(\d+)\]\s*=\s*\{[^}]*?label\s*=\s*"([^"]+)"')


def _stat_set_labels(body: str) -> list[str] | None:
    """Extract stat set labels from a skill's statSets block."""
    idx = body.find("\n\tstatSets = {")
    if idx < 0:
        return None
    subset = body[idx:]
    labels = []
    for m in _stat_set_label_re.finditer(subset):
        i, label = int(m.group(1)), m.group(2)
        while len(labels) < i:
            labels.append(None)
        labels[i - 1] = label
    return labels if len(labels) > 1 else None


_SKIP_STEMS = {"minion", "spectre"}


class GemDB:
    def __init__(self, flavor: Flavor = Flavor.POB1):
        self.flavor = flavor
        self.by_id: dict[str, dict] = {}
        skills_dir = config.data_root(flavor) / "Data" / "Skills"
        if not skills_dir.is_dir():
            return
        for f in sorted(skills_dir.glob("*.lua")):
            if f.stem in _SKIP_STEMS:
                continue
            src = f.read_text(encoding="utf-8")
            for m in _block_re.finditer(src):
                sid, body = m.group(1), m.group(2)
                nm = re.search(r'\n\tname = "([^"]+)"', body)
                if not nm:
                    continue
                lv = re.search(r"\[1\] = \{[^}]*?levelRequirement = (\d+)", body)
                col = re.search(r"\n\tcolor = (\d)", body)
                self.by_id[sid] = {
                    "id": sid,
                    "name": nm.group(1),
                    "support": "\n\tsupport = true" in body,
                    "hidden": "\n\thidden = true" in body,
                    "file": f.name,
                    "color": COLORS.get(int(col.group(1))) if col else None,
                    "level_requirement": int(lv.group(1)) if lv else None,
                    "skill_types": sorted(_skill_types(body)),
                    "weapon_types": _weapon_types(body),
                    "require_skill_types": _types(body, r"\n\trequireSkillTypes"),
                    "add_skill_types": _types(body, r"\n\taddSkillTypes"),
                    "exclude_skill_types": _types(body, r"\n\texcludeSkillTypes"),
                    "description": (re.search(r'\n\tdescription = "([^"]*)"', body) or [None, None])[1],
                    "stat_sets": _stat_set_labels(body),
                }

    def find(self, name: str) -> dict | None:
        q = name.strip().lower()
        q2 = q[:-8].strip() if q.endswith(" support") else q
        cands = [g for g in self.by_id.values() if not g["hidden"] and g["name"].lower() in (q, q2)]
        if not cands:
            return None
        # preferisci la gemma attiva se il nome non dice "support"
        cands.sort(key=lambda g: (g["support"] != q.endswith(" support"), g["id"].startswith("Vaal")))
        return cands[0]

    def search(self, query: str = "", support: bool | None = None, weapon_type: str | None = None,
               skill_type: str | None = None, limit: int = 60) -> list[dict]:
        q = query.lower()
        out = []
        for g in self.by_id.values():
            if g["hidden"]:
                continue
            if support is not None and g["support"] != support:
                continue
            if q and q not in g["name"].lower() and q not in (g["description"] or "").lower():
                continue
            if skill_type and skill_type not in g["skill_types"]:
                continue
            if weapon_type is not None and not g["support"]:
                if g["weapon_types"] is not None and weapon_type not in g["weapon_types"]:
                    continue
            out.append({k: g[k] for k in ("name", "support", "color", "level_requirement", "weapon_types")})
        return sorted(out, key=lambda g: (g["level_requirement"] or 0, g["name"]))[:limit]

    def check_links(self, active: str, supports: list[str], weapon_type: str = "None") -> dict:
        """weapon_type: "None" = mani nude, oppure "Claw", "One Handed Mace", "Two Handed Axe", "Bow"..."""
        a = self.find(active)
        if not a:
            return {"error": f"gemma attiva '{active}' non trovata"}
        types = set(a["skill_types"])
        for s in supports:  # i supporti possono aggiungere tipi (es. Totem)
            g = self.find(s if s.lower().endswith("support") else s + " support") or self.find(s)
            if g and g["support"] and g["add_skill_types"]:
                types |= set(g["add_skill_types"])
        res = {"active": a["name"], "weapon_type": weapon_type, "problems": [], "ok": []}
        if a["weapon_types"] is not None and weapon_type not in a["weapon_types"]:
            res["problems"].append(f"{a['name']} non e' usabile con '{weapon_type}'. Armi valide: {a['weapon_types']}")
        for s in supports:
            g = self.find(s if s.lower().endswith("support") else s + " support") or self.find(s)
            if not g or not g["support"]:
                res["problems"].append(f"supporto '{s}' non trovato")
                continue
            why = []
            if g["require_skill_types"] and not type_expr_match(g["require_skill_types"], types):
                why.append(f"richiede uno tra {[t for t in g['require_skill_types'] if t not in OPS]}")
            if g["exclude_skill_types"] and type_expr_match(g["exclude_skill_types"], types):
                why.append(f"esclude {[t for t in g['exclude_skill_types'] if t not in OPS]}")
            if g["weapon_types"] is not None and weapon_type not in g["weapon_types"]:
                why.append(f"funziona solo con {g['weapon_types']} (DISABILITA tutto il gruppo)")
            (res["problems"] if why else res["ok"]).append(f"{g['name']}: " + ("; ".join(why) if why else "compatibile"))
        res["colors"] = {a["name"]: a["color"], **{(self.find(s + ' support') or self.find(s) or {}).get('name', s):
                                                     (self.find(s + ' support') or self.find(s) or {}).get('color') for s in supports}}
        return res


@lru_cache(maxsize=2)
def get_gems(flavor: Flavor = Flavor.POB1) -> GemDB:
    return GemDB(flavor)
