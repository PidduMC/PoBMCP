# PoBMCP — server MCP per Path of Building (PoE 1 e PoE 2)

Dà a Claude (Desktop, Code o claude.ai) gli strumenti per **creare, analizzare e ottimizzare build**
usando i dati e il motore di calcolo di Path of Building Community, sia per Path of Exile 1 che per
Path of Exile 2.

## Strumenti

| Strumento | Cosa fa |
|---|---|
| `pob_status` | Dati disponibili (versioni albero, gemme) e stato del calcolo headless |
| `build_list` | Build salvate in `builds\` e nelle cartelle Builds di PoB/PoB2 (anche sottocartelle) |
| `build_summary` | Riassunto di una build: **nome salvato**, codice PoB, link pobb.in/pastebin o XML |
| `build_calc` | DPS, vita, EHP, resistenze... calcolati dal motore di PoB (serve LuaJIT) |
| `build_create` | Crea una build da JSON (alberi, skill set, item, config, note) → codice PoB |
| `build_edit` | Modifica una build (gemme, albero, config, item, slot, livello, note) e la salva come variante |
| `build_try` | Applica modifiche, calcola prima/dopo con PoB e restituisce il confronto delle statistiche |
| `build_save` / `build_save_to_pob` | Salva in `builds\` e/o nella cartella Builds di PoB/PoB2 (compare nella lista) |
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

Tutti i tool dell'albero, delle gemme e della config accettano `flavor="pob2"` per usare i dati di
PoE 2 (default: `"pob1"`). Le build vengono rilevate automaticamente dal tag XML radice.

## Installazione (Windows)

### 1. Prerequisiti

**uv** (gestore pacchetti Python):
```powershell
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
```

**git**: https://git-scm.com/download/win (oppure `winget install Git.Git`).

**LuaJIT 64 bit** (opzionale — serve solo per il calcolo DPS/difese con `build_calc` e
`build_try`; tutto il resto funziona senza):
```powershell
winget install DEVCOM.LuaJIT
```
Dopo l'installazione **riapri il terminale** perché venga aggiunto al PATH.

Se `winget` non è disponibile o preferisci l'installazione manuale:
1. Scarica il binario 64 bit da https://luajit.org/download.html.
2. Estrai la cartella (es. `C:\LuaJIT`).
3. Aggiungi la cartella contenente `luajit.exe` al PATH di sistema:
   **Impostazioni → Sistema → Variabili d'ambiente → Path → Nuovo** → incolla il percorso.
4. Riapri il terminale.

Verifica:
```powershell
luajit -v
# LuaJIT 2.1.x -- Copyright ...
```
In alternativa puoi impostare la variabile d'ambiente `LUAJIT` con il percorso completo di
`luajit.exe` senza modificare il PATH.

> **Nota su Python**: `uv` gestisce una copia di Python isolata nella cartella `.venv` del progetto.
> Non modifica, sovrascrive o interferisce con eventuali installazioni Python già presenti nel
> sistema. Puoi avere Python 3.8, 3.11, Anaconda o qualsiasi altra versione — `uv` non le tocca.

### 2. Setup

```powershell
git clone <repo-url> PoBMCP
cd PoBMCP
powershell -ExecutionPolicy Bypass -File .\setup.ps1
```

Lo script:
1. Installa Python 3.12 in un ambiente isolato e le dipendenze (`uv sync`).
2. Clona i sorgenti di PoB (PoE 1) in `PathOfBuilding\` — servono per i dati (albero, gemme,
   uniche) e per il calcolo headless (`HeadlessWrapper.lua`).
3. Clona i sorgenti di PoB2 (PoE 2, branch `dev`) in `PathOfBuilding2\` — opzionale, stesso
   scopo per PoE 2.
4. Verifica che LuaJIT sia raggiungibile.
5. Esegue il selftest (`uv run python -m pobmcp.selftest`).

> **Nota importante**: le cartelle `PathOfBuilding\` e `PathOfBuilding2\` clonate dallo script
> contengono solo i **sorgenti** di PoB (dati dell'albero, gemme, uniche e lo script per il
> calcolo headless). **Non sono installazioni usabili come app desktop.** Per aprire e visualizzare
> le build graficamente serve comunque l'app
> [Path of Building Community](https://github.com/PathOfBuildingCommunity/PathOfBuilding/releases)
> installata separatamente. Le build create dal server MCP vengono salvate direttamente nella
> cartella Builds dell'app desktop, così compaiono nella lista delle build.

### 3. Collegare a Claude

**Claude Code** (da questa cartella):
```bash
claude mcp add pob -- uv --directory <cartella del progetto> run run_server.py
```
Oppure copia `mcp.example.json` in `.mcp.json` e metti il tuo percorso in `--directory`.

**Claude Desktop**: copia il contenuto di `claude_desktop_config.example.json` in
`%APPDATA%\Claude\claude_desktop_config.json`, metti il tuo percorso in `--directory` e riavvia
l'app. Se Claude Desktop non trova `uv`, metti il percorso completo di `uv.exe` in `command`
(es. `%USERPROFILE%\\.local\\bin\\uv.exe`).

### 4. Personalizzazione

Crea un file `CLAUDE.local.md` nella cartella del progetto (è in `.gitignore`) con le tue
impostazioni:

```markdown
# Impostazioni locali
- Lingua: italiano.
- Versione di gioco / lega attuale: 3.30.
- Cartella delle build finite: C:\Users\<utente>\Documents\Path of Building\Builds\3.30
- Build da non sovrascrivere mai: MiaBuild.xml
```

## Comandi utili

| Comando | Cosa fa |
|---|---|
| `uv sync` | Crea/aggiorna l'ambiente |
| `uv add <pacchetto>` | Aggiunge una dipendenza |
| `uv run python -m pobmcp.selftest` | Verifica dell'installazione |
| `uv run run_server.py` | Avvia il server a mano (stdio) |
| `git -C PathOfBuilding pull` | Aggiorna dati PoE 1 (nuova lega) |
| `git -C PathOfBuilding2 pull` | Aggiorna dati PoE 2 |

Dopo un aggiornamento dei dati dell'albero, svuota la cartella `cache/` per rigenerare il JSON.

## Variabili d'ambiente (opzionali)

### PoE 1

| Variabile | Predefinito |
|---|---|
| `POB_INSTALL` | `%APPDATA%\Path of Building Community` |
| `POB_SRC` | `<cartella del progetto>\PathOfBuilding\src` |
| `LUAJIT` | `luajit` (dal PATH) |
| `POB_TREE_VERSION` | ultima versione `3_xx` trovata |
| `POB_BUILDS` | `Documenti\Path of Building\Builds` |
| `POBMCP_BUILDS` | `<cartella del progetto>\builds` |

### PoE 2

| Variabile | Predefinito |
|---|---|
| `POB2_SRC` | `<cartella del progetto>\PathOfBuilding2\src` |
| `POB2_INSTALL` | `%APPDATA%\Path of Building 2` |
| `POB2_TREE_VERSION` | ultima versione `0_x` trovata |
| `POB2_BUILDS` | `Documenti\Path of Building 2\Builds` |

I dati vengono letti da `POB_SRC` / `POB2_SRC` se esistono, altrimenti dall'installazione di PoB.

## Dove finiscono le build

Quando il server MCP salva una build nella cartella di PoB desktop (`to_pob=True`,
`build_save_to_pob`, `save_to_pob=True` in `build_create`):

- Viene creata automaticamente una **sottocartella con la versione** del gioco (es. `3.30/`,
  `0.5/`), ricavata dalla `treeVersion` della build.
- Il nome del file viene prefissato con **`mcp_`** per rendere le build generate dal server
  facilmente riconoscibili (es. `mcp_gladiator_sunder.xml`). I file temporanei (`tmp_*`) non
  ricevono il prefisso.

Esempio: una build PoE 1 con albero 3.30 salvata come "gladiator_sunder" finisce in:
```
Documents\Path of Building\Builds\3.30\mcp_gladiator_sunder.xml
```

## Riferirsi alle build per nome

Tutti gli strumenti `build_*` accettano il **nome** di una build salvata (es. `mia_build`,
oppure `Cartella/Nome` per le sottocartelle di PoB): niente codici lunghi in chat.
`skill_set` e `item_set` sono gli **ID** salvati da PoB (li mostra `build_summary`), `spec` è la posizione dell'albero.

## Esempio di richiesta a Claude

> "Prendi questo pobb.in, calcola il DPS contro un Pinnacle boss con 100 secondi di War of Attrition
> e prova 3 alternative per il sesto link di Sunder: tieni la migliore e salvala in PoB."

## Agente e skill per Claude Code

In `.claude/agents/pob-build-architect.md` c'è un agente con le regole per generare build
(salvataggi, verifiche con PoB, checklist di mana/resistenze/difese, leveling, note colorate).
Claude Code lo usa da solo quando chiedi una build, o puoi chiederlo per nome.

In `.claude/skills/` ci sono due skill per consultare le wiki ufficiali:
- `/poe-wiki <query>` — cerca su [www.poewiki.net](https://www.poewiki.net) (PoE 1)
- `/poe2-wiki <query>` — cerca su [www.poe2wiki.net](https://www.poe2wiki.net) (PoE 2)

Le impostazioni personali (lingua, cartella delle build, build da non sovrascrivere) vanno in
`CLAUDE.local.md` nella cartella del progetto: il file è in `.gitignore`. Vedi la sezione
Personalizzazione sopra per un esempio.
