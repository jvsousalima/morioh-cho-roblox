--!strict
-- Móveis e objetos destrutíveis (tudo que é feito de peças nos prédios especiais, ícones e rua):
-- carteiras, mesas, bancos, balcões, prateleiras, postes, placas...
-- • Peça pequena (ou MeshPart pequena): sai inteira voando/caindo como entulho.
-- • Peça grande de bloco (parede de móvel, balcão, laje pequena): é cortada em cubinhos de
--   ~1,5 stud na hora e só os mais perto do golpe saem (igual às casas).
-- • Cada prédio/grupo se reconstrói sozinho (rápido na escola e nos cafés) com o mesmo efeito
--   "rebobinar" das casas (usa os remotes da Destruction).
-- Gancho: ServerStorage.DestructionEvents.PropHit:Invoke(pos, count, reach) -> peças quebradas
-- (a Destruction chama isso em todo golpe, então stands e testes já quebram móveis).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")

local CELL = 1.5 -- tamanho do cubinho
local MAX_CELLS = 220
local REGEN_DEFAULT = 45
-- escola, cafés e estação se reconstroem rápido
local REGEN_FAST: { [string]: number } = {
	School = 18, SchoolGround = 18, Luna = 18, CafeBoulevard = 18, Station = 25, StarMart = 25, SunMart = 25,
}
local GRID = 24

local events = ServerStorage:WaitForChild("DestructionEvents")
local remotes = ReplicatedStorage:WaitForChild("DestructionRemotes")
local evCollapse = remotes:WaitForChild("Collapse") :: RemoteEvent
local evRestore = remotes:WaitForChild("Restore") :: RemoteEvent

------------------------------------------------------------------ quais peças contam
type Prop = {
	part: BasePart,
	group: Instance, -- modelo de topo (para reconstruir junto)
	broken: boolean,
	cells: { BasePart }?,
	cellAlive: { boolean }?,
	saved: { any }?,
}
local props: { Prop } = {}
local byPart: { [BasePart]: Prop } = {}
local grid: { [number]: { Prop } } = {}
local function gk(x: number, z: number): number
	return (x + 4096) * 8192 + (z + 4096)
end

local function eligible(p: BasePart): boolean
	if not p.Anchored or p.Transparency >= 0.95 then
		return false
	end
	local s = p.Size
	local mx = math.max(s.X, s.Y, s.Z)
	if mx > 30 then
		return false
	end
	-- chão/laje fina e grande: fica (senão abre buraco no piso do prédio)
	local thin = math.min(s.X, s.Y, s.Z)
	if thin < 1.3 and (s.X * s.Z > 120 or s.X * s.Y > 160 or s.Y * s.Z > 160) and s.Y < 1.3 then
		return false
	end
	-- casca de prédio em malha (grande): fica para o sistema de fratura do Blender
	if p:IsA("MeshPart") and mx > 12 then
		return false
	end
	if p.Name == "Outline" or string.find(p.Name, "Outline") then
		return false
	end
	if p:IsA("Terrain") or p:FindFirstAncestorOfClass("Tool") then
		return false
	end
	return true
end

local function topGroup(p: Instance, root: Instance): Instance
	local cur = p
	while cur.Parent and cur.Parent ~= root do
		cur = cur.Parent
	end
	return cur
end

local function register(root: Instance?)
	if not root then
		return
	end
	local n = 0
	for _, d in root:GetDescendants() do
		if d:IsA("BasePart") and eligible(d) then
			local pr: Prop = { part = d, group = topGroup(d, root), broken = false }
			table.insert(props, pr)
			byPart[d] = pr
			local k = gk(math.floor(d.Position.X / GRID), math.floor(d.Position.Z / GRID))
			local b = grid[k]
			if not b then
				b = {}
				grid[k] = b
			end
			table.insert(b, pr)
			n += 1
			if n % 800 == 0 then
				task.wait()
			end
		end
	end
end

task.spawn(function()
	local world = workspace:WaitForChild("MoriohCho", 60)
	if not world then
		return
	end
	task.wait(2)
	register(world:FindFirstChild("Landmarks"))
	register(world:FindFirstChild("Icons"))
	local street = world:FindFirstChild("Street")
	if street then
		for _, n in { "Poles", "Signs", "Flowers", "OverpassPlaza" } do
			register(street:FindFirstChild(n))
		end
	end
	print(("[Props] %d peças destrutíveis"):format(#props))
end)

------------------------------------------------------------------ quebra
local function hexOf(c: Color3): string
	return c:ToHex()
end

local function hide(p: BasePart, pr: Prop?)
	if pr and not pr.saved then
		pr.saved = { p.Transparency, p.CanCollide, p.CanQuery }
	end
	p.Transparency = 1
	p.CanCollide = false
	p.CanQuery = false
end

local chunkFolder = Instance.new("Folder")
chunkFolder.Name = "PropChunks"
chunkFolder.Parent = workspace

-- corta uma peça de bloco em cubinhos (uma vez)
local function chisel(pr: Prop)
	local p = pr.part
	local s = p.Size
	local cell = CELL
	while math.ceil(s.X / cell) * math.ceil(s.Y / cell) * math.ceil(s.Z / cell) > MAX_CELLS do
		cell *= 1.25
	end
	local nx, ny, nz = math.max(1, math.round(s.X / cell)), math.max(1, math.round(s.Y / cell)), math.max(1, math.round(s.Z / cell))
	local cs = Vector3.new(s.X / nx, s.Y / ny, s.Z / nz)
	local cells, alive = {}, {}
	local holder = Instance.new("Model")
	holder.Name = "Cells_" .. p.Name
	for ix = 0, nx - 1 do
		for iy = 0, ny - 1 do
			for iz = 0, nz - 1 do
				local c = Instance.new("Part")
				c.Size = cs
				c.Anchored = true
				c.Color = p.Color
				c.Material = p.Material
				c.MaterialVariant = p.MaterialVariant
				c.Reflectance = p.Reflectance
				c.Transparency = p.Transparency
				c.TopSurface = Enum.SurfaceType.Smooth
				c.BottomSurface = Enum.SurfaceType.Smooth
				c.CastShadow = p.CastShadow
				local off = Vector3.new((ix + 0.5) * cs.X - s.X / 2, (iy + 0.5) * cs.Y - s.Y / 2, (iz + 0.5) * cs.Z - s.Z / 2)
				c.CFrame = p.CFrame * CFrame.new(off)
				c:SetAttribute("Colors", hexOf(p.Color))
				c.Parent = holder
				table.insert(cells, c)
				table.insert(alive, true)
			end
		end
	end
	holder.Parent = chunkFolder
	hide(p, pr)
	pr.cells = cells
	pr.cellAlive = alive
end

local lastHit: { [Instance]: number } = {}

local function propHit(pos: Vector3, count: number, reach: number): number
	-- candidatos perto
	local cx, cz = math.floor(pos.X / GRID), math.floor(pos.Z / GRID)
	local r = math.ceil(reach / GRID) + 1
	local cand: { { any } } = {}
	for dx = -r, r do
		for dz = -r, r do
			local b = grid[gk(cx + dx, cz + dz)]
			if b then
				for _, pr in b do
					if not pr.broken then
						local p = pr.part
						local lp = p.CFrame:PointToObjectSpace(pos)
						local h = p.Size / 2
						local q = Vector3.new(math.clamp(lp.X, -h.X, h.X), math.clamp(lp.Y, -h.Y, h.Y), math.clamp(lp.Z, -h.Z, h.Z))
						local d = (lp - q).Magnitude
						if d <= reach then
							table.insert(cand, { d, pr })
						end
					end
				end
			end
		end
	end
	if #cand == 0 then
		return 0
	end
	table.sort(cand, function(a, b)
		return a[1] < b[1]
	end)
	local budget = count
	local out: { [Instance]: { BasePart } } = {}
	local broken = 0
	local function emit(group: Instance, p: BasePart)
		local l = out[group]
		if not l then
			l = {}
			out[group] = l
		end
		table.insert(l, p)
		broken += 1
	end
	for _, c in cand do
		if budget <= 0 then
			break
		end
		local pr = c[2] :: Prop
		local p = pr.part
		local s = p.Size
		local vol = s.X * s.Y * s.Z
		local big = p:IsA("Part") and (p :: Part).Shape == Enum.PartType.Block and math.max(s.X, s.Y, s.Z) > 4.5 and vol > 25
		if big then
			if not pr.cells then
				chisel(pr)
			end
			local cells, alive = pr.cells :: { BasePart }, pr.cellAlive :: { boolean }
			local near = {}
			for i, cell in cells do
				if alive[i] then
					table.insert(near, { (cell.Position - pos).Magnitude, i })
				end
			end
			table.sort(near, function(a, b)
				return a[1] < b[1]
			end)
			for k = 1, math.min(budget, #near) do
				if near[k][1] > reach + 1.5 then
					break
				end
				local i = near[k][2]
				alive[i] = false
				hide(cells[i], nil)
				emit(pr.group, cells[i])
				budget -= 1
			end
			-- peça cortada sem nenhum cubinho de pé conta como quebrada
			local any = false
			for _, a in alive do
				if a then
					any = true
					break
				end
			end
			if not any then
				pr.broken = true
			end
		else
			-- peça inteira sai (custa pelo tamanho)
			pr.broken = true
			if p:GetAttribute("Colors") == nil then
				p:SetAttribute("Colors", hexOf(p.Color))
			end
			hide(p, pr)
			emit(pr.group, p)
			budget -= math.max(1, math.floor(vol / 6))
		end
		lastHit[pr.group] = os.clock()
	end
	for group, list in out do
		evCollapse:FireAllClients(group, list, {}, pos, math.clamp(count / 6, 1, 6))
	end
	return broken
end

------------------------------------------------------------------ reconstrução
local function restoreGroup(group: Instance)
	local dead: { BasePart } = {}
	local fix: { Prop } = {}
	for _, pr in props do
		if pr.group == group and (pr.broken or pr.cells) then
			table.insert(fix, pr)
			if pr.cells then
				for i, cell in pr.cells do
					if not (pr.cellAlive :: { boolean })[i] then
						table.insert(dead, cell)
					end
				end
			else
				table.insert(dead, pr.part)
			end
		end
	end
	if #fix == 0 then
		return
	end
	evRestore:FireAllClients(group, dead)
	task.wait(2.9)
	for _, pr in fix do
		local sv = pr.saved
		if sv then
			pr.part.Transparency = sv[1]
			pr.part.CanCollide = sv[2]
			pr.part.CanQuery = sv[3]
		end
		pr.saved = nil
		pr.broken = false
		if pr.cells then
			local holder = pr.cells[1] and pr.cells[1].Parent
			if holder then
				holder:Destroy()
			end
			pr.cells = nil
			pr.cellAlive = nil
		end
	end
	lastHit[group] = nil
end

local restoring: { [Instance]: boolean } = {}
task.spawn(function()
	while true do
		task.wait(2)
		local t = os.clock()
		for group, at in lastHit do
			local wait = REGEN_FAST[group.Name] or REGEN_DEFAULT
			if not restoring[group] and t - at > wait then
				restoring[group] = true
				task.spawn(function()
					restoreGroup(group)
					restoring[group] = nil
				end)
			end
		end
	end
end)

local bf = Instance.new("BindableFunction")
bf.Name = "PropHit"
bf.OnInvoke = function(pos: any, count: any, reach: any): number
	if typeof(pos) ~= "Vector3" then
		return 0
	end
	return propHit(pos, math.clamp(tonumber(count) or 5, 1, 400), math.clamp(tonumber(reach) or 4, 0.5, 60))
end
bf.Parent = events

local bfAll = Instance.new("BindableFunction")
bfAll.Name = "PropRegenAll"
bfAll.OnInvoke = function()
	for group in lastHit do
		task.spawn(restoreGroup, group)
	end
	return true
end
bfAll.Parent = events
