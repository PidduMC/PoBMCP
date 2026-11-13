"""Codifica/decodifica dei codici di import di Path of Building (zlib + base64 URL-safe)."""
import base64
import re
import urllib.request
import zlib


def decode(code: str) -> str:
    """Codice PoB -> XML. Accetta anche link pobb.in / pastebin (scarica il raw)."""
    code = code.strip()
    if code.startswith("http"):
        code = fetch_code(code)
    code = code.replace("+", "-").replace("/", "_")
    code += "=" * (-len(code) % 4)
    return zlib.decompress(base64.urlsafe_b64decode(code)).decode("utf-8")


def encode(xml: str) -> str:
    """XML -> codice PoB importabile."""
    return base64.urlsafe_b64encode(zlib.compress(xml.encode("utf-8"), 9)).decode()


def fetch_code(url: str) -> str:
    url = url.strip().rstrip("/")
    m = re.match(r"https?://pobb\.in/(?:u/[^/]+/)?([\w-]+)", url)
    if m:
        raw = f"https://pobb.in/{m.group(1)}/raw"
    else:
        m = re.match(r"https?://pastebin\.com/(?:raw/)?(\w+)", url)
        raw = f"https://pastebin.com/raw/{m.group(1)}" if m else url
    req = urllib.request.Request(raw, headers={"User-Agent": "PoBMCP/1.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read().decode("utf-8").strip()
