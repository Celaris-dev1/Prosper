--!nocheck
-- Pipeline-owned test harness. Runs a Roblox project's tests/*.spec.luau under Lune, with its ModuleScripts
-- loaded from the Rojo project's file tree so `require(script.Parent.X)` works unchanged.
--
-- Specs get two globals:  import("Shared.Logic.WaveDirector")  and  check.eq / near / truthy / falsy / throws.
-- Only pure modules are expected to load here: there is no engine, so touching `game` is an error that names
-- the offending module. That is the point: game rules live in pure modules, engine glue stays thin.
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local process = require("@lune/process")
local serde = require("@lune/serde")

local projectDir
for _, a in process.args do
	if a ~= "--" then -- Lune hands over the separator too
		projectDir = a
		break
	end
end
assert(projectDir, "usage: lune run harness.luau -- <project dir>")

-- ── a tiny instance tree ──────────────────────────────────────────────────────
local NodeMT = {}
local function raw(node, key)
	return rawget(node, key)
end

local function newNode(name, class, parent, file)
	local node = setmetatable({ _name = name, _class = class, _parent = parent, _children = {}, _file = file }, NodeMT)
	if parent then
		table.insert(raw(parent, "_children"), node)
	end
	return node
end

local function child(node, name)
	for _, c in raw(node, "_children") do
		if raw(c, "_name") == name then
			return c
		end
	end
	return nil
end

NodeMT.__index = function(self, key)
	if key == "Name" then
		return raw(self, "_name")
	elseif key == "ClassName" then
		return raw(self, "_class")
	elseif key == "Parent" then
		return raw(self, "_parent")
	elseif key == "FindFirstChild" or key == "WaitForChild" then
		return function(_, n)
			return child(self, n)
		end
	elseif key == "GetChildren" then
		return function()
			return table.clone(raw(self, "_children"))
		end
	elseif key == "IsA" then
		return function(_, c)
			return raw(self, "_class") == c
		end
	end
	local found = child(self, key)
	if found then
		return found
	end
	error(tostring(key) .. " is not a valid member of " .. raw(self, "_name"), 2)
end
NodeMT.__tostring = function(self)
	return raw(self, "_name")
end

local function scriptKind(fname)
	for _, ext in { ".luau", ".lua" } do
		if string.sub(fname, -#ext) == ext then
			local stem = string.sub(fname, 1, -#ext - 1)
			if string.sub(stem, -7) == ".server" then
				return string.sub(stem, 1, -8), "Script"
			elseif string.sub(stem, -7) == ".client" then
				return string.sub(stem, 1, -8), "LocalScript"
			end
			return stem, "ModuleScript"
		end
	end
	return nil, nil
end

local function mountDir(dirPath, name, parent)
	local node = newNode(name, "Folder", parent, nil)
	for _, base in { "init", "init.server", "init.client" } do
		for _, ext in { ".luau", ".lua" } do
			if fs.isFile(dirPath .. "/" .. base .. ext) then
				local _, class = scriptKind(base .. ext)
				rawset(node, "_class", class)
				rawset(node, "_file", dirPath .. "/" .. base .. ext)
			end
		end
	end
	local names = fs.readDir(dirPath)
	table.sort(names)
	for _, entry in names do
		if string.sub(entry, 1, 5) ~= "init." and string.sub(entry, 1, 1) ~= "." then
			local full = dirPath .. "/" .. entry
			if fs.isDir(full) then
				mountDir(full, entry, node)
			else
				local n, class = scriptKind(entry)
				if n then
					newNode(n, class, node, full)
				end
			end
		end
	end
	return node
end

local function mountTree(spec, name, parent)
	local node
	if spec["$path"] then
		local target = projectDir .. "/" .. spec["$path"]
		node = fs.isDir(target) and mountDir(target, name, parent) or newNode(name, "Folder", parent, nil)
	else
		node = newNode(name, spec["$className"] or "Folder", parent, nil)
	end
	for key, value in spec do
		if string.sub(key, 1, 1) ~= "$" and type(value) == "table" then
			mountTree(value, key, node)
		end
	end
	return node
end

local project = serde.decode("json", fs.readFile(projectDir .. "/default.project.json"))
local dataModel = newNode(project.name or "game", "DataModel", nil, nil)
for key, value in project.tree do
	if string.sub(key, 1, 1) ~= "$" and type(value) == "table" then
		mountTree(value, key, dataModel)
	end
end

local function resolve(path)
	local node = dataModel
	local function descend(n, parts)
		for _, part in parts do
			n = n and child(n, part)
		end
		return n
	end
	local parts = string.split(path, ".")
	local found = descend(dataModel, parts)
	if found then
		return found
	end
	-- a shortcut: "Shared.Config" means ReplicatedStorage.Shared.Config, "Server.X" ServerScriptService.Server.X
	for _, service in { "ReplicatedStorage", "ServerScriptService" } do
		local svc = child(dataModel, service)
		found = svc and descend(svc, parts)
		if found then
			return found
		end
	end
	error("import: no module at " .. path, 3)
end

-- ── module loading ────────────────────────────────────────────────────────────
local cache = {}
local makeEnv

local engineGuard = setmetatable({}, {
	__index = function(_, key)
		error("a pure module touched the engine (game." .. tostring(key) .. "): move that into engine glue", 2)
	end,
})

local function requireNode(node)
	local file = raw(node, "_file")
	if not file or raw(node, "_class") ~= "ModuleScript" then
		error("require: " .. tostring(node) .. " is not a ModuleScript", 2)
	end
	local cached = cache[node]
	if cached then
		if cached.loading then
			error("require: cyclic dependency at " .. tostring(node), 2)
		end
		return cached.value
	end
	cache[node] = { loading = true }
	local fn = luau.load(fs.readFile(file), { debugName = "=" .. file, environment = makeEnv(node) })
	local value = fn()
	cache[node] = { value = value }
	return value
end

makeEnv = function(node)
	return {
		script = node,
		require = requireNode,
		game = engineGuard,
		workspace = engineGuard,
		warn = function(...)
			print("warn:", ...)
		end,
	}
end

-- ── assertions ────────────────────────────────────────────────────────────────
local function fail(message, detail)
	error(detail and (message and (message .. ": " .. detail) or detail) or message or "check failed", 3)
end
local check = {}
function check.eq(a, b, message)
	if a ~= b then
		fail(message, "expected " .. tostring(b) .. ", got " .. tostring(a))
	end
end
function check.near(a, b, eps, message)
	if type(a) ~= "number" or math.abs(a - b) > (eps or 1e-6) then
		fail(message, "expected ~" .. tostring(b) .. ", got " .. tostring(a))
	end
end
function check.truthy(v, message)
	if not v then
		fail(message, "expected a truthy value, got " .. tostring(v))
	end
end
function check.falsy(v, message)
	if v then
		fail(message, "expected a falsy value, got " .. tostring(v))
	end
end
function check.throws(fn, message)
	if pcall(fn) then
		fail(message, "expected an error, none was raised")
	end
end

-- ── run the specs ─────────────────────────────────────────────────────────────
local results, passed, failed = {}, 0, 0
local specFiles = {}
for _, entry in fs.readDir(projectDir .. "/tests") do
	if string.sub(entry, -10) == ".spec.luau" then
		table.insert(specFiles, entry)
	end
end
table.sort(specFiles)

for _, file in specFiles do
	local specNode = newNode(file, "ModuleScript", nil, projectDir .. "/tests/" .. file)
	local env = makeEnv(specNode)
	env.import = function(path)
		return requireNode(resolve(path))
	end
	env.check = check
	local ok, suite = pcall(function()
		return luau.load(fs.readFile(projectDir .. "/tests/" .. file), { debugName = "=tests/" .. file, environment = env })()
	end)
	if not ok or type(suite) ~= "table" then
		failed += 1
		table.insert(results, { name = file, ok = false, error = "could not load the spec: " .. tostring(suite) })
	else
		local names = {}
		for name in suite do
			table.insert(names, name)
		end
		table.sort(names)
		for _, name in names do
			local okTest, err = pcall(suite[name])
			if okTest then
				passed += 1
			else
				failed += 1
			end
			table.insert(results, { name = file .. ": " .. name, ok = okTest, error = (not okTest) and tostring(err) or nil })
		end
	end
end

print("ROBLOX_TESTS " .. serde.encode("json", { passed = passed, failed = failed, tests = results }))
process.exit(failed == 0 and 0 or 1)
