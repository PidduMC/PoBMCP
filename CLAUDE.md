# PoBMCP — note per Claude Code

Server MCP (Python gestito con **uv**, `mcp` FastMCP, stdio) che espone dati e calcoli di Path of Building Community per PoE 1.
L'utente (Marco) scrive in italiano: rispondi in italiano.

## Struttura
- `pobmcp/server.py` — definizione dei tool MCP (entry point: `run_server.py`)
- `pobmcp/tree.py` — albero passivo: parse di `TreeData/<ver>/tree.lua` (cache JSON in `cache/`), ricerca, BFS, `plan`, ascendancy, masteries, leveling
- `pobmcp/gems.py` — parse a regex di `Data/Skills/*.lua`; `check_links` valuta require/exclude (RPN AND/OR/NOT) e `weaponTypes`
- `pobmcp/configopts.py` — opzioni della scheda Configuration da `Modules/ConfigOptions.lua`
- `pobmcp/build.py` — riassunto XML, `build_xml` (creazione da JSON), `set_active`
- `pobmcp/codec.py` — codici PoB (zlib + base64 url-safe), download da pobb.in/pastebin
- `pobmcp/calc.py` + `lua/pob_calc.lua` — calcolo headless: `luajit lua/pob_calc.lua <xml> <out.json>` con cwd = `PathOfBuilding/src`
- `pobmcp/selftest.py` — verifica dell'installazione (`uv run python -m pobmcp.selftest`)
- Ambiente: `pyproject.toml` + `uv sync` (niente requirements.txt). Avvio server: `uv --directory F:\PoBMCP run run_server.py`

## Stato (13/11/2026)
- Testati in sandbox Linux sui dati reali del PoB di Marco (albero 3_29, gemme, ConfigOptions):
  tree/gems/configopts/build/codec funzionano; `plan` riproduce l'albero della build Gladiator Facebreaker.
- **NON ancora testato**: `server.py` con il pacchetto `mcp` reale e soprattutto il **calcolo headless**
  (`calc.py` + `lua/pob_calc.lua`). Primo compito: eseguire `setup.ps1` (uv sync + clone PoB), poi `uv run python -m pobmcp.selftest`,
  e far funzionare il calcolo.

## Cose da verificare per il calcolo headless
- `lua/pob_calc.lua` assume che `PathOfBuilding/src/HeadlessWrapper.lua` esponga `loadBuildFromXML(xml, name)`
  e la variabile globale `build` (con `build.calcsTab.mainOutput`). Controllare il file reale e adattare.
- `package.path`/`package.cpath` puntano a `../runtime/lua` e `../runtime/*.dll`: verificare dove stanno
  le librerie nel repo clonato (lua-utf8 ecc.) e che le DLL siano compatibili con il luajit installato (64 bit).
- Se manca un modulo nativo, valutare stub in Lua prima di `dofile("HeadlessWrapper.lua")`.
- Le opzioni Config sono scritte come `<Config><Input .../></Config>` (formato legacy): verificare che PoB
  le carichi; se usa `<ConfigSet>`, aggiornare `build.build_xml`.
- `Item` di Hide of the Vendigo (3.30) non è ancora nei dati di PoB 3.29: mod in rosso, skill da claw disabilitate.

## Regole di dominio imparate (non dimenticarle)
- Facebreaker = mani nude (`weapon_type="None"`): niente Double Strike, Flicker Strike, Leap Slam, Reave, Blade Flurry.
- Close Combat funziona solo con asce/spade: un supporto incompatibile disabilita TUTTO il gruppo in PoB.
- Usa sempre `gem_check_links` prima di proporre un gruppo di gemme.
- Gli alberi di leveling devono essere sottoinsiemi dell'albero finale (`tree_leveling`).
- In PoB conta solo il bleed più forte: con skill a tanti colpi piccoli (Cyclone) il bleed rende poco.

## Build di riferimento
Gladiator Facebreaker (Sunder + Impale, poi Vendigo + Reave): codice in `builds/gladiator_facebreaker_pob.txt`.
