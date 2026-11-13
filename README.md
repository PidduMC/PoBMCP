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

### Prerequisiti

| Cosa | Come installare | Note |
|---|---|---|
| **[uv](https://docs.astral.sh/uv/)** | `winget install astral-sh.uv` oppure `irm https://astral.sh/uv/install.ps1 \| iex` | Gestisce Python, dipendenze e virtualenv |
| **git** | `winget install Git.Git` | Per clonare i sorgenti di PoB |
| **LuaJIT 64 bit** | `winget install DEVCOM.LuaJIT` | Serve solo per il calcolo headless (DPS, EHP...). Il resto funziona senza |

> **Nota su LuaJIT:** dopo l'installazione via winget il percorso
> `%LOCALAPPDATA%\Programs\LuaJIT\bin` viene aggiunto al PATH utente. Se il server non lo trova
> (es. sessione aperta prima dell'installazione), viene cercato automaticamente in quel percorso.
> In alternativa puoi impostare la variabile d'ambiente `LUAJIT` con il percorso completo di `luajit.exe`.

### Setup

```powershell
cd F:\PoBMCP
powershell -ExecutionPolicy Bypass -File .\setup.ps1
```

Lo script:
1. Esegue `uv sync` (crea `.venv` e `uv.lock` da `pyproject.toml`, installa Python se necessario)
2. Clona i sorgenti di PoB in `PathOfBuilding\` (servono per `HeadlessWrapper.lua` e hanno i dati più aggiornati)
3. Esegue `uv run python -m pobmcp.selftest` per verificare che tutto funzioni

### Patch dei sorgenti di PoB

Il PoB Community usa un fork di LuaJIT che supporta operatori compound (`+=`, `..=`).
Con il LuaJIT standard questi causano errori di sintassi. Lo script `setup.ps1` clona i sorgenti
così come sono; se il selftest segnala errori di parsing Lua, correggi manualmente le poche occorrenze:

```lua
-- Errore:  count += 1          → count = count + 1
-- Errore:  url ..= "/foo"      → url = url .. "/foo"
```

I file coinvolti (alla data del commit attuale di PoB) sono:
- `PathOfBuilding/src/Modules/Main.lua` (1 occorrenza di `+=`)
- `PathOfBuilding/src/Classes/CompareBuySimilar.lua` (2 occorrenze di `..=`)

### Comandi utili

- `uv sync` — crea/aggiorna l'ambiente
- `uv add <pacchetto>` — aggiunge una dipendenza
- `uv run python -m pobmcp.selftest` — verifica che tutto funzioni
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
| `LUAJIT` | `luajit` (cerca anche in `%LOCALAPPDATA%\Programs\LuaJIT\bin`) |
| `POB_TREE_VERSION` | ultima versione `3_xx` trovata |
| `POB_BUILDS` | `Documenti\Path of Building\Builds` |

I dati vengono letti da `POB_SRC` se esiste, altrimenti dall'installazione di PoB.
Per aggiornare i dati a una nuova lega: `git -C PathOfBuilding pull`.

## Esempio di richiesta a Claude

> "Prendi questo pobb.in, calcola il DPS contro un Pinnacle boss con 100 secondi di War of Attrition
> e prova 3 alternative per il sesto link di Sunder: tieni la migliore e salvala in PoB."
