--!strict
-- Painel de ADM SÓ PARA TESTES (servidor).
-- Funciona apenas dentro do Roblox Studio e só para o dono do jogo. No jogo publicado
-- (fora do Studio) este script sai na hora e não cria nada — pode ficar no projeto sem risco.
-- Abrir: digite /adm no chat (cliente: AdminClient).
local RunService = game:GetService("RunService")
if not RunService:IsStudio() then
	return
end

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")
local CollectionService = game:GetService("CollectionService")
local Lighting = game:GetService("Lighting")

local ADMINS: { [number]: boolean } = {
	[388882707] = true, -- jvgames123br
}
if game.CreatorType == Enum.CreatorType.User then
	ADMINS[game.CreatorId] = true
end

local function isAdmin(plr: Player): boolean
	return ADMINS[plr.UserId] == true
end

local remote = Instance.new("RemoteFunction")
remote.Name = "AdminDev"
remote.Parent = ReplicatedStorage

-- "coletar todos" chama o Interactables por este Bindable
local collectAll = ServerStorage:FindFirstChild("AdminCollectAll") :: BindableEvent?
if not collectAll then
	local b = Instance.new("BindableEvent")
	b.Name = "AdminCollectAll"
	b.Parent = ServerStorage
	collectAll = b
end

------------------------------------------------------------------ lugares
type Place = { name: string, cat: string, pos: Vector3 }

local K = 1 / 0.28
-- Blender (m) -> Roblox (studs), mesmo mapeamento do StationInterior
local function W(x: number, y: number, z: number): Vector3
	return Vector3.new(-404.571 + (x - 13) * K, 39.339 + (z - 10.455) * K, -908.303 - (y - 6.525) * K)
end

local LANDMARK_NAMES: { [string]: string } = {
	Hotel = "Grand Hotel",
	Cemetery = "Cemitério da Colina",
	FaceRock = "Pedra com Rosto",
	Plant = "Usina",
	SunMart = "Sunday Mart",
	Port = "Porto",
	Gym = "Ginásio",
	ParkKit = "Parque Shinmori",
	Pool = "Piscina",
	School = "Colégio Monte das Uvas",
	SchoolGround = "Campo do Colégio",
	Stadium = "Estádio",
	Tunnel = "Túnel da Floresta",
	Sole = "Ristorante Sole",
	Maruta = "Loja Maruta",
	Luna = "Café Luna",
	Garota = "Casa da Garota",
	Sakura = "Farmácia Sakura",
	Soba = "Soba do Rio",
}
local ICON_NAMES: { [string]: string } = {
	StarMart = "StarMart",
	GhostAlley = "Beco Fantasma",
	ArtistHouse = "Casa do Mangaká",
	OldMansion = "Mansão Abandonada",
	StationPlaza = "Praça da Estação",
	FamilyHome = "Casa da Família",
	CafeBoulevard = "Café Boulevard",
	TraditionalHouse = "Casa Tradicional",
}

local mapParams = RaycastParams.new()
mapParams.FilterType = Enum.RaycastFilterType.Exclude

-- acha chão seco perto de um ponto (tenta o próprio ponto e anéis em volta)
local function groundNear(p: Vector3, radius: number): Vector3?
	local chars = {}
	for _, pl in Players:GetPlayers() do
		if pl.Character then
			table.insert(chars, pl.Character)
		end
	end
	mapParams.FilterDescendantsInstances = chars
	local tries = { Vector3.zero }
	for ring = 1, 3 do
		local r = radius * ring / 3
		for i = 0, 7 do
			local a = i * math.pi / 4
			table.insert(tries, Vector3.new(math.cos(a) * r, 0, math.sin(a) * r))
		end
	end
	for _, off in tries do
		local from = Vector3.new(p.X + off.X, 400, p.Z + off.Z)
		local hit = workspace:Raycast(from, Vector3.new(0, -460, 0), mapParams)
		if hit and hit.Material ~= Enum.Material.Water and hit.Position.Y > -8 then
			return hit.Position + Vector3.new(0, 4, 0)
		end
	end
	return nil
end

local function outsideOf(model: Model): Vector3?
	local cf, size = model:GetBoundingBox()
	local c = cf.Position
	-- lados da caixa, do mais curto para o mais longo, um pouco para fora
	local sides = {
		c + Vector3.new(0, 0, size.Z / 2 + 10),
		c - Vector3.new(0, 0, size.Z / 2 + 10),
		c + Vector3.new(size.X / 2 + 10, 0, 0),
		c - Vector3.new(size.X / 2 + 10, 0, 0),
	}
	for _, s in sides do
		local g = groundNear(s, 0)
		if g then
			return g
		end
	end
	return groundNear(c, math.max(size.X, size.Z) / 2 + 20)
end

local placeCache: { Place }? = nil
local function buildPlaces(): { Place }
	if placeCache then
		return placeCache
	end
	local list: { Place } = {}
	local function add(name: string, cat: string, pos: Vector3?)
		if pos then
			table.insert(list, { name = name, cat = cat, pos = pos })
		end
	end
	local spawn = workspace:FindFirstChildWhichIsA("SpawnLocation", true)
	add("Spawn", "Estação", spawn and (spawn :: SpawnLocation).Position + Vector3.new(0, 4, 0))
	add("Plataforma do trem", "Estação", Vector3.new(-380, 12, -914))
	add("Hall (térreo)", "Estação", W(14, 1, 1.25) + Vector3.new(0, 3, 0))
	add("Sala de espera (2º andar)", "Estação", W(-2, 1, 4.4) + Vector3.new(0, 3, 0))
	add("Sala de controle (2º andar)", "Estação", W(29, 1, 4.4) + Vector3.new(0, 3, 0))
	add("Galeria de lojas", "Estação", W(-28, -1.5, 0.3) + Vector3.new(0, 3, 0))
	for _, p in CollectionService:GetTagged("IxPortal") do
		local t = p:GetAttribute("Target")
		if typeof(t) == "Vector3" then
			if p.Name == "PassageTrigger" then
				add("Sala secreta da torre", "Estação", t + Vector3.new(0, 1, 0))
			elseif p.Name == "ExitTrigger" then
				add("Loja de mangá", "Estação", t + Vector3.new(0, 1, 0))
			end
		end
	end

	local mc = workspace:FindFirstChild("MoriohCho")
	local icons = mc and mc:FindFirstChild("Icons")
	if icons then
		for key, label in ICON_NAMES do
			local m = icons:FindFirstChild(key)
			if m and m:IsA("Model") then
				add(label, "Cidade", outsideOf(m))
			end
		end
	end
	local lms = mc and mc:FindFirstChild("Landmarks")
	if lms then
		for key, label in LANDMARK_NAMES do
			local m = lms:FindFirstChild(key)
			if m and m:IsA("Model") then
				add(label, "Cidade", outsideOf(m))
			end
		end
	end
	-- telhados com escada
	local street = mc and mc:FindFirstChild("Street")
	local ladders = street and street:FindFirstChild("RoofLadders")
	for _, n in { "Hotel", "SunMart", "Maruta" } do
		local l = ladders and ladders:FindFirstChild("RoofLadder_" .. n)
		local t = l and l:FindFirstChild("Truss")
		if t and t:IsA("BasePart") then
			local top = t.Position + Vector3.new(0, t.Size.Y / 2 + 3, 0) + t.CFrame.LookVector * 5
			add("Telhado: " .. (LANDMARK_NAMES[n] or n), "Telhados", top)
		end
	end
	-- esgoto
	local halls = {}
	for _, z in CollectionService:GetTagged("PVPZone") do
		if z:IsA("BasePart") then
			table.insert(halls, z)
		end
	end
	table.sort(halls, function(a, b)
		return tostring(a:GetAttribute("HallName")) < tostring(b:GetAttribute("HallName"))
	end)
	for _, z in halls do
		local zp = z :: BasePart
		local hit = workspace:Raycast(zp.Position + Vector3.new(0, 5, 0), Vector3.new(0, -40, 0), mapParams)
		add("Esgoto: " .. tostring(zp:GetAttribute("HallName")), "Esgoto", if hit then hit.Position + Vector3.new(0, 4, 0) else zp.Position)
	end
	table.sort(list, function(a, b)
		if a.cat ~= b.cat then
			return a.cat < b.cat
		end
		return a.name < b.name
	end)
	placeCache = list
	return list
end

------------------------------------------------------------------ itens / segredos
type Item = { id: string, title: string, cat: string, inst: Instance }
local function listItems(): { Item }
	local items: { Item } = {}
	for _, inst in CollectionService:GetTagged("IxCollect") do
		table.insert(items, {
			id = "c:" .. tostring(inst:GetAttribute("Id")),
			title = tostring(inst:GetAttribute("Title") or inst.Name) .. " (" .. tostring(inst:GetAttribute("Id")) .. ")",
			cat = "Itens",
			inst = inst,
		})
	end
	for i, pp in CollectionService:GetTagged("EasterEgg") do
		table.insert(items, {
			id = "e:" .. i,
			title = tostring(pp:GetAttribute("EggTitle") or pp.Name),
			cat = "Segredos",
			inst = pp,
		})
	end
	table.sort(items, function(a, b)
		if a.cat ~= b.cat then
			return a.cat < b.cat
		end
		return a.title < b.title
	end)
	return items
end

local function positionOf(inst: Instance): Vector3?
	local node: Instance? = inst
	while node do
		if node:IsA("BasePart") then
			return node.Position
		elseif node:IsA("Model") then
			return node:GetPivot().Position
		elseif node:IsA("Attachment") then
			return node.WorldPosition
		end
		node = node.Parent
	end
	return nil
end

------------------------------------------------------------------ ações
local function teleport(plr: Player, pos: Vector3)
	local char = plr.Character
	if not char then
		return
	end
	pcall(function()
		plr:RequestStreamAroundAsync(pos, 5)
	end)
	char:PivotTo(CFrame.new(pos) * char:GetPivot().Rotation)
	local root = char:FindFirstChild("HumanoidRootPart")
	if root and root:IsA("BasePart") then
		root.AssemblyLinearVelocity = Vector3.zero
	end
end

remote.OnServerInvoke = function(plr: Player, action: any, arg: any): any
	if not isAdmin(plr) or typeof(action) ~= "string" then
		return nil
	end
	if action == "places" then
		local out = {}
		for i, p in buildPlaces() do
			table.insert(out, { i = i, name = p.name, cat = p.cat })
		end
		return out
	elseif action == "tp" and typeof(arg) == "number" then
		local p = buildPlaces()[arg]
		if p then
			teleport(plr, p.pos)
		end
		return true
	elseif action == "items" then
		local out = {}
		for _, it in listItems() do
			table.insert(out, { id = it.id, title = it.title, cat = it.cat })
		end
		return out
	elseif action == "tpitem" and typeof(arg) == "string" then
		for _, it in listItems() do
			if it.id == arg then
				local pos = positionOf(it.inst)
				if pos then
					teleport(plr, pos + Vector3.new(0, 4, 0) + Vector3.new(3, 0, 3))
				end
			end
		end
		return true
	elseif action == "collectall" then
		(collectAll :: BindableEvent):Fire(plr)
		return true
	elseif action == "time" then
		if typeof(arg) == "number" then
			Lighting:SetAttribute("ClockOverride", math.clamp(arg, 0, 24))
		else
			Lighting:SetAttribute("ClockOverride", nil)
		end
		return true
	elseif action == "heal" then
		local hum = plr.Character and plr.Character:FindFirstChildOfClass("Humanoid")
		if hum then
			hum.Health = hum.MaxHealth
		end
		return true
	elseif action == "god" then
		local hum = plr.Character and plr.Character:FindFirstChildOfClass("Humanoid")
		if hum then
			local on = arg == true
			hum.MaxHealth = if on then math.huge else 100
			hum.Health = hum.MaxHealth
		end
		return true
	elseif action == "respawn" then
		plr:LoadCharacter()
		return true
	elseif action == "finished" then
		-- teste: simula ter zerado o jogo (libera túmulos e cripta do cemitério)
		plr:SetAttribute("ZerouJogo", arg == true)
		return true
	elseif action == "standpunch" then
		-- teste da destruição de casas (até existirem stands de verdade)
		local bp = plr:FindFirstChildOfClass("Backpack")
		local has = (bp and bp:FindFirstChild("StandPunchTest")) or (plr.Character and plr.Character:FindFirstChild("StandPunchTest"))
		if bp and not has then
			local tool = Instance.new("Tool")
			tool.Name = "StandPunchTest"
			tool.ToolTip = "Soco do Stand (teste)"
			tool.RequiresHandle = false
			tool.CanBeDropped = false
			tool.Parent = bp
		end
		return true
	elseif action == "regen" then
		local ev = game:GetService("ServerStorage"):FindFirstChild("DestructionEvents")
		local f = ev and ev:FindFirstChild("RegenAll")
		if f and f:IsA("BindableFunction") then
			f:Invoke()
		end
		return true
	end
	return nil
end

-- o cliente usa isto só para saber se mostra o comando /adm (o servidor confere de novo a cada ação)
Players.PlayerAdded:Connect(function(plr)
	if isAdmin(plr) then
		plr:SetAttribute("DevAdmin", true)
	end
end)
for _, plr in Players:GetPlayers() do
	if isAdmin(plr) then
		plr:SetAttribute("DevAdmin", true)
	end
end
