# PoBMCP — server MCP per Path of Building (PoE 1)

Dà a Claude (Desktop o Code) gli strumenti per **creare, analizzare e ottimizzare build** usando i dati
e il motore di calcolo di Path of Building Community.

## Strumenti

| Strumento | Cosa fa |
|---|---|
| `pob_status` | Dati disponibili (versioni albero, gemme) e stato del calcolo headless |
| `build_list` | Build salvate in `builds\` e nella cartella Builds di PoB (anche sottocartelle) |
| `build_summary` | Riassunto di una build: **nome salvato**, codice PoB, link pobb.in/pastebin o XML |
| `build_calc` | DPS, vita, EHP, resistenze... calcolati dal motore di PoB (serve LuaJIT) |
| `build_create` | Crea una build da JSON (alberi, skill set, item, config, note) → codice PoB |
| `build_edit` | Modifica una build (gemme, albero, config, item, slot, livello, note) e la salva come variante |
| `build_try` | Applica modifiche, calcola prima/dopo con PoB e restituisce il confronto delle statistiche |
| `build_save` / `build_save_to_pob` | Salva in `builds\` e/o nella cartella Builds di PoB (compare nella lista) |
| `build_code` | Codice di import PoB di una build salvata |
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
cd <cartella del progetto>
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
  `claude mcp add pob -- uv --directory <cartella del progetto> run run_server.py`
  oppure copia `mcp.example.json` in `.mcp.json` (configurazione di progetto) e metti il tuo percorso in `--directory`.
- **Claude Desktop**: copia il contenuto di `claude_desktop_config.example.json` in
  `%APPDATA%\Claude\claude_desktop_config.json`, metti il tuo percorso in `--directory` e riavvia l'app.
  Se Claude Desktop non trova `uv`, metti il percorso completo di `uv.exe` in `command`
  (es. `%USERPROFILE%\\.local\\bin\\uv.exe`).

## Variabili d'ambiente (opzionali)

| Variabile | Predefinito |
|---|---|
| `POB_INSTALL` | `%APPDATA%\Path of Building Community` |
| `POB_SRC` | `<cartella del progetto>\PathOfBuilding\src` |
| `LUAJIT` | `luajit` |
| `POB_TREE_VERSION` | ultima versione `3_xx` trovata |
| `POB_BUILDS` | `Documenti\Path of Building\Builds` |
| `POBMCP_BUILDS` | `<cartella del progetto>\builds` |

I dati vengono letti da `POB_SRC` se esiste, altrimenti dall'installazione di PoB.
Per aggiornare i dati a una nuova lega: `git -C PathOfBuilding pull`.

## Riferirsi alle build per nome

Tutti gli strumenti `build_*` accettano il **nome** di una build salvata (es. `mia_build`,
oppure `Cartella/Nome` per le sottocartelle di PoB): niente codici lunghi in chat.
`skill_set` e `item_set` sono gli **ID** salvati da PoB (li mostra `build_summary`), `spec` è la posizione dell'albero.

## Esempio di richiesta a Claude

> "Prendi questo pobb.in, calcola il DPS contro un Pinnacle boss con 100 secondi di War of Attrition
> e prova 3 alternative per il sesto link di Sunder: tieni la migliore e salvala in PoB."

## Agente per Claude Code
In `.claude/agents/pob-build-architect.md` c'e' un agente con le regole per generare build
(salvataggi, verifiche con PoB, checklist di mana/resistenze/difese, leveling, note colorate).
Claude Code lo usa da solo quando chiedi una build, o puoi chiederlo per nome.
Le impostazioni personali (lingua, cartella delle build, build da non sovrascrivere) vanno in
`CLAUDE.local.md` nella cartella del progetto: il file e' in `.gitignore`. Esempio:

```markdown
# Impostazioni locali
- Lingua: italiano.
- Versione di gioco: 3.30.
- Cartella delle build finite: C:\Users\<utente>\Documents\Path of Building\Builds\3.30
- Build da non sovrascrivere mai: MiaBuild.xml
```
