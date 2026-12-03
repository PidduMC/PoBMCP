# PoBMCP — note per Claude Code

Server MCP (Python gestito con **uv**, `mcp` FastMCP, stdio) che espone dati e calcoli di Path of Building Community per PoE 1 e PoE 2.
Rispondi nella lingua dell'utente. Impostazioni personali (lingua, cartelle, build da non toccare): leggi
`CLAUDE.local.md` se esiste (e' in `.gitignore`, ognuno ha il suo).
Per generare o modificare build usa l'agente `pob-build-architect` (`.claude/agents/`).

## Struttura
- `pobmcp/server.py` — definizione dei tool MCP (entry point: `run_server.py`)
- `pobmcp/flavor.py` — enum `Flavor` (POB1/POB2) e rilevamento automatico da XML / versione albero
- `pobmcp/config.py` — percorsi e impostazioni per PoB1 e PoB2 (tutto sovrascrivibile con variabili d'ambiente, vedi README)
- `pobmcp/tree.py` — albero passivo: parse di `TreeData/<ver>/tree.lua` (cache JSON in `cache/`), ricerca, BFS, `plan`, ascendancy, masteries, leveling
- `pobmcp/gems.py` — parse a regex di `Data/Skills/*.lua`; `check_links` valuta require/exclude (RPN AND/OR/NOT) e `weaponTypes`
- `pobmcp/configopts.py` — opzioni della scheda Configuration da `Modules/ConfigOptions.lua`
- `pobmcp/build.py` — riassunto XML, `build_xml` (creazione da JSON), `set_active`, `apply_edits` (operazioni
  set_gems/add_group/remove_group/set_tree/edit_tree/set_config/set_item/equip/set_level/set_active/set_notes), `compare`
- `pobmcp/store.py` — archivio build: `resolve` (nome/percorso/codice/link/XML), `list_builds`, `save`
- `pobmcp/codec.py` — codici PoB (zlib + base64 url-safe), download da pobb.in/pastebin
- `pobmcp/calc.py` + `lua/pob_calc.lua` — calcolo headless: `luajit lua/pob_calc.lua <xml> <out.json>` con cwd = `PathOfBuilding/src` (o `PathOfBuilding2/src` per PoE 2)
- `pobmcp/selftest.py` — verifica dell'installazione (`uv run python -m pobmcp.selftest`)
- Ambiente: `pyproject.toml` + `uv sync`. Avvio server: `uv --directory <cartella del progetto> run run_server.py`

## Note tecniche
- In `build_calc` / `set_active`: `spec` = posizione dell'albero, `skill_set`/`item_set` = ID salvati da PoB
  (l'ordine degli item set nel file puo' essere diverso dagli ID: non usare la posizione).
- Dopo modifiche al codice il server MCP va riavviato (riconnettere il server in Claude).
- Config: `set_config` scrive `<Input>` dentro il ConfigSet attivo se esiste, altrimenti direttamente in `<Config>`
  (PoB li carica entrambi, vedi ConfigTab:Load).
- LuaJIT: preso da `LUAJIT`, dal PATH o dal percorso tipico di winget (`%LOCALAPPDATA%\Programs\LuaJIT\bin`).
- Il calcolo headless usa `HeadlessWrapper.lua` (`loadBuildFromXML`, variabile globale
  `build`, `build.calcsTab.mainOutput`): se PoB cambia queste API, va adattato `lua/pob_calc.lua`.
  Lo stesso script Lua funziona sia con PoB1 che con PoB2 (cwd diverso, selezionato automaticamente dal flavor XML).
- Nuova lega: `git -C PathOfBuilding pull` (PoE 1) o `git -C PathOfBuilding2 pull` (PoE 2) aggiorna albero, gemme e unici; svuotare `cache/` se l'albero cambia.
- PoE 2: i sorgenti di PoB2 vanno in `PathOfBuilding2/` (branch dev). I tree version sono `0_1`..`0_5` e `legion`.
  Variabili d'ambiente: `POB2_SRC`, `POB2_INSTALL`, `POB2_BUILDS`, `POB2_TREE_VERSION`.
  I tool MCP accettano `flavor="pob2"` per albero/gemme/config; le build vengono rilevate automaticamente dal tag XML radice (`<PathOfBuilding2>`).

## Regole di dominio imparate (non dimenticarle)
- Mani nude (Facebreaker, Doryani's Fist): niente skill che richiedono armi specifiche
  (Double Strike, Flicker Strike, Leap Slam, Reave, Blade Flurry).
- Close Combat funziona solo con asce/spade: un supporto incompatibile disabilita TUTTO il gruppo in PoB.
- Usa sempre `gem_check_links` prima di proporre un gruppo di gemme.
- Gli alberi di leveling devono essere sottoinsiemi dell'albero finale (`tree_leveling`).
- In PoB conta solo il bleed piu' forte: con skill a tanti colpi piccoli (Cyclone) il bleed rende poco.
  I veleni invece si sommano tutti.
- Altre regole (Vendigo, Perfect Agony, Glancing Blows, mana, rigenerazione...) sono nell'agente
  `pob-build-architect`.
