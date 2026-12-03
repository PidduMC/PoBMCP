# PoBMCP — MCP Server for Path of Building (PoE 1 & PoE 2)

Gives Claude (Desktop, Code or claude.ai) the tools to **create, analyse and optimise builds**
using the data and calculation engine of Path of Building Community, for both Path of Exile 1
and Path of Exile 2.

## Tools

| Tool | What it does |
|---|---|
| `pob_status` | Available data (tree versions, gems) and headless calc status |
| `build_list` | Saved builds in `builds\` and in the PoB/PoB2 Builds folders (including subfolders) |
| `build_summary` | Readable summary of a build: **saved name**, PoB code, pobb.in/pastebin link or XML |
| `build_calc` | DPS, life, EHP, resistances… computed by the PoB engine (requires LuaJIT) |
| `build_create` | Create a build from JSON (trees, skill sets, items, config, notes) → PoB code |
| `build_edit` | Edit a build (gems, tree, config, items, slots, level, notes) and save as a variant |
| `build_try` | Apply edits, compute before/after with PoB and return the stat comparison |
| `build_save` / `build_save_to_pob` | Save to `builds\` and/or to the PoB/PoB2 Builds folder (appears in the list) |
| `build_code` | PoB import code of a saved build |
| `build_decode` / `build_encode` | PoB code ↔ XML |
| `tree_classes` | Classes/ascendancies with the ids to use in trees |
| `tree_search` | Search nodes by name or stat, ordered by distance from the class |
| `tree_plan` | Minimum path to connect the desired notables (with point budget) |
| `tree_ascendancy` | Ascendancy nodes and path for the chosen notables |
| `tree_masteries` | Allocatable masteries and their options |
| `tree_describe` | Summary of a tree (keystones, notables, small node totals) |
| `tree_leveling` | Leveling trees as subsets of the final tree (zero respec) |
| `gem_info` / `gem_search` | Colour, level, types, usable weapons for gems |
| `gem_check_links` | Verify skill + supports + weapon (finds supports that disable the group) |
| `config_options` | Configuration tab option names (Boss, Impale, War of Attrition…) |

All tree, gem and config tools accept `flavor="pob2"` to use PoE 2 data (default: `"pob1"`).
Builds are auto-detected from the XML root tag.

## Installation (Windows)

### 1. Prerequisites

**uv** (Python package manager):
```powershell
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
```

**git**: https://git-scm.com/download/win (or `winget install Git.Git`).

**LuaJIT 64-bit** (optional — only needed for DPS/defence calculation with `build_calc` and
`build_try`; everything else works without it):
```powershell
winget install DEVCOM.LuaJIT
```
After installation, **reopen your terminal** so it gets added to PATH.

If `winget` is not available or you prefer a manual install:
1. Download the 64-bit binary from https://luajit.org/download.html.
2. Extract the folder (e.g. `C:\LuaJIT`).
3. Add the folder containing `luajit.exe` to the system PATH:
   **Settings → System → Environment Variables → Path → New** → paste the path.
4. Reopen your terminal.

Verify:
```powershell
luajit -v
# LuaJIT 2.1.x -- Copyright ...
```
Alternatively, set the `LUAJIT` environment variable to the full path of `luajit.exe` without
modifying PATH.

> **Note on Python**: `uv` manages an isolated Python copy in the project's `.venv` folder.
> It does not modify, overwrite or interfere with any Python installations already on your system.
> You can have Python 3.8, 3.11, Anaconda or any other version — `uv` will not touch them.

### 2. Setup

```powershell
git clone <repo-url> PoBMCP
cd PoBMCP
powershell -ExecutionPolicy Bypass -File .\setup.ps1
```

The script:
1. Installs Python 3.12 in an isolated environment and the dependencies (`uv sync`).
2. Clones the PoB source (PoE 1) into `PathOfBuilding\` — needed for data (tree, gems, uniques)
   and for headless calculation (`HeadlessWrapper.lua`).
3. Clones the PoB2 source (PoE 2, `dev` branch) into `PathOfBuilding2\` — optional, same purpose
   for PoE 2.
4. Checks that LuaJIT is reachable.
5. Runs the selftest (`uv run python -m pobmcp.selftest`).

> **Important**: the `PathOfBuilding\` and `PathOfBuilding2\` folders cloned by the script contain
> only the PoB **source code** (tree data, gems, uniques and the headless calc script). **They are
> not usable desktop app installations.** To open and view builds graphically you still need the
> [Path of Building Community](https://github.com/PathOfBuildingCommunity/PathOfBuilding/releases)
> app installed separately. Builds created by the MCP server are saved directly into the desktop
> app's Builds folder, so they appear in the build list.

### 3. Connect to Claude

**Claude Code** (from this folder):
```bash
claude mcp add pob -- uv --directory <project folder> run run_server.py
```
Or copy `mcp.example.json` to `.mcp.json` and set your path in `--directory`.

**Claude Desktop**: copy the contents of `claude_desktop_config.example.json` into
`%APPDATA%\Claude\claude_desktop_config.json`, set your path in `--directory` and restart the
app. If Claude Desktop can't find `uv`, put the full path to `uv.exe` in `command`
(e.g. `%USERPROFILE%\\.local\\bin\\uv.exe`).

### 4. Personalization

Create a `CLAUDE.local.md` file in the project folder (it's in `.gitignore`) with your settings:

```markdown
# Local settings
- Language: English.
- Current game version / league: 3.30 (Covens).
- Finished builds folder: C:\Users\<user>\Documents\Path of Building\Builds\3.30
- Builds to never overwrite: MyBuild.xml
```

## Useful commands

| Command | What it does |
|---|---|
| `uv sync` | Create/update the environment |
| `uv add <package>` | Add a dependency |
| `uv run python -m pobmcp.selftest` | Verify the installation |
| `uv run run_server.py` | Start the server manually (stdio) |
| `git -C PathOfBuilding pull` | Update PoE 1 data (new league) |
| `git -C PathOfBuilding2 pull` | Update PoE 2 data |

After a tree data update, clear the `cache/` folder to regenerate the JSON.

## Environment variables (optional)

### PoE 1

| Variable | Default |
|---|---|
| `POB_INSTALL` | `%APPDATA%\Path of Building Community` |
| `POB_SRC` | `<project folder>\PathOfBuilding\src` |
| `LUAJIT` | `luajit` (from PATH) |
| `POB_TREE_VERSION` | latest `3_xx` version found |
| `POB_BUILDS` | `Documents\Path of Building\Builds` |
| `POBMCP_BUILDS` | `<project folder>\builds` |

### PoE 2

| Variable | Default |
|---|---|
| `POB2_SRC` | `<project folder>\PathOfBuilding2\src` |
| `POB2_INSTALL` | `%APPDATA%\Path of Building 2` |
| `POB2_TREE_VERSION` | latest `0_x` version found |
| `POB2_BUILDS` | `Documents\Path of Building 2\Builds` |

Data is read from `POB_SRC` / `POB2_SRC` if they exist, otherwise from the PoB installation.

## Where builds end up

When the MCP server saves a build to the PoB desktop folder (`to_pob=True`, `build_save_to_pob`,
`save_to_pob=True` in `build_create`):

- A **version subfolder** is automatically created (e.g. `3.30/`, `0.5/`), derived from the
  build's `treeVersion`.
- The filename is prefixed with **`mcp_`** to make MCP-generated builds easily recognizable
  (e.g. `mcp_gladiator_sunder.xml`). Temporary files (`tmp_*`) do not receive the prefix.

Example: a PoE 1 build with tree 3.30 saved as "gladiator_sunder" ends up at:
```
Documents\Path of Building\Builds\3.30\mcp_gladiator_sunder.xml
```

## Referring to builds by name

All `build_*` tools accept the **name** of a saved build (e.g. `my_build`, or `Folder/Name` for
PoB subfolders): no long codes needed in chat. `skill_set` and `item_set` are the **IDs** saved
by PoB (shown by `build_summary`); `spec` is the tree position.

## Usage examples

Here are some things you can ask Claude once the MCP server is connected:

### Analyse an existing build
> "Take this pobb.in link, compute the DPS against a Pinnacle boss with 100 seconds of War of
> Attrition, and try 3 alternatives for the 6th link of Sunder: keep the best and save it to PoB."

### Create a build from scratch
> "Make me a Gladiator Sunder build for PoE 1, league 3.30. Facebreaker unarmed, Impale focus,
> with leveling trees and endgame setup."

### Optimize defences
> "Take my GoVendi build and try to improve defences without losing more than 10% DPS.
> Try Determination vs Grace, and check if Glancing Blows is worth it."

### Compare builds
> "Compare my Occultist Blight build with the top poe.ninja Blight Occultist. Show me a
> before/after table with DPS, EHP and resistances."

### Leveling guide
> "Create a full leveling guide for a Witch going Occultist in PoE 1: trees per act, gems and
> links at each stage, leveling uniques, ascendancy order."

### PoE 2 build
> "Build me a PoE 2 Sorceress Stormweaver with Arc. Include leveling trees, gem progression
> and Spirit management."

### Quick gem check
> "Can I use Close Combat with Cyclone on a staff? Check the links."

### Wiki lookup
> "/poe-wiki Ashes of the Stars" — look up a unique on the PoE 1 wiki.
> "/poe2-wiki Spirit" — look up a mechanic on the PoE 2 wiki.

## Agent and skills for Claude Code

In `.claude/agents/pob-build-architect.md` there is a build architect agent with rules for
generating builds (saving, PoB verification, mana/resistance/defence checklist, leveling,
coloured notes). Claude Code uses it automatically when you ask for a build, or you can invoke
it by name.

In `.claude/skills/` there are two skills for looking up the official wikis:
- `/poe-wiki <query>` — search [www.poewiki.net](https://www.poewiki.net) (PoE 1)
- `/poe2-wiki <query>` — search [www.poe2wiki.net](https://www.poe2wiki.net) (PoE 2)

Personal settings (language, builds folder, builds to never overwrite) go in `CLAUDE.local.md`
in the project folder: the file is in `.gitignore`. See the Personalization section above for
an example.
