"""Rilevamento del 'flavor' di Path of Building: PoE 1 (PoB1) o PoE 2 (PoB2)."""
from __future__ import annotations

import re
from enum import Enum


class Flavor(str, Enum):
    POB1 = "pob1"
    POB2 = "pob2"


# --- rilevamento dal contenuto XML ---
_ROOT_RE = re.compile(r"<(PathOfBuilding2?)\b", re.S)


def detect_xml(xml: str) -> Flavor:
    """Rileva il flavor dall'XML: <PathOfBuilding2> = POB2, <PathOfBuilding> = POB1."""
    m = _ROOT_RE.search(xml[:500])
    if m and m.group(1) == "PathOfBuilding2":
        return Flavor.POB2
    return Flavor.POB1


# --- rilevamento dalla versione dell'albero ---
def detect_tree_version(ver: str) -> Flavor:
    """Versioni 0_x / legion = POB2, versioni 3_xx = POB1."""
    if ver.startswith("0_") or ver in ("legion",):
        return Flavor.POB2
    return Flavor.POB1
