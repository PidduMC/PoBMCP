"""Avvio del server MCP indipendente dalla cartella corrente (per Claude Desktop / Claude Code)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pobmcp.server import main  # noqa: E402

main()
