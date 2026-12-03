"""Albero passivo: caricamento da TreeData/<ver>/tree.lua, ricerca nodi, percorsi, pianificazione."""
from __future__ import annotations

import collections
import json
from functools import lru_cache

from . import config
from .flavor import Flavor, detect_tree_version
from .luatable import parse


class Tree:
    def __init__(self, version: str | None = None, flavor: Flavor | None = None):
        if flavor is None:
            flavor = detect_tree_version(version) if version else Flavor.POB1
        self.flavor = flavor
        self.version = version or config.default_tree_version(flavor)
        self.data = self._load()
        nodes = self.data["nodes"]
        self.N: dict[int, dict] = {int(k): v for k, v in nodes.items() if str(k) != "root"}
        # Normalizza stats: in PoB2 e' un dict {"1":"...", "2":"..."}, in PoB1 una lista
        for n in self.N.values():
            s = n.get("stats")
            if isinstance(s, dict):
                n["stats"] = [v for _, v in sorted(s.items(), key=lambda kv: int(kv[0]))]
        self.adj: dict[int, set[int]] = collections.defaultdict(set)
        for nid, n in self.N.items():
            # PoB1: out/in sono liste di id;  PoB2: connections e' un dict/lista di {id: ..., orbit: ...}
            neighbors: list[int] = []
            for field in ("out", "in"):
                raw = n.get(field, [])
                if isinstance(raw, dict):
                    neighbors.extend(int(v) for v in raw.values())
                elif isinstance(raw, list):
                    neighbors.extend(int(v) for v in raw)
            conns = n.get("connections", [])
            if isinstance(conns, dict):
                neighbors.extend(int(c["id"]) for c in conns.values() if isinstance(c, dict) and "id" in c)
            elif isinstance(conns, list):
                neighbors.extend(int(c["id"]) for c in conns if isinstance(c, dict) and "id" in c)
            for o in neighbors:
                if o in self.N:
                    self.adj[nid].add(o)
                    self.adj[o].add(nid)
        self.classes = self._normalize_classes(self.data["classes"], self.flavor)
        self.class_start = self._build_class_start()
        self.asc_start = {n["ascendancyName"]: nid for nid, n in self.N.items()
                          if n.get("isAscendancyStart") and n.get("ascendancyName")}
        self.points = self.data.get("points", {})
        self._attr_nodes: set[int] | None = None

    def _build_class_start(self) -> dict[int, int]:
        """Mappa classIndex -> nodeId del nodo di partenza.
        PoB1: i nodi hanno classStartIndex. PoB2: hanno classesStart (dict di nomi classe)."""
        cs: dict[int, int] = {}
        # PoB1 style
        for nid, n in self.N.items():
            if "classStartIndex" in n:
                cs[n["classStartIndex"]] = nid
        if cs:
            return cs
        # PoB2 style: classesStart = {"1": "Ranger", "2": "Huntress"}
        name_to_idx = {c["name"].lower(): cid for cid, c in self.classes.items()}
        for nid, n in self.N.items():
            raw = n.get("classesStart")
            if raw:
                names = raw.values() if isinstance(raw, dict) else raw
                for cname in names:
                    ci = name_to_idx.get(cname.lower())
                    if ci is not None:
                        cs[ci] = nid
        return cs

    @staticmethod
    def _normalize_classes(raw, flavor: Flavor) -> dict[int, dict]:
        """Normalizza le classi in un dict {classId: class}.
        PoB1: classId = indice 0-based della lista.
        PoB2: classId = integerId (come fa PassiveTree.lua di PoB2)."""
        def _fix_ascs(c):
            ascs = c.get("ascendancies", [])
            if isinstance(ascs, dict):
                ascs = [v for _, v in sorted(ascs.items(), key=lambda kv: int(kv[0]))]
                c = {**c, "ascendancies": ascs}
            return c

        if isinstance(raw, list):
            return {i: _fix_ascs(c) for i, c in enumerate(raw)}
        # PoB2: dict con chiavi numeriche stringhe; reindicizza per integerId
        out: dict[int, dict] = {}
        for _, c in sorted(raw.items(), key=lambda kv: int(kv[0])):
            if not isinstance(c, dict):
                continue
            c = _fix_ascs(c)
            cid = c.get("integerId")
            if cid is not None:
                out[int(cid)] = c
            else:
                out[len(out)] = c
        return out

    # ---------- caricamento con cache ----------
    def _load(self) -> dict:
        src = config.data_root(self.flavor) / "TreeData" / self.version / "tree.lua"
        if not src.is_file():
            raise FileNotFoundError(f"tree.lua non trovato: {src}")
        config.CACHE_DIR.mkdir(parents=True, exist_ok=True)
        cache = config.CACHE_DIR / f"tree_{self.flavor.value}_{self.version}_{int(src.stat().st_mtime)}.json"
        if cache.is_file():
            return json.loads(cache.read_text(encoding="utf-8"))
        data = parse(src.read_text(encoding="utf-8"))
        cache.write_text(json.dumps(data, default=str), encoding="utf-8")
        return data

    # ---------- utilita' ----------
    def attribute_nodes(self) -> set[int]:
        """Node ids with isAttribute (PoE 2 '+5 to any Attribute' nodes)."""
        if self._attr_nodes is None:
            self._attr_nodes = {nid for nid, n in self.N.items() if n.get("isAttribute")}
        return self._attr_nodes

    def class_index(self, class_name: str) -> int:
        for cid, c in self.classes.items():
            if c["name"].lower() == class_name.lower():
                return cid
        raise ValueError(f"Classe sconosciuta: {class_name}. Valide: {[c['name'] for c in self.classes.values()]}")

    def ascendancy_index(self, class_name: str, asc_name: str) -> int:
        """Indice 1-based dell'ascendancy nella classe (come ascendClassId di PoB)."""
        ci = self.class_index(class_name)
        for i, a in enumerate(self.classes[ci].get("ascendancies", []), start=1):
            if a.get("name", "").lower() == asc_name.lower() or a.get("id", "").lower() == asc_name.lower():
                return i
        raise ValueError(f"Ascendancy {asc_name} non trovata per {class_name}")

    def kind(self, n: dict) -> str:
        if n.get("isKeystone"): return "keystone"
        if n.get("isMastery"): return "mastery"
        if n.get("isJewelSocket"): return "jewel"
        if n.get("isNotable"): return "notable"
        if n.get("isAscendancyStart"): return "ascendancy-start"
        if "classStartIndex" in n or "classesStart" in n: return "class-start"
        return "small"

    def brief(self, nid: int) -> dict:
        n = self.N[nid]
        return {"id": nid, "name": n.get("name"), "type": self.kind(n),
                "ascendancy": n.get("ascendancyName"), "stats": n.get("stats", [])}

    def resolve(self, ref, ascendancy: str | None = None) -> int:
        """Nome o id -> id. Con piu' nodi omonimi preferisce notable/keystone del main tree."""
        if isinstance(ref, int) or (isinstance(ref, str) and ref.strip().isdigit()):
            nid = int(ref)
            if nid not in self.N:
                raise ValueError(f"Nodo {nid} inesistente")
            return nid
        name = str(ref).strip().lower()
        cands = [nid for nid, n in self.N.items() if (n.get("name") or "").lower() == name]
        if ascendancy:
            cands = [c for c in cands if (self.N[c].get("ascendancyName") or "").lower() == ascendancy.lower()] or cands
        else:
            main = [c for c in cands if not self.N[c].get("ascendancyName")]
            cands = main or cands
        if not cands:
            raise ValueError(f"Nodo '{ref}' non trovato")
        cands.sort(key=lambda c: (self.kind(self.N[c]) not in ("notable", "keystone"), c))
        return cands[0]

    def _walkable(self, class_idx: int, ascendancy: str | None = None):
        own_start = self.class_start.get(class_idx)
        starts = set(self.class_start.values())

        def ok(nid: int) -> bool:
            n = self.N[nid]
            if n.get("isMastery") or n.get("isProxy") or n.get("isBlighted"):
                return False
            if ascendancy is not None:
                return (n.get("ascendancyName") or "") == ascendancy
            if n.get("ascendancyName"):
                return False
            return nid == own_start or nid not in starts
        return ok

    # ---------- ricerca ----------
    def search(self, query: str, kinds: list[str] | None = None, limit: int = 30,
               class_name: str | None = None) -> list[dict]:
        q = query.lower()
        dist = self.distances(class_name) if class_name else {}
        out = []
        for nid, n in self.N.items():
            text = (n.get("name") or "") + " " + " ".join(n.get("stats", []))
            if q in text.lower():
                k = self.kind(n)
                if kinds and k not in kinds:
                    continue
                b = self.brief(nid)
                if dist:
                    b["distance_from_start"] = dist.get(nid)
                out.append(b)
        out.sort(key=lambda b: (b.get("distance_from_start") is None, b.get("distance_from_start") or 0,
                                b["type"] not in ("notable", "keystone")))
        return out[:limit]

    def distances(self, class_name: str, from_nodes: list[int] | None = None) -> dict[int, int]:
        ci = self.class_index(class_name)
        ok = self._walkable(ci)
        seeds = from_nodes or [self.class_start[ci]]
        dist = {s: 0 for s in seeds}
        q = collections.deque(seeds)
        while q:
            u = q.popleft()
            for v in self.adj[u]:
                if v not in dist and ok(v):
                    dist[v] = dist[u] + 1
                    q.append(v)
        return dist

    # ---------- percorsi ----------
    def _connect(self, alloc: set[int], target: int, ok, within: set[int] | None = None) -> list[int]:
        if target in alloc:
            return []
        prev = {a: None for a in alloc}
        q = collections.deque(alloc)
        while q:
            u = q.popleft()
            if u == target:
                break
            for v in self.adj[u]:
                if v not in prev and ok(v) and (within is None or v in within):
                    prev[v] = u
                    q.append(v)
        if target not in prev:
            raise ValueError(f"Nodo {target} ({self.N[target].get('name')}) non raggiungibile")
        path, u = [], target
        while prev[u] is not None:
            path.append(u)
            u = prev[u]
        return path[::-1]

    def plan(self, class_name: str, targets: list, budget: int | None = None,
             allocated: list[int] | None = None, ordered: bool = False) -> dict:
        """Collega i nodi target al minor costo partendo dalla classe (o da nodi gia' allocati).
        ordered=False: ad ogni passo prende il target piu' vicino (greedy).
        ordered=True: rispetta l'ordine dato (utile per il leveling)."""
        ci = self.class_index(class_name)
        ok = self._walkable(ci)
        start = self.class_start[ci]
        alloc = set(allocated or []) | {start}
        tids = [self.resolve(t) for t in targets]
        steps, seq = [], []
        remaining = list(tids)
        while remaining:
            if ordered:
                t = remaining.pop(0)
                p = self._connect(alloc, t, ok)
            else:
                best = None
                for t in remaining:
                    p = self._connect(alloc, t, ok)
                    if best is None or len(p) < len(best[1]):
                        best = (t, p)
                t, p = best
                remaining.remove(t)
            if budget is not None and len(alloc) - 1 + len(p) > budget:
                steps.append({"target": self.N[t].get("name"), "skipped": f"costa {len(p)} punti, oltre il budget"})
                if ordered:
                    break
                continue
            alloc.update(p)
            seq.extend(p)
            steps.append({"target": self.N[t].get("name"), "cost": len(p), "total": len(alloc) - 1})
        return {"class": self.classes[ci]["name"], "points_used": len(alloc) - 1, "nodes": sorted(alloc),
                "allocation_order": seq, "steps": steps, "notables": self.notables(alloc)}

    def ascendancy_plan(self, ascendancy: str, notables: list) -> dict:
        start = self.asc_start.get(ascendancy)
        if start is None:
            raise ValueError(f"Ascendancy {ascendancy} non trovata")
        ok = self._walkable(-1, ascendancy=ascendancy)
        alloc = {start}
        steps = []
        for t in notables:
            tid = self.resolve(t, ascendancy=ascendancy)
            p = self._connect(alloc, tid, ok)
            alloc.update(p)
            steps.append({"target": self.N[tid].get("name"), "cost": len(p), "total": len(alloc) - 1})
        return {"ascendancy": ascendancy, "points_used": len(alloc) - 1, "nodes": sorted(alloc), "steps": steps}

    def ascendancy_nodes(self, ascendancy: str) -> list[dict]:
        out = []
        for nid, n in self.N.items():
            if n.get("ascendancyName") == ascendancy:
                b = self.brief(nid)
                b["connected_to"] = sorted(self.adj[nid])
                out.append(b)
        return out

    def leveling_plan(self, class_name: str, final_nodes: list[int], priority: list,
                      checkpoints: list[dict]) -> list[dict]:
        """Alberi di leveling come sottoinsiemi dell'albero finale.
        checkpoints: [{"label": "Atto 1", "points": 13}, ...]"""
        ci = self.class_index(class_name)
        ok = self._walkable(ci)
        final = set(final_nodes) | {self.class_start[ci]}
        alloc, seq = {self.class_start[ci]}, []
        for t in [self.resolve(x) for x in priority] + sorted(final):
            if t not in final:
                raise ValueError(f"{self.N[t].get('name')} non e' nell'albero finale")
            for nid in self._connect(alloc, t, ok, within=final):
                alloc.add(nid)
                seq.append(nid)
        out, prev = [], set()
        for cp in checkpoints:
            nodes = {self.class_start[ci]} | set(seq[:cp["points"]])
            out.append({"label": cp["label"], "points": min(cp["points"], len(seq)), "nodes": sorted(nodes),
                        "new_notables": [x for x in self.notables(nodes) if x not in prev]})
            prev = set(self.notables(nodes))
        return out

    # ---------- masteries ----------
    def masteries_available(self, nodes: list[int]) -> list[dict]:
        alloc = set(nodes)
        groups = {self.N[a].get("group") for a in alloc if a in self.N}
        out = []
        for nid, n in self.N.items():
            if n.get("isMastery") and n.get("group") in groups:
                near = [self.N[a].get("name") for a in alloc if a in self.N and self.N[a].get("group") == n.get("group")
                        and self.N[a].get("isNotable")]
                if not near:
                    continue
                out.append({"id": nid, "name": n.get("name"), "near": near,
                            "effects": [{"effect": e.get("effect"), "stats": e.get("stats")}
                                        for e in n.get("masteryEffects", [])]})
        return out

    # ---------- descrizione ----------
    def notables(self, nodes) -> list[str]:
        return [self.N[n].get("name") for n in sorted(nodes) if n in self.N
                and (self.N[n].get("isNotable") or self.N[n].get("isKeystone"))]

    def describe(self, nodes: list[int]) -> dict:
        alloc = [n for n in nodes if n in self.N]
        stats = collections.Counter()
        for n in alloc:
            node = self.N[n]
            if not (node.get("isNotable") or node.get("isKeystone") or node.get("isMastery")):
                for s in node.get("stats", []):
                    stats[s] += 1
        return {
            "points_main_tree": len([n for n in alloc if not self.N[n].get("ascendancyName")
                                     and "classStartIndex" not in self.N[n] and not self.N[n].get("isMastery")]),
            "keystones": [self.N[n]["name"] for n in alloc if self.N[n].get("isKeystone")],
            "notables": [self.N[n]["name"] for n in alloc if self.N[n].get("isNotable")
                         and not self.N[n].get("ascendancyName")],
            "ascendancy": [self.N[n]["name"] for n in alloc if self.N[n].get("ascendancyName")
                           and self.N[n].get("isNotable")],
            "small_node_stats": [f"{k}x {s}" for s, k in stats.most_common(40)],
        }


@lru_cache(maxsize=8)
def get_tree(version: str | None = None, flavor: Flavor | None = None) -> Tree:
    return Tree(version, flavor)
