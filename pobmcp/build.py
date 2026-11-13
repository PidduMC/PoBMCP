"""Lettura, creazione e modifica dell'XML delle build di Path of Building."""
from __future__ import annotations

import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape, quoteattr


# ---------------- lettura ----------------
def summary(xml: str, tree=None) -> dict:
    root = ET.fromstring(xml)
    b = root.find("Build")
    out = {"class": b.get("className"), "ascendancy": b.get("ascendClassName"), "level": b.get("level"),
           "bandit": b.get("bandit"), "main_socket_group": b.get("mainSocketGroup")}
    stats = {ps.get("stat"): ps.get("value") for ps in b.findall("PlayerStat")}
    if stats:
        keep = ("CombinedDPS", "TotalDPS", "Life", "EnergyShield", "TotalEHP", "FireResist", "ColdResist",
                "LightningResist", "ChaosResist", "Armour", "Evasion", "BlockChance")
        out["saved_stats"] = {k: stats[k] for k in keep if k in stats}

    t = root.find("Tree")
    specs = []
    if t is not None:
        for i, s in enumerate(t.findall("Spec"), start=1):
            nodes = [int(x) for x in (s.get("nodes") or "").split(",") if x.strip().isdigit()]
            spec = {"index": i, "title": s.get("title"), "tree_version": s.get("treeVersion"),
                    "class_id": s.get("classId"), "ascend_class_id": s.get("ascendClassId"),
                    "node_count": len(nodes), "mastery_effects": s.get("masteryEffects")}
            if tree is not None:
                try:
                    spec.update(tree.describe(nodes))
                except Exception as e:  # versione dell'albero diversa
                    spec["describe_error"] = str(e)
            spec["nodes"] = nodes
            specs.append(spec)
        out["active_spec"] = t.get("activeSpec")
    out["specs"] = specs

    sk = root.find("Skills")
    sets = []
    if sk is not None:
        holders = sk.findall("SkillSet") or [sk]
        for i, ss in enumerate(holders, start=1):
            groups = []
            for g in ss.findall("Skill"):
                groups.append({"label": g.get("label"), "slot": g.get("slot"), "enabled": g.get("enabled"),
                               "gems": [f"{x.get('nameSpec')} {x.get('level')}/{x.get('quality')}"
                                        + ("" if x.get("enabled", "true") == "true" else " (off)")
                                        for x in g.findall("Gem")]})
            sets.append({"index": i, "title": ss.get("title"), "groups": groups})
        out["active_skill_set"] = sk.get("activeSkillSet")
    out["skill_sets"] = sets

    it = root.find("Items")
    if it is not None:
        items = {}
        for x in it.findall("Item"):
            lines = [l.strip() for l in (x.text or "").strip().splitlines() if l.strip()]
            name = " / ".join(lines[1:3]) if lines and lines[0].startswith("Rarity") else " / ".join(lines[:2])
            items[x.get("id")] = name
        out["items"] = items
        out["item_sets"] = [{"id": s.get("id"), "title": s.get("title"),
                             "slots": {sl.get("name"): items.get(sl.get("itemId"), sl.get("itemId"))
                                       for sl in s.findall("Slot") if sl.get("itemId") not in (None, "0")}}
                            for s in it.findall("ItemSet")]
        out["active_item_set"] = it.get("activeItemSet")

    cfg = root.find("Config")
    if cfg is not None:
        out["config"] = {i.get("name"): i.get("boolean") or i.get("number") or i.get("string")
                         for i in cfg.iter("Input")}
    notes = root.find("Notes")
    if notes is not None and notes.text:
        out["notes_preview"] = notes.text.strip()[:600]
    return out


def set_active(xml: str, spec: int | None = None, skill_set: int | None = None,
               item_set: int | None = None, main_group: int | None = None) -> str:
    root = ET.fromstring(xml)
    if spec is not None and root.find("Tree") is not None:
        root.find("Tree").set("activeSpec", str(spec))
    if skill_set is not None and root.find("Skills") is not None:
        ss = root.find("Skills").findall("SkillSet")
        root.find("Skills").set("activeSkillSet", str(ss[skill_set - 1].get("id") if ss else skill_set))
    if item_set is not None and root.find("Items") is not None:
        isets = root.find("Items").findall("ItemSet")
        root.find("Items").set("activeItemSet", str(isets[item_set - 1].get("id") if isets else item_set))
    if main_group is not None:
        root.find("Build").set("mainSocketGroup", str(main_group))
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="unicode")


# ---------------- creazione ----------------
def _gem(g) -> str:
    if isinstance(g, str):
        g = {"name": g}
    return (f'\t\t\t\t<Gem nameSpec={quoteattr(g["name"])} level="{g.get("level", 20)}" '
            f'quality="{g.get("quality", 20)}" qualityId="Default" '
            f'enabled="{"true" if g.get("enabled", True) else "false"}" enableGlobal1="true" '
            f'enableGlobal2="true" count="1"/>\n')


def build_xml(spec: dict) -> str:
    """Crea una build completa da una descrizione JSON. Vedi README per il formato."""
    level = spec.get("level", 90)
    cls, asc = spec["class"], spec.get("ascendancy", "None")
    x = ['<?xml version="1.0" encoding="UTF-8"?>\n<PathOfBuilding>\n',
         f'\t<Build level="{level}" targetVersion="3_0" className={quoteattr(cls)} ascendClassName={quoteattr(asc)} '
         f'mainSocketGroup="{spec.get("main_socket_group", 1)}" viewMode="TREE" bandit={quoteattr(spec.get("bandit", "None"))} '
         'pantheonMajorGod="None" pantheonMinorGod="None"/>\n\t<Import/>\n\t<Calcs/>\n']

    # skills
    ssets = spec.get("skill_sets", [])
    x.append(f'\t<Skills activeSkillSet="{spec.get("active_skill_set", 1)}" sortGemsByDPS="true" '
             'sortGemsByDPSField="CombinedDPS" defaultGemLevel="normalMaximum" defaultGemQuality="0" '
             'showSupportGemTypes="ALL" showAltQualityGems="false">\n')
    for i, ss in enumerate(ssets, start=1):
        x.append(f'\t\t<SkillSet id="{i}" title={quoteattr(ss.get("title", f"Set {i}"))}>\n')
        for g in ss.get("groups", []):
            x.append(f'\t\t\t<Skill label={quoteattr(g.get("label", ""))} slot={quoteattr(g.get("slot", ""))} '
                     f'enabled="{"true" if g.get("enabled", True) else "false"}" mainActiveSkill="1" '
                     f'mainActiveSkillCalcs="1" includeInFullDPS="{"true" if g.get("main") else "false"}">\n')
            x.extend(_gem(gm) for gm in g.get("gems", []))
            x.append("\t\t\t</Skill>\n")
        x.append("\t\t</SkillSet>\n")
    x.append("\t</Skills>\n")

    # tree
    specs = spec.get("tree_specs", [])
    x.append(f'\t<Tree activeSpec="{spec.get("active_spec", 1)}">\n')
    for ts in specs:
        me = ",".join("{%s,%s}" % (k, v) for k, v in sorted((ts.get("masteries") or {}).items()))
        nodes = ",".join(str(n) for n in sorted(set(int(n) for n in ts.get("nodes", []))))
        x.append(f'\t\t<Spec title={quoteattr(ts.get("title", "Albero"))} treeVersion="{ts["tree_version"]}" '
                 f'classId="{ts["class_id"]}" ascendClassId="{ts.get("ascend_class_id", 0)}" '
                 f'secondaryAscendClassId="0" nodes="{nodes}" masteryEffects="{me}">\n\t\t\t<Sockets/>\n\t\t</Spec>\n')
    x.append("\t</Tree>\n")

    if spec.get("notes"):
        x.append(f"\t<Notes>{escape(spec['notes'])}</Notes>\n")

    # items
    items = spec.get("items", [])
    x.append(f'\t<Items activeItemSet="{spec.get("active_item_set", 1)}" useSecondWeaponSet="false">\n')
    for i, it in enumerate(items, start=1):
        x.append(f'\t\t<Item id="{i}">\n{escape(it.strip())}\n\t\t</Item>\n')
    for i, iset in enumerate(spec.get("item_sets", []), start=1):
        x.append(f'\t\t<ItemSet id="{i}" title={quoteattr(iset.get("title", f"Set {i}"))} useSecondWeaponSet="false">\n')
        for slot, idx in iset.get("slots", {}).items():
            x.append(f'\t\t\t<Slot name={quoteattr(slot)} itemId="{idx}"/>\n')
        x.append("\t\t</ItemSet>\n")
    x.append("\t</Items>\n")

    # config
    x.append("\t<Config>\n")
    for k, v in (spec.get("config") or {}).items():
        if isinstance(v, bool):
            x.append(f'\t\t<Input name={quoteattr(k)} boolean="{str(v).lower()}"/>\n')
        elif isinstance(v, (int, float)):
            x.append(f'\t\t<Input name={quoteattr(k)} number="{v}"/>\n')
        else:
            x.append(f'\t\t<Input name={quoteattr(k)} string={quoteattr(str(v))}/>\n')
    x.append("\t</Config>\n</PathOfBuilding>\n")
    xml = "".join(x)
    ET.fromstring(xml.encode("utf-8"))  # valida
    return xml
