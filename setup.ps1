# Installazione di PoBMCP con uv.  Da F:\PoBMCP:
#   powershell -ExecutionPolicy Bypass -File .\setup.ps1
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

Write-Host "== 1. Ambiente Python (uv) ==" -ForegroundColor Cyan
if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    throw "uv non trovato nel PATH. Installalo con:  powershell -c `"irm https://astral.sh/uv/install.ps1 | iex`""
}
uv python install 3.12
uv sync          # crea .venv e uv.lock con le dipendenze di pyproject.toml

Write-Host "== 2. Sorgenti di Path of Building (per il calcolo headless) ==" -ForegroundColor Cyan
if (-not (Test-Path .\PathOfBuilding\src\HeadlessWrapper.lua)) {
    git clone --depth 1 https://github.com/PathOfBuildingCommunity/PathOfBuilding.git
} else {
    git -C PathOfBuilding pull --ff-only
}

Write-Host "== 3. LuaJIT ==" -ForegroundColor Cyan
$lj = Get-Command luajit -ErrorAction SilentlyContinue
if ($lj) {
    Write-Host "LuaJIT trovato: $($lj.Source)"
} else {
    Write-Warning @"
LuaJIT non trovato nel PATH. Serve per calcolare DPS/difese.
Installalo (64 bit), poi riapri il terminale. Ad esempio:
  scoop install luajit      (se usi scoop e il pacchetto e' disponibile)
  oppure scarica/compila luajit.exe e imposta la variabile d'ambiente LUAJIT con il suo percorso
Il resto del server (albero, gemme, codici PoB) funziona anche senza.
"@
}

Write-Host "== 4. Verifica ==" -ForegroundColor Cyan
uv run python -m pobmcp.selftest

Write-Host ""
Write-Host "Claude Code:    claude mcp add pob -- uv --directory $PSScriptRoot run run_server.py" -ForegroundColor Green
Write-Host "Claude Desktop: vedi claude_desktop_config.example.json" -ForegroundColor Green
