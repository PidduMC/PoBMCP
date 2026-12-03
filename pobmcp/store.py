"""Archivio delle build: risolve un riferimento (nome, percorso, codice, link, XML) e salva le varianti."""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path

from . import codec, config
from .flavor import Flavor, detect_xml

_CODE_RE = re.compile(r"^[A-Za-z0-9_\-+/=\s]{200,}$")

# Prefisso per le build create dal server MCP (rende riconoscibili le build generate)
MCP_PREFIX = "mcp_"


def _safe_name(name: str) -> str:
    name = re.sub(r'[<>:"/\\|?*]', "_", name).strip()
    return name[:-4] if name.lower().endswith(".xml") else (name or "build")


def _folders() -> list[tuple[str, Path]]:
    folders = [("pobmcp", config.BUILDS_DIR), ("pob", config.POB_BUILDS)]
    if config.POB2_BUILDS.is_dir():
        folders.append(("pob2", config.POB2_BUILDS))
    return folders


def list_builds(query: str = "") -> list[dict]:
    """Build salvate nella cartella builds\\ del server (xml e txt con codice) e nelle cartelle Builds di PoB/PoB2."""
    q = query.lower()
    out = []
    for where, folder in _folders():
        if not folder.is_dir():
            continue
        patterns = ["*.xml", "*.txt"] if where == "pobmcp" else ["**/*.xml"]
        for pat in patterns:
            for p in folder.glob(pat):
                rel = p.relative_to(folder).with_suffix("").as_posix()
                if q and q not in rel.lower():
                    continue
                out.append({"name": rel, "where": where, "file": str(p), "size": p.stat().st_size,
                            "modified": datetime.fromtimestamp(p.stat().st_mtime).strftime("%Y-%m-%d %H:%M")})
    return sorted(out, key=lambda b: b["modified"], reverse=True)


def _read_file(p: Path) -> str:
    text = p.read_text(encoding="utf-8").strip()
    return text if text.startswith("<") else codec.decode(text)


def find_file(name: str) -> Path | None:
    p = Path(name)
    if p.is_absolute() and p.is_file():
        return p
    stem = name.strip().replace("\\", "/")
    stem = (stem[:-4] if stem.lower().endswith((".xml", ".txt")) else stem).lower()
    # 1) corrispondenza esatta (preferisci l'XML in builds/, poi PoB)
    for _, folder in _folders():
        for ext in (".xml", ".txt"):
            c = folder / (stem + ext)
            if c.is_file():
                return c
    # 2) corrispondenza sul nome senza maiuscole/minuscole, poi parziale
    allb = list_builds()
    for b in allb:
        if b["name"].lower() == stem or Path(b["name"]).name.lower() == stem:
            return Path(b["file"])
    partial = [b for b in allb if stem in b["name"].lower()]
    if len(partial) == 1:
        return Path(partial[0]["file"])
    if len(partial) > 1:
        raise ValueError(f"'{name}' e' ambiguo: {[b['name'] for b in partial][:10]}")
    return None


def resolve(ref: str) -> str:
    """Accetta: XML, codice PoB, link pobb.in/pastebin, percorso di file, nome di una build salvata."""
    s = ref.strip()
    if s.startswith("<"):
        return s
    if s.startswith("http"):
        return codec.decode(s)
    if len(s) > 200 and _CODE_RE.match(s) and "." not in s[-5:]:
        return codec.decode(s)
    p = find_file(s)
    if p is None:
        raise ValueError(f"Build '{ref}' non trovata. Usa build_list per vedere quelle salvate.")
    return _read_file(p)


def _major_version(xml: str) -> str | None:
    """Estrae la versione major dalla treeVersion del primo Spec nell'XML (es. '3_30' → '3.30', '0_5' → '0.5').
    Restituisce None se non trovata."""
    try:
        root = ET.fromstring(xml)
        tree_el = root.find("Tree")
        if tree_el is not None:
            spec = tree_el.find("Spec")
            if spec is not None:
                tv = spec.get("treeVersion", "")
                if tv:
                    return tv.replace("_", ".")
    except ET.ParseError:
        pass
    return None


def ensure_mcp_prefix(name: str) -> str:
    """Aggiunge il prefisso MCP se non gia' presente (gestisce anche sottocartelle)."""
    # Separa eventuale sottocartella dal nome
    parts = name.replace("\\", "/").rsplit("/", 1)
    basename = parts[-1] if len(parts) > 1 else parts[0]
    prefix_path = parts[0] + "/" if len(parts) > 1 else ""
    if not basename.lower().startswith(MCP_PREFIX) and not basename.lower().startswith("tmp_"):
        basename = MCP_PREFIX + basename
    return prefix_path + basename


def save(xml: str, name: str, to_pob: bool = False) -> dict:
    """Salva nella cartella builds/ del server. Con to_pob salva anche nella cartella di PoB (1 o 2 in base al flavor).
    Le build vengono salvate in una sottocartella con la versione major (es. 3.30/, 0.5/) e con prefisso 'mcp_'."""
    name = _safe_name(name)
    name = ensure_mcp_prefix(name)
    config.BUILDS_DIR.mkdir(parents=True, exist_ok=True)
    p = config.BUILDS_DIR / f"{name}.xml"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(xml, encoding="utf-8")
    res = {"saved": str(p), "name": name}
    if to_pob:
        flavor = detect_xml(xml)
        pob_dir = config.pob_builds(flavor)
        version = _major_version(xml)
        if version:
            pob_dir = pob_dir / version
        q = pob_dir / f"{name}.xml"
        q.parent.mkdir(parents=True, exist_ok=True)
        q.write_text(xml, encoding="utf-8")
        res["saved_to_pob"] = str(q)
        if version:
            res["version_folder"] = version
    return res
