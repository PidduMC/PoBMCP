"""Server MCP per Path of Building (PoE 1 e PoE 2).

Avvio:  python -m pobmcp.server   (trasporto stdio, per Claude Desktop / Claude Code)
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from mcp.server.fastmcp import FastMCP

from . import build as B
from . import calc as C
from . import codec, config, configopts, store
from .flavor import Flavor, detect_xml
from .gems import get_gems
from .tree import get_tree

mcp = FastMCP("pob", instructions="""
Strumenti per creare, analizzare e ottimizzare build di Path of Exile 1 con i dati e il motore di calcolo di Path of Building.
Flusso consigliato:
1. pob_status per verificare dati e motore di calcolo.
2. Le build si indicano per NOME (build_list mostra quelle salvate nella cartella builds\\ del server e nella cartella di PoB),
   oppure con codice PoB / link pobb.in / XML. Non incollare codici lunghi se la build e' gia' salvata.
   build_summary per capirla, build_calc per i numeri.
   Per provare modifiche usa build_try (applica, calcola e confronta con la base) e salva le varianti buone
   con save_as. build_edit applica modifiche senza calcolare.
3. Per costruire: tree_search / tree_plan / tree_ascendancy / tree_masteries per l'albero,
   gem_check_links per OGNI gruppo di gemme (armi e tipi compatibili), poi build_create e build_calc.
4. Ottimizza cambiando una cosa alla volta e confrontando build_calc. Non fidarti di numeri a memoria.
Regole: verifica sempre weapon_type ("None" = mani nude) con gem_check_links; un supporto incompatibile disabilita tutto il gruppo in PoB.
I nodi di leveling devono essere sottoinsiemi dell'albero finale (tree_leveling).

PoE 2: il server supporta anche Path of Building 2 (PoE 2). Per i tool dell'albero e delle gemme passa flavor="pob2".
Le build PoE 2 hanno tag radice <PathOfBuilding2> e vengono rilevate automaticamente.
""")


def _flavor(f: str | None) -> Flavor | None:
    """Converte il parametro stringa opzionale in Flavor."""
    if f is None:
        return None
    return Flavor(f)


def _xml_from(ref: str) -> str:
    return store.resolve(ref)


# ---------------- stato ----------------
@mcp.tool()
def pob_status() -> dict:
    """Mostra quali dati di PoB sono disponibili (versioni dell'albero, gemme) e se il calcolo headless e' pronto.
    Riporta lo stato sia per PoE 1 (pob1) che per PoE 2 (pob2) se configurati."""
    flavors = config.available_flavors()
    res = {"available_flavors": [f.value for f in flavors]}
    for fl in flavors:
        section = {"data_root": str(config.data_root(fl)), "tree_versions": config.tree_versions(fl),
                   "default_tree_version": None, "calc": C.status(fl),
                   "pob_builds_folder": str(config.pob_builds(fl))}
        try:
            section["default_tree_version"] = config.default_tree_version(fl)
            section["gem_count"] = len(get_gems(fl).by_id)
        except Exception as e:
            section["error"] = str(e)
        res[fl.value] = section
    return res


# ---------------- build ----------------
@mcp.tool()
def build_decode(code: str) -> str:
    """Restituisce l'XML completo di una build (codice, link pobb.in/pastebin o nome salvato)."""
    return _xml_from(code)


@mcp.tool()
def build_encode(xml: str) -> str:
    """Codifica un XML di build in un codice importabile in PoB."""
    return codec.encode(xml)


@mcp.tool()
def build_summary(code_or_xml: str, tree_version: str | None = None) -> dict:
    """Riassunto leggibile di una build (nome salvato, codice, link o XML): classe, alberi, skill set e gemme con i loro ID, item set, config, note.
    Rileva automaticamente se e' una build PoE 1 o PoE 2."""
    xml = _xml_from(code_or_xml)
    flavor = detect_xml(xml)
    try:
        tree = get_tree(tree_version, flavor=flavor)
    except Exception:
        tree = None
    return B.summary(xml, tree)


@mcp.tool()
def build_calc(code_or_xml: str, spec: int | None = None, skill_set: int | None = None,
               item_set: int | None = None, main_group: int | None = None, full: bool = False) -> dict:
    """Calcola DPS/difese con il motore di PoB. Rileva automaticamente PoE 1 o PoE 2.
    spec = posizione 1-based dell'albero; skill_set e item_set = ID come mostrati da build_summary (non la posizione);
    main_group = posizione del gruppo di gemme principale nello skill set. full=True restituisce tutte le statistiche."""
    xml = _xml_from(code_or_xml)
    if any(v is not None for v in (spec, skill_set, item_set, main_group)):
        xml = B.set_active(xml, spec, skill_set, item_set, main_group)
    return C.calc(xml, full=full)


@mcp.tool()
def build_create(spec_json: str, save_name: str | None = None, save_to_pob: bool = False) -> dict:
    """Crea una build da JSON e restituisce il codice PoB.
    Per PoE 2 aggiungere "flavor":"pob2" nel JSON (default: pob1). Il tag radice sara' <PathOfBuilding2>.
    Formato: {"flavor":"pob1", "class":"Duelist","ascendancy":"Gladiator","level":90,"bandit":"None",
      "tree_specs":[{"title":..,"tree_version":"3_29","class_id":4,"ascend_class_id":2,"nodes":[..],"masteries":{"12169":32255},
        "attributes":{"default":"int","str":[9485],"dex":[11672]}}],
      "skill_sets":[{"title":..,"groups":[{"label":..,"slot":"Body Armour","main":true,
        "gems":["Sunder",{"name":"Impale","level":20,"quality":20},{"name":"Essence Drain","stat_set":2}]}]}],
      "items":["Rarity: UNIQUE\\nFacebreaker\\nStrapped Mitts\\n..."], "item_sets":[{"title":..,"slots":{"Gloves":1}}],
      "config":{"enemyIsBoss":"Pinnacle"}, "notes":"...", "active_spec":1, "active_skill_set":1, "active_item_set":1}
    I nodi degli alberi vanno ottenuti con tree_plan / tree_ascendancy (includere i nodi dell'ascendancy e delle masteries).
    "attributes" (PoE 2 only): assigns "+5 to any Attribute" nodes. "default" = str/dex/int for unassigned, explicit lists override.
    "stat_set" (PoE 2 gems): 1-based stat set index (e.g. Essence Drain stat_set=2 for Damage over Time).
    save_to_pob=True salva l'XML nella cartella Builds di PoB, cosi' compare nella lista delle build."""
    spec = json.loads(spec_json)
    flavor = Flavor(spec.get("flavor", "pob1"))
    tree = None
    try:
        tree = get_tree(flavor=flavor)
    except Exception:
        pass
    xml = B.build_xml(spec, tree=tree)
    res = {"code": codec.encode(xml), "flavor": detect_xml(xml).value}
    if save_name:
        res.update(store.save(xml, save_name, save_to_pob))
    return res


@mcp.tool()
def build_list(query: str = "") -> list[dict]:
    """Elenca le build salvate (cartella builds\\ del server e cartelle Builds di PoB/PoB2), le piu' recenti prima.
    query filtra per nome."""
    return store.list_builds(query)


@mcp.tool()
def build_save(source: str, name: str, to_pob: bool = False) -> dict:
    """Salva una build (nome, codice, link o XML) come <name>.xml nella cartella builds\\ del server (POBMCP_BUILDS).
    to_pob=True la copia anche nella cartella Builds di PoB (PoE 1 o PoE 2 in base al contenuto XML)."""
    return store.save(_xml_from(source), name, to_pob)


@mcp.tool()
def build_save_to_pob(code_or_xml: str, name: str) -> str:
    """Salva una build (nome, codice o XML) nella cartella Builds di Path of Building (1 o 2 in base al contenuto)."""
    return store.save(_xml_from(code_or_xml), name, to_pob=True)["saved_to_pob"]


@mcp.tool()
def build_code(source: str) -> str:
    """Restituisce il codice di import PoB di una build salvata (da incollare in PoB o condividere)."""
    return codec.encode(_xml_from(source))


@mcp.tool()
def build_edit(source: str, edits_json: str, save_as: str | None = None, to_pob: bool = False) -> dict:
    """Applica modifiche a una build e (se save_as) la salva. Operazioni (lista JSON):
    set_gems {skill_set, group (posizione o etichetta), gems: nomi o {name, level, quality, part, stat_set}}, add_group, remove_group,
    set_tree {spec, nodes, masteries, attributes}, edit_tree {spec, add, remove, add_masteries, remove_masteries, attributes},
    set_config {values}, set_item {id?, text}, equip {item_set, slot, item_id}, set_level, set_active, set_notes.
    skill_set/item_set sono ID; spec e' la posizione dell'albero.
    "attributes" (PoE 2): {"default":"int","str":[ids],"dex":[ids]} for +5 any Attribute nodes.
    "stat_set" (PoE 2 gems): 1-based index for multi-stat-set gems."""
    source_xml = _xml_from(source)
    flavor = detect_xml(source_xml)
    tree = None
    try:
        tree = get_tree(flavor=flavor)
    except Exception:
        pass
    xml, log = B.apply_edits(source_xml, json.loads(edits_json), tree=tree)
    res = {"changes": log}
    if save_as:
        res.update(store.save(xml, save_as, to_pob))
    else:
        res["note"] = "non salvata: passa save_as per conservarla"
    return res


@mcp.tool()
def build_try(source: str, edits_json: str, spec: int | None = None, skill_set: int | None = None,
              item_set: int | None = None, main_group: int | None = None,
              save_as: str | None = None, to_pob: bool = False) -> dict:
    """Prova delle modifiche: calcola la build base e quella modificata con PoB e restituisce il confronto.
    edits_json: come build_edit. spec/skill_set/item_set/main_group scelgono cosa calcolare (come build_calc).
    save_as salva la variante."""
    base = _xml_from(source)
    if any(v is not None for v in (spec, skill_set, item_set, main_group)):
        base = B.set_active(base, spec, skill_set, item_set, main_group)
    flavor = detect_xml(base)
    tree = None
    try:
        tree = get_tree(flavor=flavor)
    except Exception:
        pass
    new, log = B.apply_edits(base, json.loads(edits_json), tree=tree)
    a, b = C.calc(base), C.calc(new)
    if "error" in a or "error" in b:
        return {"changes": log, "base": a, "new": b}
    res = {"changes": log, "main_skill": b.get("mainSkill"),
           "disabled": b.get("mainSkillDisabled"), "diff": B.compare(a["stats"], b["stats"]),
           "new_key_stats": {k: b["stats"].get(k) for k in ("CombinedDPS", "Life", "TotalEHP", "BlockChance")}}
    if save_as:
        res.update(store.save(new, save_as, to_pob))
    return res


@mcp.tool()
def config_options(query: str, limit: int = 30, flavor: str = "pob1") -> list[dict]:
    """Cerca le opzioni della scheda Configuration di PoB (nome variabile da usare in set_config / "config").
    flavor: "pob1" (default) o "pob2".
    Tipi: check -> true/false, count/countAllowZero -> numero, list -> uno dei "values"."""
    return configopts.search(query, limit, Flavor(flavor))


# ---------------- albero ----------------
@mcp.tool()
def tree_classes(tree_version: str | None = None, flavor: str = "pob1") -> list[dict]:
    """Classi e ascendancy con gli indici da usare in tree_specs (class_id, ascend_class_id).
    flavor: "pob1" (default) o "pob2"."""
    t = get_tree(tree_version, Flavor(flavor))
    return [{"class_id": cid, "class": c["name"],
             "ascendancies": [{"ascend_class_id": j, "name": a.get("name")}
                              for j, a in enumerate(c.get("ascendancies", []), start=1)]}
            for cid, c in sorted(t.classes.items())]


@mcp.tool()
def tree_search(query: str, class_name: str | None = None, kinds: list[str] | None = None,
                limit: int = 30, tree_version: str | None = None, flavor: str = "pob1") -> list[dict]:
    """Cerca nodi per nome o testo delle statistiche (es. 'bleed', 'Iron Reflexes', 'maximum Life').
    flavor: "pob1" (default) o "pob2".
    kinds: filtra per tipo (notable, keystone, small, mastery, jewel). Con class_name ordina per distanza dalla partenza."""
    return get_tree(tree_version, Flavor(flavor)).search(query, kinds, limit, class_name)


@mcp.tool()
def tree_plan(class_name: str, targets: list[str], budget: int | None = None,
              allocated: list[int] | None = None, ordered: bool = False,
              tree_version: str | None = None, flavor: str = "pob1") -> dict:
    """Calcola i nodi per collegare i notable/keystone voluti (nomi o id) con il minimo dei punti.
    flavor: "pob1" (default) o "pob2".
    budget: punti massimi (senza contare la partenza). allocated: parti da un albero esistente.
    ordered=True rispetta l'ordine dei target."""
    return get_tree(tree_version, Flavor(flavor)).plan(class_name, targets, budget, allocated, ordered)


@mcp.tool()
def tree_ascendancy(ascendancy: str, notables: list[str] | None = None,
                    tree_version: str | None = None, flavor: str = "pob1") -> dict | list:
    """Senza notables: elenca i nodi dell'ascendancy. Con notables: restituisce i nodi da allocare (in ordine) e il costo.
    flavor: "pob1" (default) o "pob2"."""
    t = get_tree(tree_version, Flavor(flavor))
    if not notables:
        return t.ascendancy_nodes(ascendancy)
    return t.ascendancy_plan(ascendancy, notables)


@mcp.tool()
def tree_masteries(nodes: list[int], tree_version: str | None = None, flavor: str = "pob1") -> list[dict]:
    """Masteries allocabili vicino ai nodi dati, con le opzioni (effect id da usare in 'masteries').
    flavor: "pob1" (default) o "pob2"."""
    return get_tree(tree_version, Flavor(flavor)).masteries_available(nodes)


@mcp.tool()
def tree_describe(nodes: list[int], tree_version: str | None = None, flavor: str = "pob1") -> dict:
    """Riassume un albero: keystone, notable, ascendancy e somma delle statistiche dei nodi piccoli.
    flavor: "pob1" (default) o "pob2"."""
    return get_tree(tree_version, Flavor(flavor)).describe(nodes)


@mcp.tool()
def tree_leveling(class_name: str, final_nodes: list[int], priority: list[str],
                  checkpoints: list[dict], tree_version: str | None = None, flavor: str = "pob1") -> list[dict]:
    """Alberi di leveling come sottoinsiemi dell'albero finale (mai respec).
    flavor: "pob1" (default) o "pob2".
    priority: notable nell'ordine in cui prenderli. checkpoints: [{"label":"Atto 1","points":13}, ...]."""
    return get_tree(tree_version, Flavor(flavor)).leveling_plan(class_name, final_nodes, priority, checkpoints)


# ---------------- gemme ----------------
@mcp.tool()
def gem_info(name: str, flavor: str = "pob1") -> dict:
    """Dati di una gemma: colore, livello richiesto, tipi, armi utilizzabili, requisiti/esclusioni dei supporti.
    flavor: "pob1" (default) o "pob2"."""
    g = get_gems(Flavor(flavor)).find(name)
    return g or {"error": f"gemma '{name}' non trovata"}


@mcp.tool()
def gem_search(query: str = "", support: bool | None = None, weapon_type: str | None = None,
               skill_type: str | None = None, limit: int = 60, flavor: str = "pob1") -> list[dict]:
    """Cerca gemme. weapon_type="None" mostra le skill usabili a mani nude; skill_type es. "Slam", "Melee", "Totem".
    flavor: "pob1" (default) o "pob2"."""
    return get_gems(Flavor(flavor)).search(query, support, weapon_type, skill_type, limit)


@mcp.tool()
def gem_check_links(active: str, supports: list[str], weapon_type: str = "None", flavor: str = "pob1") -> dict:
    """Verifica che skill attiva e supporti funzionino insieme con l'arma indicata.
    flavor: "pob1" (default) o "pob2".
    ("None" = mani nude, "Claw", "One Handed Mace", "Two Handed Axe", "Bow", "Staff", ...)."""
    return get_gems(Flavor(flavor)).check_links(active, supports, weapon_type)


def main():
    mcp.run()


if __name__ == "__main__":
    main()
