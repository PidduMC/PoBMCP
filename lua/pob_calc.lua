-- Calcolo headless di una build con Path of Building.
-- Uso (dalla cartella PathOfBuilding\src):  luajit pob_calc.lua <build.xml> <out.json>
local xmlPath, outPath = ...

package.path = "./?.lua;../runtime/lua/?.lua;../runtime/lua/?/init.lua;" .. package.path
package.cpath = "../runtime/?.dll;./?.dll;" .. package.cpath

local f = assert(io.open(xmlPath, "rb"))
local xmlText = f:read("*a")
f:close()

-- PoB >= 2.68 usa "x += y" (supportato solo dalla sua LuaJIT): traduzione al volo in Lua standard
do
	local here = (debug.getinfo(1, "S").source:match("^@(.*[/\\])")) or "./"
	local compound = assert(loadfile(here .. "compound.lua"))()
	compound.install()
end

dofile("HeadlessWrapper.lua")
loadBuildFromXML(xmlText, "PoBMCP")

local function esc(s)
	return (tostring(s):gsub('[%c"\\]', function(c)
		if c == '"' then return '\\"' elseif c == "\\" then return "\\\\" end
		return string.format("\\u%04x", c:byte())
	end))
end

local parts = {}
local function add(k, v)
	local t = type(v)
	if t == "number" then
		if v ~= v or v == math.huge or v == -math.huge then v = 0 end
		parts[#parts + 1] = string.format('"%s":%.6g', esc(k), v)
	elseif t == "boolean" then
		parts[#parts + 1] = string.format('"%s":%s', esc(k), tostring(v))
	elseif t == "string" then
		parts[#parts + 1] = string.format('"%s":"%s"', esc(k), esc(v))
	end
end

local out = build.calcsTab.mainOutput or {}
for k, v in pairs(out) do add("out." .. k, v) end

pcall(function()
	local ms = build.calcsTab.mainEnv.player.mainSkill
	add("mainSkill", ms.activeEffect.grantedEffect.name)
	if ms.disableReason then add("mainSkillDisabled", ms.disableReason) end
	if ms.skillPartName then add("mainSkillPart", ms.skillPartName) end
	local parts = ms.activeEffect.grantedEffect.parts
	if parts then
		local names = {}
		for i, p in ipairs(parts) do names[#names + 1] = i .. "=" .. (p.name or "?") end
		add("skillParts", table.concat(names, " | "))
	end
end)
pcall(function()
	add("characterLevel", build.characterLevel)
	add("className", build.spec.curClassName)
	add("ascendClassName", build.spec.curAscendClassName)
end)

local o = assert(io.open(outPath, "wb"))
o:write("{" .. table.concat(parts, ",") .. "}")
o:close()
