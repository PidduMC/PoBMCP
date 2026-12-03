"""Lettura, creazione e modifica dell'XML delle build di Path of Building (PoE 1 e PoE 2)."""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape, quoteattr

from .flavor import Flavor, detect_xml
from .gems import get_gems

def _stat_set_label(flavor: Flavor, granted_effect: str, index: int) -> str | None:
    """Look up the label of a stat set by grantedEffect id and 1-based index."""
    try:
        g = get_gems(flavor).by_id.get(granted_effect)
        if g and g.get("stat_sets") and 1 <= index <= len(g["stat_sets"]):
            return g["stat_sets"][index - 1]
    except Exception:
        pass
    return None


# Tag radice per flavor
_ROOT_TAG = {Flavor.POB1: "PathOfBuilding", Flavor.POB2: "PathOfBuilding2"}
# targetVersion di default per la creazione
_DEFAULT_TARGET = {Flavor.POB1: "3_0", Flavor.POB2: "0_1"}


# ---------------- lettura ----------------
def summary(xml: str, tree=None) -> dict:
    root = ET.fromstring(xml)
    flavor = Flavor.POB2 if root.tag == "PathOfBuilding2" else Flavor.POB1
    b = root.find("Build")
    out = {"flavor": flavor.value,
           "class": b.get("className"), "ascendancy": b.get("ascendClassName"), "level": b.get("level"),
           "main_socket_group": b.get("mainSocketGroup")}
    if flavor == Flavor.POB1:
        out["bandit"] = b.get("bandit")
    stats = {ps.get("stat"): ps.get("value") for ps in b.findall("PlayerStat")}
    if stats:
        keep = ("CombinedDPS", "TotalDPS", "Life", "EnergyShield", "TotalEHP", "FireResist", "ColdResist",
                "LightningResist", "ChaosResist", "Armour", "Evasion", "BlockChance",
                "Ward", "Spirit")
        out["saved_stats"] = {k: stats[k] for k in keep if k in stats}

    t = root.find("Tree")
    specs = []
    if t is not None:
        for i, s in enumerate(t.findall("Spec"), start=1):
            nodes = [int(x) for x in (s.get("nodes") or "").split(",") if x.strip().isdigit()]
            spec = {"position": i, "title": s.get("title"), "tree_version": s.get("treeVersion"),
                    "class_id": s.get("classId"), "ascend_class_id": s.get("ascendClassId"),
                    "node_count": len(nodes), "mastery_effects": s.get("masteryEffects")}
            if tree is not None:
                try:
                    spec.update(tree.describe(nodes))
                except Exception as e:
                    spec["describe_error"] = str(e)
            # PoE 2 attribute overrides
            overrides = s.find("Overrides")
            if overrides is not None:
                ao = overrides.find("AttributeOverride")
                if ao is not None:
                    str_nodes = {int(x) for x in (ao.get("strNodes") or "").split(",") if x.strip().isdigit()}
                    dex_nodes = {int(x) for x in (ao.get("dexNodes") or "").split(",") if x.strip().isdigit()}
                    int_nodes = {int(x) for x in (ao.get("intNodes") or "").split(",") if x.strip().isdigit()}
                    attr_all = str_nodes | dex_nodes | int_nodes
                    # count attribute nodes in allocated that have no override
                    if tree is not None:
                        try:
                            alloc_attr = set(nodes) & tree.attribute_nodes()
                            unassigned = len(alloc_attr - attr_all)
                        except Exception:
                            unassigned = 0
                    else:
                        unassigned = 0
                    spec["attributes"] = {"str": len(str_nodes), "dex": len(dex_nodes),
                                          "int": len(int_nodes), "unassigned": unassigned}
            elif tree is not None and flavor == Flavor.POB2:
                try:
                    alloc_attr = set(nodes) & tree.attribute_nodes()
                    if alloc_attr:
                        spec["attributes"] = {"str": 0, "dex": 0, "int": 0, "unassigned": len(alloc_attr)}
                except Exception:
                    pass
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
                gem_strs = []
                for x in g.findall("Gem"):
                    s = f"{x.get('nameSpec')} {x.get('level')}/{x.get('quality')}"
                    if x.get("enabled", "true") != "true":
                        s += " (off)"
                    # stat set info from child elements
                    ssi = x.find("StatSetIndex")
                    if ssi is not None:
                        idx = ssi.get("index", "1")
                        if idx != "1":
                            ge = ssi.get("grantedEffect", "")
                            label = _stat_set_label(flavor, ge, int(idx))
                            s += f" [stat set {idx}" + (f": {label}]" if label else "]")
                    gem_strs.append(s)
                groups.append({"label": g.get("label"), "slot": g.get("slot"), "enabled": g.get("enabled"),
                               "gems": gem_strs})
            sets.append({"id": ss.get("id", str(i)), "position": i, "title": ss.get("title"), "groups": groups})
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
    """spec = posizione 1-based dell'albero (gli alberi non hanno id);
    skill_set / item_set = id salvati da PoB (vedi build_summary); main_group = posizione del gruppo nello skill set."""
    root = ET.fromstring(xml)
    if spec is not None and root.find("Tree") is not None:
        n = len(root.find("Tree").findall("Spec"))
        if not 1 <= spec <= n:
            raise ValueError(f"spec {spec} non valido: la build ha {n} alberi")
        root.find("Tree").set("activeSpec", str(spec))
    if skill_set is not None and root.find("Skills") is not None:
        ids = [x.get("id") for x in root.find("Skills").findall("SkillSet")]
        if ids and str(skill_set) not in ids:
            raise ValueError(f"skill_set id {skill_set} inesistente. Id disponibili: {ids}")
        root.find("Skills").set("activeSkillSet", str(skill_set))
    if item_set is not None and root.find("Items") is not None:
        ids = [x.get("id") for x in root.find("Items").findall("ItemSet")]
        if ids and str(item_set) not in ids:
            raise ValueError(f"item_set id {item_set} inesistente. Id disponibili: {ids}")
        root.find("Items").set("activeItemSet", str(item_set))
    if main_group is not None:
        root.find("Build").set("mainSocketGroup", str(main_group))
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="unicode")


# ---------------- creazione ----------------
def _gem(g, flavor: Flavor = Flavor.POB1, gem_db=None) -> str:
    if isinstance(g, str):
        g = {"name": g}
    level = g.get("level", 20)
    quality = g.get("quality", 20)
    # PoE 2 supports have no level/quality; use 1/0 for a cleaner file
    if flavor == Flavor.POB2 and not g.get("level") and not g.get("quality") and gem_db:
        info = gem_db.find(g["name"])
        if info and info.get("support"):
            level, quality = 1, 0
    s = (f'\t\t\t\t<Gem nameSpec={quoteattr(g["name"])} level="{level}" '
         f'quality="{quality}" qualityId="Default" '
         f'enabled="{"true" if g.get("enabled", True) else "false"}" enableGlobal1="true" '
         f'enableGlobal2="true" count="1"'
         + (f' skillPart="{g["part"]}" skillPartCalcs="{g["part"]}"' if g.get("part") else ""))
    stat_set = g.get("stat_set")
    if stat_set and int(stat_set) != 1:
        # Resolve grantedEffect id from gem name
        ge_id = ""
        if gem_db:
            info = gem_db.find(g["name"])
            if info:
                ge_id = info["id"]
        s += (f'>\n'
              f'\t\t\t\t\t<StatSetIndex grantedEffect="{ge_id}" index="{stat_set}"/>\n'
              f'\t\t\t\t\t<StatSetCalcsIndex grantedEffect="{ge_id}" index="{stat_set}"/>\n'
              f'\t\t\t\t</Gem>\n')
    else:
        s += '/>\n'
    return s


def _attribute_overrides(nodes: set[int], attributes: dict, attr_nodes: set[int]) -> str | None:
    """Build the <Overrides><AttributeOverride .../></Overrides> XML string for PoE 2.
    Returns None if there are no attribute nodes to override."""
    alloc_attr = nodes & attr_nodes
    if not alloc_attr:
        return None
    default = attributes.get("default")  # "str", "dex", or "int"
    explicit = {
        "str": set(attributes.get("str", [])),
        "dex": set(attributes.get("dex", [])),
        "int": set(attributes.get("int", [])),
    }
    # Assign each attribute node
    result: dict[str, list[int]] = {"str": [], "dex": [], "int": []}
    all_explicit = explicit["str"] | explicit["dex"] | explicit["int"]
    for nid in sorted(alloc_attr):
        if nid in explicit["str"]:
            result["str"].append(nid)
        elif nid in explicit["dex"]:
            result["dex"].append(nid)
        elif nid in explicit["int"]:
            result["int"].append(nid)
        elif default:
            result[default].append(nid)
        # else: unassigned (not written)
    if not any(result.values()):
        return None
    # PoB2 expects all three attributes present (even if empty)
    parts = []
    for attr in ("str", "dex", "int"):
        parts.append(f'{attr}Nodes="{",".join(str(n) for n in result[attr])}"')
    return f'\t\t\t<Overrides>\n\t\t\t\t<AttributeOverride {" ".join(parts)}/>\n\t\t\t</Overrides>\n'


def build_xml(spec: dict, tree=None) -> str:
    """Crea una build completa da una descrizione JSON. Vedi README per il formato.
    Il campo "flavor" (pob1/pob2) determina il formato. Default: pob1."""
    flavor = Flavor(spec.get("flavor", "pob1"))
    root_tag = _ROOT_TAG[flavor]
    target_ver = _DEFAULT_TARGET[flavor]
    gem_db = get_gems(flavor)

    level = spec.get("level", 90)
    cls, asc = spec["class"], spec.get("ascendancy", "None")
    x = [f'<?xml version="1.0" encoding="UTF-8"?>\n<{root_tag}>\n']

    # <Build>
    build_attrs = (f'\t<Build level="{level}" targetVersion="{target_ver}" '
                   f'className={quoteattr(cls)} ascendClassName={quoteattr(asc)} '
                   f'mainSocketGroup="{spec.get("main_socket_group", 1)}" viewMode="TREE"')
    if flavor == Flavor.POB1:
        build_attrs += (f' bandit={quoteattr(spec.get("bandit", "None"))} '
                        'pantheonMajorGod="None" pantheonMinorGod="None"')
    x.append(build_attrs + '/>\n\t<Import/>\n\t<Calcs/>\n')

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
            x.extend(_gem(gm, flavor, gem_db) for gm in g.get("gems", []))
            x.append("\t\t\t</Skill>\n")
        x.append("\t\t</SkillSet>\n")
    x.append("\t</Skills>\n")

    # tree
    specs = spec.get("tree_specs", [])
    x.append(f'\t<Tree activeSpec="{spec.get("active_spec", 1)}">\n')
    for ts in specs:
        me = ",".join("{%s,%s}" % (k, v) for k, v in sorted((ts.get("masteries") or {}).items()))
        nodes = ",".join(str(n) for n in sorted(set(int(n) for n in ts.get("nodes", []))))
        spec_attrs = (f'\t\t<Spec title={quoteattr(ts.get("title", "Albero"))} treeVersion="{ts["tree_version"]}" '
                      f'classId="{ts["class_id"]}" ascendClassId="{ts.get("ascend_class_id", 0)}" '
                      f'secondaryAscendClassId="0" nodes="{nodes}" masteryEffects="{me}"')
        x.append(spec_attrs + '>\n\t\t\t<Sockets/>\n')
        # PoE 2 attribute overrides
        if flavor == Flavor.POB2 and ts.get("attributes") and tree is not None:
            node_set = set(int(n) for n in ts.get("nodes", []))
            override_xml = _attribute_overrides(node_set, ts["attributes"], tree.attribute_nodes())
            if override_xml:
                x.append(override_xml)
        x.append('\t\t</Spec>\n')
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
    x.append(f"\t</Config>\n</{root_tag}>\n")
    xml = "".join(x)
    ET.fromstring(xml.encode("utf-8"))  # valida
    return xml


# ---------------- modifiche ----------------
def _active_skillset(root, ss_id=None):
    sk = root.find("Skills")
    sets = sk.findall("SkillSet")
    if not sets:
        return sk
    sid = str(ss_id if ss_id is not None else sk.get("activeSkillSet", sets[0].get("id")))
    for s in sets:
        if s.get("id") == sid:
            return s
    raise ValueError(f"skill_set id {sid} inesistente. Id: {[s.get('id') for s in sets]}")


def _find_group(holder, group):
    groups = holder.findall("Skill")
    if isinstance(group, int) or (isinstance(group, str) and group.isdigit()):
        i = int(group)
        if not 1 <= i <= len(groups):
            raise ValueError(f"gruppo {i} inesistente: ci sono {len(groups)} gruppi")
        return groups[i - 1]
    for g in groups:
        if (g.get("label") or "").lower() == str(group).lower():
            return g
    cands = [g for g in groups if str(group).lower() in (g.get("label") or "").lower()]
    if len(cands) == 1:
        return cands[0]
    raise ValueError(f"gruppo '{group}' non trovato. Gruppi: {[g.get('label') for g in groups]}")


def _gem_el(g, flavor: Flavor = Flavor.POB1, gem_db=None) -> ET.Element:
    if isinstance(g, str):
        g = {"name": g}
    level = g.get("level", 20)
    quality = g.get("quality", 20)
    if flavor == Flavor.POB2 and not g.get("level") and not g.get("quality") and gem_db:
        info = gem_db.find(g["name"])
        if info and info.get("support"):
            level, quality = 1, 0
    attrs = {"nameSpec": g["name"], "level": str(level),
             "quality": str(quality), "qualityId": "Default",
             "enabled": "true" if g.get("enabled", True) else "false",
             "enableGlobal1": "true", "enableGlobal2": "true", "count": "1"}
    if g.get("part"):
        attrs["skillPart"] = attrs["skillPartCalcs"] = str(g["part"])
    el = ET.Element("Gem", attrs)
    stat_set = g.get("stat_set")
    if stat_set and int(stat_set) != 1:
        ge_id = ""
        if gem_db:
            info = gem_db.find(g["name"])
            if info:
                ge_id = info["id"]
        ET.SubElement(el, "StatSetIndex", {"grantedEffect": ge_id, "index": str(stat_set)})
        ET.SubElement(el, "StatSetCalcsIndex", {"grantedEffect": ge_id, "index": str(stat_set)})
    return el


def _spec(root, pos=None):
    t = root.find("Tree")
    specs = t.findall("Spec")
    i = int(pos if pos is not None else t.get("activeSpec", 1))
    if not 1 <= i <= len(specs):
        raise ValueError(f"albero {i} inesistente: ci sono {len(specs)} alberi")
    return specs[i - 1]


def _parse_masteries(s: str) -> dict[str, str]:
    return {a: b for a, b in re.findall(r"\{(\d+),(\d+)\}", s or "")}


def _update_spec_overrides(spec_el: ET.Element, nodes: set[int], attributes: dict, attr_nodes: set[int]):
    """Replace <Overrides> in a Spec element based on the attributes dict."""
    # Remove existing overrides
    for ov in spec_el.findall("Overrides"):
        spec_el.remove(ov)
    alloc_attr = nodes & attr_nodes
    if not alloc_attr:
        return
    default = attributes.get("default")
    explicit = {"str": set(attributes.get("str", [])), "dex": set(attributes.get("dex", [])),
                "int": set(attributes.get("int", []))}
    result: dict[str, list[int]] = {"str": [], "dex": [], "int": []}
    for nid in sorted(alloc_attr):
        if nid in explicit["str"]:
            result["str"].append(nid)
        elif nid in explicit["dex"]:
            result["dex"].append(nid)
        elif nid in explicit["int"]:
            result["int"].append(nid)
        elif default:
            result[default].append(nid)
    if not any(result.values()):
        return
    ov = ET.SubElement(spec_el, "Overrides")
    ao_attrs = {}
    for attr in ("str", "dex", "int"):
        ao_attrs[f"{attr}Nodes"] = ",".join(str(n) for n in result[attr])
    ET.SubElement(ov, "AttributeOverride", ao_attrs)


def _edit_spec_overrides(spec_el: ET.Element, nodes: set[int], removed: set[int],
                         attributes: dict, attr_nodes: set[int]):
    """Update existing <Overrides> for edit_tree: preserve existing choices, remove deleted nodes,
    apply default to newly added attribute nodes."""
    # Read current overrides
    existing: dict[str, set[int]] = {"str": set(), "dex": set(), "int": set()}
    ov = spec_el.find("Overrides")
    if ov is not None:
        ao = ov.find("AttributeOverride")
        if ao is not None:
            for attr in ("str", "dex", "int"):
                existing[attr] = {int(x) for x in (ao.get(f"{attr}Nodes") or "").split(",") if x.strip().isdigit()}
        spec_el.remove(ov)
    # Remove deleted nodes from overrides
    for attr in ("str", "dex", "int"):
        existing[attr] -= removed
    # Apply explicit overrides from attributes
    for attr in ("str", "dex", "int"):
        for nid in attributes.get(attr, []):
            # Remove from other attrs first
            for a2 in ("str", "dex", "int"):
                existing[a2].discard(nid)
            existing[attr].add(nid)
    # Assign default to unassigned attribute nodes
    alloc_attr = nodes & attr_nodes
    all_assigned = existing["str"] | existing["dex"] | existing["int"]
    default = attributes.get("default")
    if default:
        for nid in sorted(alloc_attr - all_assigned):
            existing[default].add(nid)
    # Write back (PoB2 expects all three attributes present, even if empty)
    if not any(existing.values()):
        return
    ov = ET.SubElement(spec_el, "Overrides")
    ao_attrs = {}
    for attr in ("str", "dex", "int"):
        ao_attrs[f"{attr}Nodes"] = ",".join(str(n) for n in sorted(existing[attr]))
    ET.SubElement(ov, "AttributeOverride", ao_attrs)


def apply_edits(xml: str, edits: list[dict], tree=None) -> tuple[str, list[str]]:
    """Applica una lista di modifiche. Restituisce (xml, descrizione delle modifiche).
    Operazioni:
      {"op":"set_gems","skill_set":5,"group":1 | "Sunder","gems":[{"name":"Earthquake","part":2},{"name":"Impale","level":21}]}
        ("part" = parte della skill da calcolare, 1-based: build_calc restituisce l'elenco in "skillParts")
      {"op":"add_group","skill_set":5,"label":"Boss","slot":"Weapon 2","gems":[...],"main":false}
      {"op":"remove_group","skill_set":5,"group":"Boss"}
      {"op":"set_tree","spec":11,"nodes":[...],"masteries":{"12169":32255},"attributes":{"default":"int",...}}
      {"op":"edit_tree","spec":11,"add":[...],"remove":[...],"add_masteries":{..},"remove_masteries":[..],"attributes":{..}}
      {"op":"set_config","values":{"enemyIsBoss":"Pinnacle","multiplierImpalesOnEnemy":5}}
      {"op":"set_item","id":4,"text":"Rarity: RARE\\n..."}            (senza id = nuovo item)
      {"op":"equip","item_set":1,"slot":"Ring 1","item_id":4}           (item_id 0 = svuota lo slot)
      {"op":"set_level","level":95}
      {"op":"set_active","spec":11,"skill_set":5,"item_set":1,"main_group":1}
      {"op":"set_notes","text":"..."}"""
    root = ET.fromstring(xml)
    flavor = Flavor.POB2 if root.tag == "PathOfBuilding2" else Flavor.POB1
    gem_db = get_gems(flavor)
    log = []
    for e in edits:
        op = e.get("op")
        if op == "set_gems":
            g = _find_group(_active_skillset(root, e.get("skill_set")), e["group"])
            # Save children/attributes of old gems by nameSpec for preservation
            old_gem_data: dict[str, dict] = {}
            for old in g.findall("Gem"):
                ns = old.get("nameSpec", "")
                children = list(old)  # StatSetIndex, StatSetCalcsIndex, etc.
                part_attrs = {}
                for attr in ("skillPart", "skillPartCalcs"):
                    if old.get(attr):
                        part_attrs[attr] = old.get(attr)
                if children or part_attrs:
                    old_gem_data[ns] = {"children": children, "part_attrs": part_attrs}
            for old in g.findall("Gem"):
                g.remove(old)
            for gm in e["gems"]:
                new_el = _gem_el(gm, flavor, gem_db)
                name = gm if isinstance(gm, str) else gm.get("name", "")
                # Restore preserved data if the new gem spec doesn't override
                if name in old_gem_data:
                    saved = old_gem_data[name]
                    gm_dict = gm if isinstance(gm, dict) else {}
                    # Restore stat set children unless stat_set is explicitly set
                    if not gm_dict.get("stat_set") and not list(new_el):
                        for child in saved["children"]:
                            new_el.append(child)
                    # Restore skillPart unless part is explicitly set
                    if not gm_dict.get("part") and saved["part_attrs"]:
                        for attr, val in saved["part_attrs"].items():
                            new_el.set(attr, val)
                g.append(new_el)
            if "label" in e:
                g.set("label", e["label"])
            log.append(f"gemme di '{g.get('label')}': {[x if isinstance(x, str) else x['name'] for x in e['gems']]}")
        elif op == "add_group":
            h = _active_skillset(root, e.get("skill_set"))
            g = ET.SubElement(h, "Skill", {"label": e.get("label", ""), "slot": e.get("slot", ""),
                                           "enabled": "true", "mainActiveSkill": "1", "mainActiveSkillCalcs": "1",
                                           "includeInFullDPS": "true" if e.get("main") else "false"})
            for gm in e.get("gems", []):
                g.append(_gem_el(gm, flavor, gem_db))
            log.append(f"aggiunto gruppo '{e.get('label', '')}'")
        elif op == "remove_group":
            h = _active_skillset(root, e.get("skill_set"))
            g = _find_group(h, e["group"])
            h.remove(g)
            log.append(f"rimosso gruppo '{g.get('label')}'")
        elif op == "set_tree":
            s = _spec(root, e.get("spec"))
            node_set = {int(n) for n in e["nodes"]}
            s.set("nodes", ",".join(str(n) for n in sorted(node_set)))
            if "masteries" in e:
                s.set("masteryEffects", ",".join("{%s,%s}" % kv for kv in sorted((e["masteries"] or {}).items())))
            # PoE 2 attribute overrides
            if flavor == Flavor.POB2 and e.get("attributes") and tree is not None:
                _update_spec_overrides(s, node_set, e["attributes"], tree.attribute_nodes())
            log.append(f"albero '{s.get('title')}': {len(e['nodes'])} nodi")
        elif op == "edit_tree":
            s = _spec(root, e.get("spec"))
            nodes = {int(n) for n in (s.get("nodes") or "").split(",") if n.strip().isdigit()}
            added = {int(n) for n in e.get("add", [])}
            removed = {int(n) for n in e.get("remove", [])}
            nodes |= added
            nodes -= removed
            m = _parse_masteries(s.get("masteryEffects"))
            for k, v in (e.get("add_masteries") or {}).items():
                m[str(k)] = str(v)
                nodes.add(int(k))
            for k in e.get("remove_masteries", []):
                m.pop(str(k), None)
                nodes.discard(int(k))
            s.set("nodes", ",".join(str(n) for n in sorted(nodes)))
            s.set("masteryEffects", ",".join("{%s,%s}" % kv for kv in sorted(m.items(), key=lambda x: int(x[0]))))
            # PoE 2 attribute overrides: preserve existing, remove deleted, apply new default
            if flavor == Flavor.POB2 and tree is not None:
                attrs = e.get("attributes") or {}
                _edit_spec_overrides(s, nodes, removed, attrs, tree.attribute_nodes())
            log.append(f"albero '{s.get('title')}': +{len(e.get('add', []))} -{len(e.get('remove', []))} nodi")
        elif op == "set_config":
            cfg = root.find("Config")
            if cfg is None:
                cfg = ET.SubElement(root, "Config")
            sets = cfg.findall("ConfigSet")
            holder = cfg
            if sets:
                aid = cfg.get("activeConfigSet", sets[0].get("id"))
                holder = next((x for x in sets if x.get("id") == aid), sets[0])
            for k, v in e["values"].items():
                for old in [i for i in holder.findall("Input") if i.get("name") == k]:
                    holder.remove(old)
                if v is None:
                    continue
                attrs = {"name": k}
                if isinstance(v, bool):
                    attrs["boolean"] = str(v).lower()
                elif isinstance(v, (int, float)):
                    attrs["number"] = str(v)
                else:
                    attrs["string"] = str(v)
                ET.SubElement(holder, "Input", attrs)
            log.append(f"config: {e['values']}")
        elif op == "set_item":
            items = root.find("Items")
            ids = [int(i.get("id")) for i in items.findall("Item")]
            iid = int(e["id"]) if e.get("id") else (max(ids) + 1 if ids else 1)
            el = next((i for i in items.findall("Item") if i.get("id") == str(iid)), None)
            if el is None:
                el = ET.Element("Item", {"id": str(iid)})
                pos = len(items.findall("Item"))
                items.insert(pos, el)
            for child in list(el):
                el.remove(child)
            el.text = "\n" + e["text"].strip() + "\n"
            log.append(f"item {iid}: {e['text'].strip().splitlines()[1] if len(e['text'].strip().splitlines()) > 1 else ''}")
            e.setdefault("_new_id", iid)
        elif op == "equip":
            items = root.find("Items")
            sets = items.findall("ItemSet")
            sid = str(e.get("item_set", items.get("activeItemSet", "1")))
            iset = next((x for x in sets if x.get("id") == sid), None)
            if iset is None:
                raise ValueError(f"item_set id {sid} inesistente. Id: {[x.get('id') for x in sets]}")
            for old in [x for x in iset.findall("Slot") if x.get("name") == e["slot"]]:
                iset.remove(old)
            if int(e.get("item_id", 0)):
                ET.SubElement(iset, "Slot", {"name": e["slot"], "itemId": str(e["item_id"])})
            log.append(f"item set {sid}: {e['slot']} = item {e.get('item_id', 0)}")
        elif op == "set_level":
            root.find("Build").set("level", str(e["level"]))
            log.append(f"livello {e['level']}")
        elif op == "set_active":
            xml_tmp = set_active(ET.tostring(root, encoding="unicode"), e.get("spec"), e.get("skill_set"),
                                 e.get("item_set"), e.get("main_group"))
            root = ET.fromstring(xml_tmp)
            log.append(f"attivi: { {k: v for k, v in e.items() if k != 'op'} }")
        elif op == "set_notes":
            n = root.find("Notes")
            if n is None:
                n = ET.SubElement(root, "Notes")
            n.text = e["text"]
            log.append("note aggiornate")
        else:
            raise ValueError(f"operazione sconosciuta: {op}")
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="unicode"), log


COMPARE_KEYS = ["CombinedDPS", "TotalDPS", "ImpaleDPS", "BleedDPS", "TotalDot", "Speed", "Life", "EnergyShield",
                "TotalEHP", "Armour", "Evasion", "BlockChance", "SpellSuppressionChance", "FireResist", "ColdResist",
                "LightningResist", "ChaosResist", "PhysicalMaximumHitTaken", "ChaosMaximumHitTaken",
                # PoE 2 stats
                "Ward", "Spirit"]


def compare(a: dict, b: dict) -> dict:
    out = {}
    for k in COMPARE_KEYS:
        if k in a or k in b:
            va, vb = a.get(k, 0) or 0, b.get(k, 0) or 0
            if va == vb:
                continue
            pct = f"{(vb - va) / va * 100:+.1f}%" if va else "n/d"
            out[k] = {"prima": round(va, 2), "dopo": round(vb, 2), "delta": pct}
    return out
