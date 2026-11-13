"""Percorsi e impostazioni. Tutto si puo' sovrascrivere con variabili d'ambiente."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Installazione di Path of Building Community (dati di albero e gemme)
POB_INSTALL = Path(os.environ.get(
    "POB_INSTALL",
    Path.home() / "AppData" / "Roaming" / "Path of Building Community"))

# Sorgenti di PoB clonati da GitHub (servono per il calcolo headless).
# setup.ps1 li clona in <ROOT>\PathOfBuilding
POB_SRC = Path(os.environ.get("POB_SRC", ROOT / "PathOfBuilding" / "src"))

# Interprete LuaJIT per il calcolo headless
def _find_luajit() -> str:
    env = os.environ.get("LUAJIT")
    if env:
        return env
    import shutil
    if shutil.which("luajit"):
        return "luajit"
    # Percorso tipico di winget (DEVCOM.LuaJIT)
    candidate = Path.home() / "AppData" / "Local" / "Programs" / "LuaJIT" / "bin" / "luajit.exe"
    if candidate.is_file():
        return str(candidate)
    return "luajit"

LUAJIT = _find_luajit()

CACHE_DIR = Path(os.environ.get("POBMCP_CACHE", ROOT / "cache"))


def data_root() -> Path:
    """Cartella con TreeData/ e Data/: preferisce i sorgenti clonati (piu' aggiornati)."""
    if (POB_SRC / "TreeData").is_dir() and (POB_SRC / "Data" / "Skills").is_dir():
        return POB_SRC
    return POB_INSTALL


def tree_versions() -> list[str]:
    td = data_root() / "TreeData"
    vers = [p.name for p in td.iterdir() if p.is_dir() and (p / "tree.lua").is_file()] if td.is_dir() else []

    def key(v: str):
        parts = v.split("_")
        try:
            return (0, [int(x) for x in parts if x.isdigit()], v)
        except ValueError:
            return (1, [], v)
    # solo versioni PoE1 "3_xx" (esclude ruthless/alternate)
    vers = [v for v in vers if v.replace("_", "").isdigit()]
    return sorted(vers, key=key)


def default_tree_version() -> str:
    env = os.environ.get("POB_TREE_VERSION")
    if env:
        return env
    vers = tree_versions()
    if not vers:
        raise FileNotFoundError(f"Nessun TreeData trovato in {data_root()}")
    return vers[-1]

# Cartella delle build salvate di PoB: i file .xml messi qui compaiono nella lista "Builds" di PoB
POB_BUILDS = Path(os.environ.get("POB_BUILDS", Path.home() / "Documents" / "Path of Building" / "Builds"))

# Copie locali delle build generate
BUILDS_DIR = Path(os.environ.get("POBMCP_BUILDS", ROOT / "builds"))
