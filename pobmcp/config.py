"""Percorsi e impostazioni. Tutto si puo' sovrascrivere con variabili d'ambiente."""
import os
from pathlib import Path

from .flavor import Flavor, detect_tree_version

ROOT = Path(__file__).resolve().parent.parent

# ---- PoB1 (PoE 1) ----
POB_INSTALL = Path(os.environ.get(
    "POB_INSTALL",
    Path.home() / "AppData" / "Roaming" / "Path of Building Community"))

POB_SRC = Path(os.environ.get("POB_SRC", ROOT / "PathOfBuilding" / "src"))

# ---- PoB2 (PoE 2) ----
POB2_INSTALL = Path(os.environ.get(
    "POB2_INSTALL",
    Path.home() / "AppData" / "Roaming" / "Path of Building Community 2"))

POB2_SRC = Path(os.environ.get("POB2_SRC", ROOT / "PathOfBuilding2" / "src"))

# ---- LuaJIT ----
def _find_luajit() -> str:
    env = os.environ.get("LUAJIT")
    if env:
        return env
    import shutil
    if shutil.which("luajit"):
        return "luajit"
    candidate = Path.home() / "AppData" / "Local" / "Programs" / "LuaJIT" / "bin" / "luajit.exe"
    if candidate.is_file():
        return str(candidate)
    return "luajit"

LUAJIT = _find_luajit()

CACHE_DIR = Path(os.environ.get("POBMCP_CACHE", ROOT / "cache"))


def _pob_src(flavor: Flavor) -> Path:
    return POB2_SRC if flavor == Flavor.POB2 else POB_SRC


def _pob_install(flavor: Flavor) -> Path:
    return POB2_INSTALL if flavor == Flavor.POB2 else POB_INSTALL


def data_root(flavor: Flavor = Flavor.POB1) -> Path:
    """Cartella con TreeData/ e Data/: preferisce i sorgenti clonati (piu' aggiornati)."""
    src = _pob_src(flavor)
    if (src / "TreeData").is_dir() and (src / "Data" / "Skills").is_dir():
        return src
    inst = _pob_install(flavor)
    if (inst / "TreeData").is_dir():
        return inst
    # fallback: se il flavor richiesto non ha dati, ritorna comunque il path sorgente
    return src


def tree_versions(flavor: Flavor = Flavor.POB1) -> list[str]:
    td = data_root(flavor) / "TreeData"
    vers = [p.name for p in td.iterdir() if p.is_dir() and (p / "tree.lua").is_file()] if td.is_dir() else []

    def key(v: str):
        parts = v.split("_")
        try:
            return (0, [int(x) for x in parts if x.isdigit()], v)
        except ValueError:
            return (1, [], v)
    # filtra per flavor; per PoB1 escludi varianti (ruthless, alternate)
    if flavor == Flavor.POB1:
        vers = [v for v in vers if detect_tree_version(v) == flavor and v.replace("_", "").isdigit()]
    else:
        vers = [v for v in vers if detect_tree_version(v) == flavor]
    return sorted(vers, key=key)


def default_tree_version(flavor: Flavor = Flavor.POB1) -> str:
    env = os.environ.get("POB_TREE_VERSION" if flavor == Flavor.POB1 else "POB2_TREE_VERSION")
    if env:
        return env
    vers = tree_versions(flavor)
    if not vers:
        raise FileNotFoundError(f"Nessun TreeData trovato in {data_root(flavor)} per {flavor.value}")
    return vers[-1]


def available_flavors() -> list[Flavor]:
    """Quali flavor hanno dati disponibili."""
    out = []
    for fl in Flavor:
        td = data_root(fl) / "TreeData"
        if td.is_dir() and any(td.iterdir()):
            out.append(fl)
    return out


# ---- Cartelle build ----
POB_BUILDS = Path(os.environ.get("POB_BUILDS", Path.home() / "Documents" / "Path of Building" / "Builds"))
POB2_BUILDS = Path(os.environ.get("POB2_BUILDS", Path.home() / "Documents" / "Path of Building 2" / "Builds"))

BUILDS_DIR = Path(os.environ.get("POBMCP_BUILDS", ROOT / "builds"))


def pob_builds(flavor: Flavor = Flavor.POB1) -> Path:
    return POB2_BUILDS if flavor == Flavor.POB2 else POB_BUILDS
