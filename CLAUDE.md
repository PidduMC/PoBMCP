# PoBMCP — notes for Claude Code

MCP server (Python managed with **uv**, `mcp` FastMCP, stdio) that exposes Path of Building Community
data and calculations for PoE 1 and PoE 2.
Reply in the user's language. Personal settings (language, folders, builds not to touch): read
`CLAUDE.local.md` if it exists (it's in `.gitignore`, each user has their own).
To generate or edit builds use the `pob-build-architect` agent (`.claude/agents/`).

## Structure
- `pobmcp/server.py` — MCP tool definitions (entry point: `run_server.py`)
- `pobmcp/flavor.py` — `Flavor` enum (POB1/POB2) and auto-detection from XML / tree version
- `pobmcp/config.py` — paths and settings for PoB1 and PoB2 (all overridable with environment variables, see README)
- `pobmcp/tree.py` — passive tree: parse `TreeData/<ver>/tree.lua` (JSON cache in `cache/`), search, BFS, `plan`, ascendancy, masteries, leveling
- `pobmcp/gems.py` — regex parse of `Data/Skills/*.lua`; `check_links` evaluates require/exclude (RPN AND/OR/NOT) and `weaponTypes`
- `pobmcp/configopts.py` — Configuration tab options from `Modules/ConfigOptions.lua`
- `pobmcp/build.py` — XML summary, `build_xml` (creation from JSON), `set_active`, `apply_edits` (operations:
  set_gems/add_group/remove_group/set_tree/edit_tree/set_config/set_item/equip/set_level/set_active/set_notes), `compare`
- `pobmcp/store.py` — build store: `resolve` (name/path/code/link/XML), `list_builds`, `save` (auto `mcp_` prefix + version subfolder)
- `pobmcp/codec.py` — PoB codes (zlib + url-safe base64), download from pobb.in/pastebin
- `pobmcp/calc.py` + `lua/pob_calc.lua` — headless calc: `luajit lua/pob_calc.lua <xml> <out.json>` with cwd = `PathOfBuilding/src` (or `PathOfBuilding2/src` for PoE 2)
- `pobmcp/selftest.py` — installation check (`uv run python -m pobmcp.selftest`)
- Environment: `pyproject.toml` + `uv sync`. Server start: `uv --directory <project folder> run run_server.py`

## Technical notes
- In `build_calc` / `set_active`: `spec` = tree position, `skill_set`/`item_set` = IDs saved by PoB
  (item set order in the file may differ from IDs: don't use position).
- After code changes the MCP server must be restarted (reconnect the server in Claude).
- Config: `set_config` writes `<Input>` inside the active ConfigSet if it exists, otherwise directly in `<Config>`
  (PoB loads both, see ConfigTab:Load).
- LuaJIT: taken from `LUAJIT`, from PATH or from the typical winget path (`%LOCALAPPDATA%\Programs\LuaJIT\bin`).
- Headless calc uses `HeadlessWrapper.lua` (`loadBuildFromXML`, global variable
  `build`, `build.calcsTab.mainOutput`): if PoB changes these APIs, `lua/pob_calc.lua` needs updating.
  The same Lua script works for both PoB1 and PoB2 (different cwd, auto-selected by the XML flavor).
- New league: `git -C PathOfBuilding pull` (PoE 1) or `git -C PathOfBuilding2 pull` (PoE 2) updates tree, gems and uniques; clear `cache/` if the tree changes.
- PoE 2: PoB2 sources go in `PathOfBuilding2/` (dev branch). Tree versions are `0_1`..`0_5` and `legion`.
  Environment variables: `POB2_SRC`, `POB2_INSTALL`, `POB2_BUILDS`, `POB2_TREE_VERSION`.
  MCP tools accept `flavor="pob2"` for tree/gems/config; builds are auto-detected from the XML root tag (`<PathOfBuilding2>`).

## Domain rules learned (don't forget these)
- Unarmed (Facebreaker, Doryani's Fist): no skills that require specific weapons
  (Double Strike, Flicker Strike, Leap Slam, Reave, Blade Flurry).
- Close Combat only works with axes/swords: an incompatible support disables the WHOLE group in PoB.
- Always use `gem_check_links` before proposing a gem group.
- Leveling trees must be subsets of the final tree (`tree_leveling`).
- In PoB only the strongest bleed counts: skills with many small hits (Cyclone) yield poor bleed.
  Poisons all stack.
- Other rules (Vendigo, Perfect Agony, Glancing Blows, mana, regen…) are in the
  `pob-build-architect` agent.
