"""Server MCP per Path of Building (PoE 1).

Avvio:  python -m pobmcp.server   (trasporto stdio, per Claude Desktop / Claude Code)
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from mcp.server.mcpserver import MCPServer

from . import build as B
from . import calc as C
from . import codec, config, configopts
from .gems import get_gems
from .tree import get_tree

mcp = MCPServer("pob", instructions="""
Strumenti per creare, analizzare e ottimizzare build di Path of Exile 1 con i dati e il motore di calcolo di Path of Building.
Flusso consigliato:
1. pob_status per verificare dati e motore di calcolo.
2. Per una build esistente: build_summary (codice o link pobb.in), poi build_calc.
3. Per costruire: tree_search / tree_plan / tree_ascendancy / tree_masteries per l'albero,
   gem_check_links per OGNI gruppo di gemme (armi e tipi compatibili), poi build_create e build_calc.
4. Ottimizza cambiando una cosa alla volta e confrontando build_calc. Non fidarti di numeri a memoria.
Regole: verifica sempre weapon_type ("None" = mani nude) con gem_check_links; un supporto incompatibile disabilita tutto il gruppo in PoB.
I nodi di leveling devono essere sottoinsiemi dell'albero finale (tree_leveling).
""")


def _xml_from(code_or_xml: str) -> str:
    s = code_or_xml.strip()
    return s if s.startswith("<") else codec.decode(s)


def _safe_name(name: str) -> str:
    return re.sub(r'[<>:"/\\|?*]', "_", name).strip() or "build"


# ---------------- stato ----------------
@mcp.tool()
def pob_status() -> dict:
    """Mostra quali dati di PoB sono disponibili (versioni dell'albero, gemme) e se il calcolo headless e' pronto."""
    res = {"data_root": str(config.data_root()), "tree_versions": config.tree_versions(),
           "default_tree_version": None, "calc": C.status(), "pob_builds_folder": str(config.POB_BUILDS)}
    try:
        res["default_tree_version"] = config.default_tree_version()
        res["gem_count"] = len(get_gems().by_id)
    except Exception as e:
        res["error"] = str(e)
    return res


# ---------------- build ----------------
@mcp.tool()
def build_decode(code: str) -> str:
    """Decodifica un codice PoB (o link pobb.in/pastebin) e restituisce l'XML completo."""
    return codec.decode(code)


@mcp.tool()
def build_encode(xml: str) -> str:
    """Codifica un XML di build in un codice importabile in PoB."""
    return codec.encode(xml)


@mcp.tool()
def build_summary(code_or_xml: str, tree_version: str | None = None) -> dict:
    """Riassunto leggibile di una build: classe, alberi (notable/keystone), skill set e gemme, item, config, note."""
    xml = _xml_from(code_or_xml)
    try:
        tree = get_tree(tree_version)
    except Exception:
        tree = None
    return B.summary(xml, tree)


@mcp.tool()
def build_calc(code_or_xml: str, spec: int | None = None, skill_set: int | None = None,
               item_set: int | None = None, main_group: int | None = None, full: bool = False) -> dict:
    """Calcola DPS/difese con il motore di PoB. spec/skill_set/item_set/main_group sono indici 1-based
    per scegliere cosa calcolare. full=True restituisce tutte le statistiche."""
    xml = _xml_from(code_or_xml)
    if any(v is not None for v in (spec, skill_set, item_set, main_group)):
        xml = B.set_active(xml, spec, skill_set, item_set, main_group)
    return C.calc(xml, full=full)


@mcp.tool()
def build_create(spec_json: str, save_name: str | None = None, save_to_pob: bool = False) -> dict:
    """Crea una build da JSON e restituisce il codice PoB.
    Formato: {"class":"Duelist","ascendancy":"Gladiator","level":90,"bandit":"None",
      "tree_specs":[{"title":..,"tree_version":"3_29","class_id":4,"ascend_class_id":2,"nodes":[..],"masteries":{"12169":32255}}],
      "skill_sets":[{"title":..,"groups":[{"label":..,"slot":"Body Armour","main":true,"gems":["Sunder",{"name":"Impale","level":20,"quality":20}]}]}],
      "items":["Rarity: UNIQUE\\nFacebreaker\\nStrapped Mitts\\n..."], "item_sets":[{"title":..,"slots":{"Gloves":1}}],
      "config":{"enemyIsBoss":"Pinnacle"}, "notes":"...", "active_spec":1, "active_skill_set":1, "active_item_set":1}
    I nodi degli alberi vanno ottenuti con tree_plan / tree_ascendancy (includere i nodi dell'ascendancy e delle masteries).
    save_to_pob=True salva l'XML nella cartella Builds di PoB, cosi' compare nella lista delle build."""
    spec = json.loads(spec_json)
    xml = B.build_xml(spec)
    res = {"code": codec.encode(xml)}
    if save_name:
        config.BUILDS_DIR.mkdir(parents=True, exist_ok=True)
        p = config.BUILDS_DIR / (_safe_name(save_name) + ".xml")
        p.write_text(xml, encoding="utf-8")
        res["saved"] = str(p)
        if save_to_pob:
            config.POB_BUILDS.mkdir(parents=True, exist_ok=True)
            q = config.POB_BUILDS / (_safe_name(save_name) + ".xml")
            q.write_text(xml, encoding="utf-8")
            res["saved_to_pob"] = str(q)
    return res


@mcp.tool()
def build_save_to_pob(code_or_xml: str, name: str) -> str:
    """Salva una build (codice o XML) nella cartella Builds di Path of Building."""
    xml = _xml_from(code_or_xml)
    config.POB_BUILDS.mkdir(parents=True, exist_ok=True)
    p = config.POB_BUILDS / (_safe_name(name) + ".xml")
    p.write_text(xml, encoding="utf-8")
    return str(p)


@mcp.tool()
def config_options(query: str, limit: int = 30) -> list[dict]:
    """Cerca le opzioni della scheda Configuration di PoB (nome variabile da usare in "config" di build_create).
    Tipi: check -> true/false, count/countAllowZero -> numero, list -> uno dei "values".
    Esempi: "boss" -> enemyIsBoss ("Pinnacle"), "presence" -> enemyMultiplierEnemyPresenceSeconds (War of Attrition),
    "impale" -> multiplierImpalesOnEnemy, "endurance" -> cariche."""
    return configopts.search(query, limit)


# ---------------- albero ----------------
@mcp.tool()
def tree_classes(tree_version: str | None = None) -> list[dict]:
    """Classi e ascendancy con gli indici da usare in tree_specs (class_id, ascend_class_id)."""
    t = get_tree(tree_version)
    return [{"class_id": i, "class": c["name"],
             "ascendancies": [{"ascend_class_id": j, "name": a.get("name")}
                              for j, a in enumerate(c.get("ascendancies", []), start=1)]}
            for i, c in enumerate(t.classes)]


@mcp.tool()
def tree_search(query: str, class_name: str | None = None, kinds: list[str] | None = None,
                limit: int = 30, tree_version: str | None = None) -> list[dict]:
    """Cerca nodi per nome o testo delle statistiche (es. 'bleed', 'Iron Reflexes', 'maximum Life').
    kinds: filtra per tipo (notable, keystone, small, mastery, jewel). Con class_name ordina per distanza dalla partenza."""
    return get_tree(tree_version).search(query, kinds, limit, class_name)


@mcp.tool()
def tree_plan(class_name: str, targets: list[str], budget: int | None = None,
              allocated: list[int] | None = None, ordered: bool = False,
              tree_version: str | None = None) -> dict:
    """Calcola i nodi per collegare i notable/keystone voluti (nomi o id) con il minimo dei punti.
    budget: punti massimi (senza contare la partenza). allocated: parti da un albero esistente.
    ordered=True rispetta l'ordine dei target."""
    return get_tree(tree_version).plan(class_name, targets, budget, allocated, ordered)


@mcp.tool()
def tree_ascendancy(ascendancy: str, notables: list[str] | None = None,
                    tree_version: str | None = None) -> dict | list:
    """Senza notables: elenca i nodi dell'ascendancy. Con notables: restituisce i nodi da allocare (in ordine) e il costo."""
    t = get_tree(tree_version)
    if not notables:
        return t.ascendancy_nodes(ascendancy)
    return t.ascendancy_plan(ascendancy, notables)


@mcp.tool()
def tree_masteries(nodes: list[int], tree_version: str | None = None) -> list[dict]:
    """Masteries allocabili vicino ai nodi dati, con le opzioni (effect id da usare in 'masteries')."""
    return get_tree(tree_version).masteries_available(nodes)


@mcp.tool()
def tree_describe(nodes: list[int], tree_version: str | None = None) -> dict:
    """Riassume un albero: keystone, notable, ascendancy e somma delle statistiche dei nodi piccoli."""
    return get_tree(tree_version).describe(nodes)


@mcp.tool()
def tree_leveling(class_name: str, final_nodes: list[int], priority: list[str],
                  checkpoints: list[dict], tree_version: str | None = None) -> list[dict]:
    """Alberi di leveling come sottoinsiemi dell'albero finale (mai respec).
    priority: notable nell'ordine in cui prenderli. checkpoints: [{"label":"Atto 1","points":13}, ...]."""
    return get_tree(tree_version).leveling_plan(class_name, final_nodes, priority, checkpoints)


# ---------------- gemme ----------------
@mcp.tool()
def gem_info(name: str) -> dict:
    """Dati di una gemma: colore, livello richiesto, tipi, armi utilizzabili, requisiti/esclusioni dei supporti."""
    g = get_gems().find(name)
    return g or {"error": f"gemma '{name}' non trovata"}


@mcp.tool()
def gem_search(query: str = "", support: bool | None = None, weapon_type: str | None = None,
               skill_type: str | None = None, limit: int = 60) -> list[dict]:
    """Cerca gemme. weapon_type="None" mostra le skill usabili a mani nude; skill_type es. "Slam", "Melee", "Totem"."""
    return get_gems().search(query, support, weapon_type, skill_type, limit)


@mcp.tool()
def gem_check_links(active: str, supports: list[str], weapon_type: str = "None") -> dict:
    """Verifica che skill attiva e supporti funzionino insieme con l'arma indicata
    ("None" = mani nude, "Claw", "One Handed Mace", "Two Handed Axe", "Bow", "Staff", ...)."""
    return get_gems().check_links(active, supports, weapon_type)


def main():
    mcp.run()


if __name__ == "__main__":
    main()
