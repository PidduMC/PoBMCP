-- Traduce gli operatori di assegnazione composti ("x += 1", "s ..= t") che PoB >= 2.68 usa
-- grazie alla sua LuaJIT modificata, in Lua standard ("x = x + (1)").
-- Viene installato sostituendo loadfile/dofile prima di caricare HeadlessWrapper.lua,
-- cosi' il calcolo headless funziona con una LuaJIT normale senza modificare i sorgenti di PoB.
local M = {}

local sub, find, match = string.sub, string.find, string.match

-- salta una stringa lunga [[...]] / [==[...]==] che inizia in i; restituisce l'indice dopo la fine
local function skipLong(src, i)
	local eq = match(src, "^%[(=*)%[", i)
	if not eq then return nil end
	local close = "]" .. eq .. "]"
	local _, e = find(src, close, i + #eq + 2, true)
	return (e or #src) + 1
end

-- salta una stringa tra apici che inizia in i
local function skipQuoted(src, i)
	local q = sub(src, i, i)
	local j = i + 1
	local n = #src
	while j <= n do
		local c = sub(src, j, j)
		if c == "\\" then
			j = j + 2
		elseif c == q then
			return j + 1
		elseif c == "\n" then
			return j
		else
			j = j + 1
		end
	end
	return n + 1
end

-- salta un commento che inizia in i ("--")
local function skipComment(src, i)
	local j = skipLong(src, i + 2)
	if j then return j end
	local e = find(src, "\n", i, true)
	return e or (#src + 1)
end

local OPS = { "..=", "+=", "-=", "*=", "/=", "%=", "^=" }
local STOPWORDS = { ["end"] = true, ["else"] = true, ["elseif"] = true, ["until"] = true }

-- estrae l'lvalue alla fine del testo gia' emesso (es. "count", "self.x", "t[i].y")
local function splitLhs(acc)
	local stripped = acc:gsub("%s+$", "")
	local j = #stripped
	while j >= 1 do
		local c = sub(stripped, j, j)
		if c == "]" then
			local depth = 0
			while j >= 1 do
				local d = sub(stripped, j, j)
				if d == "]" then depth = depth + 1 elseif d == "[" then depth = depth - 1 end
				j = j - 1
				if depth == 0 then break end
			end
		elseif match(c, "[%w_%.:]") then
			j = j - 1
		else
			break
		end
	end
	return sub(stripped, 1, j), sub(stripped, j + 1)
end

-- legge la parte destra fino a fine istruzione; restituisce testo e indice di arresto
local function readRhs(src, i)
	local n = #src
	local depth = 0
	local j = i
	while j <= n do
		local c = sub(src, j, j)
		if c == '"' or c == "'" then
			j = skipQuoted(src, j)
		elseif c == "[" and match(src, "^%[=*%[", j) then
			j = skipLong(src, j)
		elseif c == "-" and sub(src, j + 1, j + 1) == "-" then
			if depth == 0 then break end
			j = skipComment(src, j)
		elseif c == "(" or c == "[" or c == "{" then
			depth = depth + 1; j = j + 1
		elseif c == ")" or c == "]" or c == "}" then
			if depth == 0 then break end
			depth = depth - 1; j = j + 1
		elseif depth == 0 and (c == "\n" or c == ";") then
			break
		elseif depth == 0 and match(c, "[%a_]") and not match(sub(src, j - 1, j - 1), "[%w_]") then
			local word = match(src, "^[%w_]+", j)
			if STOPWORDS[word] then break end
			j = j + #word
		else
			j = j + 1
		end
	end
	return sub(src, i, j - 1), j
end

-- Traduce "continue" in "goto __continue_N__" con label prima dell'end/until del loop.
-- LuaJIT supporta goto/label, quindi e' sufficiente.
local function translateContinue(src)
	if not find(src, "continue") then return src end
	-- Tokenizzazione semplificata: trova le keyword di apertura blocco e continue
	local tokens = {}  -- {pos, len, type}  type: "for"/"while"/"repeat"/"do"/"if"/"function"/"end"/"until"/"continue"
	local i = 1
	local n = #src
	while i <= n do
		local c = sub(src, i, i)
		if c == '"' or c == "'" then
			i = skipQuoted(src, i)
		elseif c == "[" and match(src, "^%[=*%[", i) then
			i = skipLong(src, i)
		elseif c == "-" and sub(src, i + 1, i + 1) == "-" then
			i = skipComment(src, i)
		elseif match(c, "[%a_]") then
			local word = match(src, "^[%w_]+", i)
			local wlen = #word
			-- solo se non e' parte di un identificatore piu' lungo
			local before = i > 1 and sub(src, i - 1, i - 1) or ""
			local after = i + wlen <= n and sub(src, i + wlen, i + wlen) or ""
			if not match(before, "[%w_]") and not match(after, "[%w_]") then
				if word == "for" or word == "while" or word == "repeat"
				   or word == "do" or word == "if" or word == "function"
				   or word == "end" or word == "until" then
					tokens[#tokens + 1] = {pos = i, len = wlen, type = word}
				elseif word == "continue" then
					-- solo se e' la keyword custom, non "goto continue" o "::continue::"
					local prevNonSpace = match(sub(src, 1, i - 1), "(%S+)%s*$")
					if prevNonSpace ~= "goto" and sub(src, i - 2, i - 1) ~= "::" then
						tokens[#tokens + 1] = {pos = i, len = wlen, type = "continue"}
					end
				end
			end
			i = i + wlen
		else
			i = i + 1
		end
	end

	-- Trova i loop e le loro "continue" statements
	-- Stack di blocchi aperti: {type, has_continue, label_id}
	local stack = {}
	local label_counter = 0
	local continues = {}  -- {token_idx -> label_id}
	local loop_ends = {}  -- {token_idx -> label_id}  dove inserire ::label::

	for ti = 1, #tokens do
		local t = tokens[ti]
		if t.type == "for" or t.type == "while" then
			label_counter = label_counter + 1
			stack[#stack + 1] = {type = "loop", label = label_counter, has_continue = false}
		elseif t.type == "repeat" then
			label_counter = label_counter + 1
			stack[#stack + 1] = {type = "repeat", label = label_counter, has_continue = false}
		elseif t.type == "do" then
			-- "do" puo' seguire "for"/"while" (gia' pushato) o essere un blocco standalone
			if #stack > 0 and stack[#stack].type == "loop" then
				-- e' il "do" del for/while, non pushare un nuovo blocco
			else
				stack[#stack + 1] = {type = "do"}
			end
		elseif t.type == "if" or t.type == "function" then
			stack[#stack + 1] = {type = t.type}
		elseif t.type == "continue" then
			-- trova il loop piu' interno nello stack
			for si = #stack, 1, -1 do
				if stack[si].type == "loop" or stack[si].type == "repeat" then
					stack[si].has_continue = true
					continues[ti] = stack[si].label
					break
				end
			end
		elseif t.type == "end" then
			if #stack > 0 then
				local top = stack[#stack]
				if top.has_continue and (top.type == "loop" or top.type == "do") then
					loop_ends[ti] = top.label
				end
				stack[#stack] = nil
			end
		elseif t.type == "until" then
			if #stack > 0 then
				local top = stack[#stack]
				if top.has_continue and top.type == "repeat" then
					loop_ends[ti] = top.label
				end
				stack[#stack] = nil
			end
		end
	end

	-- Se non ci sono continue, ritorna invariato
	local has_any = false
	for _ in pairs(continues) do has_any = true; break end
	if not has_any then return src end

	-- Ricostruisci il sorgente con le sostituzioni
	local parts = {}
	local prev = 1
	for ti = 1, #tokens do
		local t = tokens[ti]
		if continues[ti] then
			parts[#parts + 1] = sub(src, prev, t.pos - 1)
			parts[#parts + 1] = "goto __continue_" .. continues[ti] .. "__"
			prev = t.pos + t.len
		elseif loop_ends[ti] then
			parts[#parts + 1] = sub(src, prev, t.pos - 1)
			parts[#parts + 1] = "::__continue_" .. loop_ends[ti] .. "__:: " .. t.type
			prev = t.pos + t.len
		end
	end
	parts[#parts + 1] = sub(src, prev)
	return table.concat(parts)
end

function M.translate(src)
	-- PoB2: optional chaining "a?.b" -> "(a and a.b)", "a?.[b]" -> "(a and a[b])"
	if find(src, "%?%.") then
		-- a?.[expr] -> (a and a[expr])  — cerca il ] di chiusura bilanciato
		src = src:gsub("([%w_%.%[%]\"]+)%?%.(%b[])", function(a, br)
			return "(" .. a .. " and " .. a .. br .. ")"
		end)
		-- a?.field -> (a and a.field)
		src = src:gsub("([%w_%.%[%]\"]+)%?%.([%w_]+)", function(a, field)
			return "(" .. a .. " and " .. a .. "." .. field .. ")"
		end)
	end
	-- PoB2: arrow functions "|a, b| -> expr" -> "function(a, b) return (expr) end"
	-- Gestisce solo il caso su singola riga (l'unico usato in PoB2)
	if find(src, "|.*|%s*%->") then
		src = src:gsub("|([^|]*)|%s*%->%s*(.-)(%s*[%}%)\n])", function(params, body, trail)
			return "function(" .. params .. ") return " .. body .. " end" .. trail
		end)
	end
	-- traduzione "continue" in goto + label (prima degli operatori composti)
	src = translateContinue(src)
	-- controllo veloce: nessun operatore composto con spazi intorno -> testo invariato
	if not (find(src, "[%w_%]%)]%s*[%+%-%*/%%%^]=%s") or find(src, "[%w_%]%)]%s*%.%.=%s")) then
		return src
	end
	local out = {}
	local n = #src
	local i = 1
	local last = 1
	local function flush(to) if to >= last then out[#out + 1] = sub(src, last, to) end end
	while i <= n do
		local c = sub(src, i, i)
		if c == '"' or c == "'" then
			i = skipQuoted(src, i)
		elseif c == "[" and match(src, "^%[=*%[", i) then
			i = skipLong(src, i)
		elseif c == "-" and sub(src, i + 1, i + 1) == "-" then
			i = skipComment(src, i)
		else
			local op
			for _, o in ipairs(OPS) do
				if sub(src, i, i + #o - 1) == o and sub(src, i + #o, i + #o) ~= "=" then
					op = o
					break
				end
			end
			-- "..=" non deve essere parte di "..." ; "-=" non deve seguire un altro operatore
			if op and sub(src, i - 1, i - 1) ~= "." and sub(src, i - 1, i - 1) ~= "-" then
				flush(i - 1)
				local acc = table.concat(out)
				local prefix, lhs = splitLhs(acc)
				if lhs ~= "" then
					local rhs, stop = readRhs(src, i + #op)
					local sym = sub(op, 1, #op - 1)
					rhs = rhs:gsub("%s+$", "")
					out = { prefix, lhs, " = ", lhs, " ", sym, " (", rhs, ") " }
					i = stop
					last = stop
				else
					out = { acc }
					i = i + #op
					last = i - #op
				end
			else
				i = i + 1
			end
		end
	end
	flush(n)
	return table.concat(out)
end

function M.install()
	local origLoadstring = loadstring or load
	local function readAll(name)
		local f = io.open(name, "rb")
		if not f then return nil end
		local t = f:read("*a")
		f:close()
		return t
	end
	local origLoadfile = loadfile
	function loadfile(name, ...)
		if name == nil then return origLoadfile(name, ...) end
		local text = readAll(name)
		if not text then return origLoadfile(name, ...) end
		if sub(text, 1, 1) == "#" then text = "--" .. text end
		local fixed = M.translate(text)
		if fixed == text then return origLoadfile(name, ...) end
		return origLoadstring(fixed, "@" .. name)
	end
	function dofile(name)
		local f, err = loadfile(name)
		if not f then error(err, 2) end
		return f()
	end
	-- anche i moduli caricati con require
	table.insert(package.loaders or package.searchers, 2, function(modname)
		local fname = modname:gsub("%.", "/")
		for pattern in package.path:gmatch("[^;]+") do
			local path = pattern:gsub("%?", fname)
			local text = readAll(path)
			if text then
				local fixed = M.translate(text)
				if fixed ~= text then
					local fn, err = origLoadstring(fixed, "@" .. path)
					if not fn then error(err) end
					return fn
				end
				return nil
			end
		end
		return nil
	end)
end

return M
