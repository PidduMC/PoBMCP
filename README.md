# PoBMCP — server MCP per Path of Building (PoE 1)

Dà a Claude (Desktop o Code) gli strumenti per **creare, analizzare e ottimizzare build** usando i dati
e il motore di calcolo di Path of Building Community.

## Strumenti

| Strumento | Cosa fa |
|---|---|
| `pob_status` | Dati disponibili (versioni albero, gemme) e stato del calcolo headless |
| `build_summary` | Riassunto di una build da codice PoB, link pobb.in/pastebin o XML |
| `build_calc` | DPS, vita, EHP, resistenze... calcolati dal motore di PoB (serve LuaJIT) |
| `build_create` | Crea una build da JSON (alberi, skill set, item, config, note) → codice PoB |
| `build_save_to_pob` | Salva la build nella cartella Builds di PoB (compare nella lista) |
| `build_decode` / `build_encode` | Codice PoB ↔ XML |
| `tree_classes` | Classi/ascendancy con gli id da usare negli alberi |
| `tree_search` | Cerca nodi per nome o statistica, ordinati per distanza dalla classe |
| `tree_plan` | Percorso minimo per collegare i notable voluti (con budget di punti) |
| `tree_ascendancy` | Nodi dell'ascendancy e percorso per i notable scelti |
| `tree_masteries` | Masteries allocabili e relative opzioni |
| `tree_describe` | Riassunto di un albero (keystone, notable, somma nodi piccoli) |
| `tree_leveling` | Alberi di leveling come sottoinsiemi dell'albero finale (mai respec) |
| `gem_info` / `gem_search` | Colore, livello, tipi, armi utilizzabili delle gemme |
| `gem_check_links` | Verifica skill + supporti + arma (trova i supporti che disabilitano il gruppo) |
| `config_options` | Nomi delle opzioni della scheda Configuration (Boss, Impale, War of Attrition...) |

## Installazione (Windows)

Prerequisiti: [uv](https://docs.astral.sh/uv/) e git (Python lo installa uv). Per il calcolo dei numeri serve
anche **LuaJIT 64 bit** nel PATH (oppure la variabile `LUAJIT` con il percorso di `luajit.exe`).

```powershell
cd F:\PoBMCP
powershell -ExecutionPolicy Bypass -File .\setup.ps1
```

Lo script esegue `uv sync` (crea `.venv` e `uv.lock` da `pyproject.toml`), clona i sorgenti di PoB in
`PathOfBuilding\` (servono per `HeadlessWrapper.lua` e hanno i dati più aggiornati) ed esegue
`uv run python -m pobmcp.selftest`.

Comandi utili:
- `uv sync` — crea/aggiorna l'ambiente
- `uv add <pacchetto>` — aggiunge una dipendenza
- `uv run python -m pobmcp.selftest` — verifica
- `uv run run_server.py` — avvia il server a mano (stdio)

### Collegarlo a Claude
- **Claude Code**: da questa cartella esegui
  `claude mcp add pob -- uv --directory F:\PoBMCP run run_server.py`
  oppure copia `mcp.example.json` in `.mcp.json` (configurazione di progetto).
- **Claude Desktop**: copia il contenuto di `claude_desktop_config.example.json` in
  `%APPDATA%\Claude\claude_desktop_config.json` e riavvia l'app.
  Se Claude Desktop non trova `uv`, metti il percorso completo di `uv.exe` in `command`
  (es. `C:\\Users\\marco\\.local\\bin\\uv.exe`).

## Variabili d'ambiente (opzionali)

| Variabile | Predefinito |
|---|---|
| `POB_INSTALL` | `%APPDATA%\Path of Building Community` |
| `POB_SRC` | `F:\PoBMCP\PathOfBuilding\src` |
| `LUAJIT` | `luajit` |
| `POB_TREE_VERSION` | ultima versione `3_xx` trovata |
| `POB_BUILDS` | `Documenti\Path of Building\Builds` |

I dati vengono letti da `POB_SRC` se esiste, altrimenti dall'installazione di PoB.
Per aggiornare i dati a una nuova lega: `git -C PathOfBuilding pull`.

## Esempio di richiesta a Claude

> "Prendi questo pobb.in, calcola il DPS contro un Pinnacle boss con 100 secondi di War of Attrition
> e prova 3 alternative per il sesto link di Sunder: tieni la migliore e salvala in PoB."
