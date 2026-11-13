"""Calcolo delle statistiche eseguendo Path of Building in modalita' headless con LuaJIT."""
from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from . import config

RUNNER = config.ROOT / "lua" / "pob_calc.lua"

KEY_STATS = [
    "CombinedDPS", "TotalDPS", "TotalDot", "BleedDPS", "IgniteDPS", "PoisonDPS", "ImpaleDPS",
    "WithBleedDPS", "WithImpaleDPS", "CullingDPS", "AverageDamage", "AverageHit", "Speed", "HitChance",
    "CritChance", "CritMultiplier", "AreaOfEffectRadiusMetres",
    "Life", "LifeUnreserved", "EnergyShield", "Mana", "ManaUnreserved", "TotalEHP",
    "Armour", "Evasion", "PhysicalDamageReduction", "BlockChance", "SpellBlockChance",
    "SpellSuppressionChance", "FireResist", "ColdResist", "LightningResist", "ChaosResist",
    "PhysicalMaximumHitTaken", "FireMaximumHitTaken", "ColdMaximumHitTaken",
    "LightningMaximumHitTaken", "ChaosMaximumHitTaken", "LifeRegenRecovery", "LifeLeechGainRate",
    "MovementSpeedMod", "Str", "Dex", "Int", "ReqStr", "ReqDex", "ReqInt",
]


def status() -> dict:
    lj = shutil.which(config.LUAJIT) or (config.LUAJIT if Path(config.LUAJIT).is_file() else None)
    hw = config.POB_SRC / "HeadlessWrapper.lua"
    return {"luajit": lj, "pob_src": str(config.POB_SRC), "headless_wrapper": hw.is_file(),
            "ready": bool(lj) and hw.is_file()}


def calc(xml: str, full: bool = False, timeout: int = 180) -> dict:
    st = status()
    if not st["ready"]:
        return {"error": "Calcolo headless non configurato. Esegui setup.ps1 (serve LuaJIT e i sorgenti di PoB).",
                "status": st}
    with tempfile.TemporaryDirectory() as td:
        xp, op = Path(td) / "build.xml", Path(td) / "out.json"
        xp.write_text(xml, encoding="utf-8")
        p = subprocess.run([st["luajit"], str(RUNNER), str(xp), str(op)], cwd=str(config.POB_SRC),
                           capture_output=True, text=True, timeout=timeout)
        if not op.is_file():
            return {"error": "PoB headless non ha prodotto risultati", "returncode": p.returncode,
                    "stderr": p.stderr[-3000:], "stdout": p.stdout[-2000:]}
        raw = json.loads(op.read_text(encoding="utf-8"))
    out = {k[4:]: v for k, v in raw.items() if k.startswith("out.")}
    res = {k: v for k, v in raw.items() if not k.startswith("out.")}
    res["stats"] = {k: out[k] for k in KEY_STATS if k in out}
    if full:
        res["all_stats"] = out
    return res
