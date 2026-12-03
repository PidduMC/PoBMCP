"""Verifica rapida dell'installazione:  .venv\\Scripts\\python -m pobmcp.selftest"""
import json

from . import build as B, calc as C, codec, config, configopts
from .gems import get_gems
from .tree import get_tree


def main():
    print("Cartella dati PoB:", config.data_root())
    print("Versioni albero:", config.tree_versions(), "-> uso", config.default_tree_version())
    t = get_tree()
    print("Albero: nodi", len(t.N), "| classi", [c["name"] for c in t.classes.values()])
    g = get_gems()
    print("Gemme:", len(g.by_id), "| opzioni Configuration:", len(configopts.load()))
    print("Controllo link (Cyclone + Close Combat a mani nude):",
          json.dumps(g.check_links("Cyclone", ["Close Combat"], "None")["problems"], ensure_ascii=False))
    st = C.status()
    print("Calcolo headless:", st)
    if st["ready"]:
        p = t.plan("Duelist", ["Resolute Technique"])
        xml = B.build_xml({"class": "Duelist", "ascendancy": "None", "level": 20,
                           "tree_specs": [{"title": "test", "tree_version": t.version, "class_id": 4,
                                           "ascend_class_id": 0, "nodes": p["nodes"]}],
                           "skill_sets": [{"title": "t", "groups": [{"label": "GS", "slot": "Weapon 1", "main": True,
                                                                      "gems": ["Ground Slam"]}]}]})
        r = C.calc(xml)
        print("Risultato calcolo di prova:", json.dumps(r, ensure_ascii=False)[:1500])
    else:
        print("-> Calcolo non disponibile: installa LuaJIT e clona PoB (vedi README).")


if __name__ == "__main__":
    main()
