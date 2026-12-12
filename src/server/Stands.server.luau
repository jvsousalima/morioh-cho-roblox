--!strict
-- Stands + PvP (servidor). O servidor decide tudo: recarga, energia, dano, zona segura.
-- O cliente (StandClient) só manda "quero usar X mirando em Y" e mostra o HUD/efeitos.
--
-- • Flechas espalhadas no mapa (pegar com E/segurar). Usar a flecha (ferramenta) sorteia um
--   stand aleatório, com chance de skin. Os dados ficam salvos (DataStore).
-- • Q invoca/guarda o stand (boneco de teste flutuando atrás do jogador).
-- • Clique segurado = rajada; Z X C V = habilidades; F = defesa; esquiva = tecla provisória.
-- • Energia: cada golpe gasta; recarrega sozinha. Defesa gasta energia por golpe defendido;
--   energia zerada defendendo = defesa quebra (atordoa).
-- • Zona segura: dentro dos estabelecimentos ninguém toma dano, A MENOS QUE esteja em combate
--   (bateu ou apanhou nos últimos Combat.CombatTag segundos).
-- • Golpes também quebram casas (DestructionEvents.Hit), com o nº de blocos de cada habilidade.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")
local RunService = game:GetService("RunService")
local DataStoreService = game:GetService("DataStoreService")
local HttpService = game:GetService("HttpService")

local StandData = require(ReplicatedStorage:WaitForChild("Common"):WaitForChild("StandData"))
local C = StandData.Combat

local destructEvents = ServerStorage:WaitForChild("DestructionEvents")
local bfHit = destructEvents:WaitForChild("Hit") :: BindableFunction
local bfRestoreNear = destructEvents:WaitForChild("RestoreNear", 10) :: BindableFunction?

------------------------------------------------------------------ remotes
local remotes = Instance.new("Folder")
remotes.Name = "StandRemotes"
local function re(name: string): RemoteEvent
	local r = Instance.new("RemoteEvent")
	r.Name = name
	r.Parent = remotes
	return r
end
local evSummon = re("Summon") -- c->s
local evAbility = re("Ability") -- c->s (abilityId, aim)
local evBlock = re("Block") -- c->s (bool)
local evDash = re("Dash") -- c->s
local evUseArrow = re("UseArrow") -- c->s
local evSaveLayout = re("SaveLayout") -- c->s (json)
local evUseFruit = re("UseFruit") -- c->s
local evAddStat = re("AddStat") -- c->s (statId, quantos)
local evRoll = re("Roll") -- s->c (standId, skinId)
local evCd = re("Cooldown") -- s->c (abilityId, seconds)
local evFx = re("Fx") -- s->all (kind, data)
local evKnock = re("Knock") -- s->vítima (velocity, stun)
remotes.Parent = ReplicatedStorage

local standsFolder = Instance.new("Folder")
standsFolder.Name = "Stands"
standsFolder.Parent = workspace

local rng = Random.new()

------------------------------------------------------------------ estado por jogador
type PState = {
	stand: string?,
	skin: string?,
	summoned: boolean,
	model: Model?,
	targetAtt: Attachment?,
	cds: { [string]: number },
	energy: number,
	lastSpend: number,
	blocking: boolean,
	stunUntil: number,
	iframeUntil: number,
	combatUntil: number,
	frozenUntil: number,
	dashAt: number,
	summonAt: number,
	attackUntil: number,
	layout: string,
	loaded: boolean,
	arrowsSaved: number,
	fruitsSaved: number,
	rolling: boolean,
	dazedUntil: number,
	level: number,
	xp: number,
	points: number,
	stats: { [string]: number },
	blockXpStart: number,
	blockXpGot: number,
}
local states: { [Player]: PState } = {}

local function now(): number
	return os.clock()
end

local function rootOf(plr: Player): BasePart?
	local ch = plr.Character
	return ch and ch:FindFirstChild("HumanoidRootPart") :: BasePart?
end
local function humOf(plr: Player): Humanoid?
	local ch = plr.Character
	return ch and ch:FindFirstChildOfClass("Humanoid")
end

------------------------------------------------------------------ zonas seguras
-- caixas em volta dos estabelecimentos (e do spawn)
local safeBoxes: { { cf: CFrame, half: Vector3 } } = {}
local function addSafe(inst: Instance?, pad: number)
	if not inst then
		return
	end
	local cf, size
	if inst:IsA("Model") then
		cf, size = inst:GetBoundingBox()
	elseif inst:IsA("BasePart") then
		cf, size = inst.CFrame, inst.Size
	elseif inst:IsA("Folder") then
		-- pasta: caixa de todas as peças
		local mn, mx = Vector3.one * 1e9, -Vector3.one * 1e9
		local any = false
		for _, d in inst:GetDescendants() do
			if d:IsA("BasePart") then
				any = true
				mn = mn:Min(d.Position - d.Size / 2)
				mx = mx:Max(d.Position + d.Size / 2)
			end
		end
		if not any then
			return
		end
		cf, size = CFrame.new((mn + mx) / 2), mx - mn
	else
		return
	end
	table.insert(safeBoxes, { cf = cf, half = size / 2 + Vector3.new(pad, pad + 6, pad) })
end
task.spawn(function()
	local world = workspace:WaitForChild("MoriohCho", 30)
	if not world then
		return
	end
	local lm = world:FindFirstChild("Landmarks")
	local icons = world:FindFirstChild("Icons")
	-- estabelecimentos: escola, lojas, café, restaurantes, hotel, academia, estação
	for _, n in { "School", "SunMart", "Hotel", "Sole", "Soba", "Luna", "Maruta", "Gym" } do
		addSafe(lm and lm:FindFirstChild(n), 3)
	end
	for _, n in { "Station", "CafeBoulevard", "StarMart" } do
		addSafe(icons and icons:FindFirstChild(n), 3)
	end
	addSafe(workspace:FindFirstChild("MoriohSpawn"), 12)
end)

local function inSafe(pos: Vector3): boolean
	for _, b in safeBoxes do
		local lp = b.cf:PointToObjectSpace(pos)
		if math.abs(lp.X) < b.half.X and math.abs(lp.Y) < b.half.Y and math.abs(lp.Z) < b.half.Z then
			return true
		end
	end
	return false
end

------------------------------------------------------------------ dados salvos
local store: DataStore? = nil
pcall(function()
	store = DataStoreService:GetDataStore("StandProfile_v1")
end)

local function itemCount(plr: Player, name: string): number
	local n = 0
	for _, where in { plr:FindFirstChild("Backpack"), plr.Character } do
		if where then
			for _, t in where:GetChildren() do
				if t:IsA("Tool") and t.Name == name then
					n += 1
				end
			end
		end
	end
	return n
end

------------------------------------------------------------------ flecha (ferramenta)
local function makeArrowTool(): Tool
	local tool = Instance.new("Tool")
	tool.Name = "Flecha"
	tool.ToolTip = "Clique para usar: sorteia um stand"
	tool.CanBeDropped = false
	tool.Grip = CFrame.new(0, -0.6, 0) * CFrame.Angles(math.rad(-90), 0, 0)
	local h = Instance.new("Part")
	h.Name = "Handle"
	h.Size = Vector3.new(0.25, 3, 0.25)
	h.Color = Color3.fromHex("c9a24a")
	h.Material = Enum.Material.Metal
	h.CanCollide = false
	h.Massless = true
	h.Parent = tool
	local tip = Instance.new("Part")
	tip.Name = "Tip"
	tip.Shape = Enum.PartType.Wedge
	tip.Size = Vector3.new(0.15, 0.7, 0.55)
	tip.Color = Color3.fromHex("f0d27a")
	tip.Material = Enum.Material.Metal
	tip.CanCollide = false
	tip.Massless = true
	tip.CFrame = h.CFrame * CFrame.new(0, 1.85, 0)
	local w = Instance.new("WeldConstraint")
	w.Part0 = h
	w.Part1 = tip
	w.Parent = tip
	tip.Parent = tool
	return tool
end

local function giveArrows(plr: Player, n: number)
	local bp = plr:FindFirstChild("Backpack")
	if not bp then
		return
	end
	for _ = 1, n do
		makeArrowTool().Parent = bp
	end
end

-- fruta Rokakaca: comer tira o stand (para poder usar outra flecha)
local FRUIT_COLOR = Color3.fromHex("d77fb0")
local function makeFruitTool(): Tool
	local tool = Instance.new("Tool")
	tool.Name = "Rokakaca"
	tool.ToolTip = "Clique para comer: tira o seu stand"
	tool.CanBeDropped = false
	local h = Instance.new("Part")
	h.Name = "Handle"
	h.Shape = Enum.PartType.Ball
	h.Size = Vector3.new(1, 1, 1)
	h.Color = FRUIT_COLOR
	h.Material = Enum.Material.SmoothPlastic
	h.CanCollide = false
	h.Massless = true
	h.Parent = tool
	local leaf = Instance.new("Part")
	leaf.Name = "Leaf"
	leaf.Size = Vector3.new(0.5, 0.08, 0.3)
	leaf.Color = Color3.fromHex("5f9e4a")
	leaf.CanCollide = false
	leaf.Massless = true
	leaf.CFrame = h.CFrame * CFrame.new(0.15, 0.52, 0) * CFrame.Angles(0, 0, math.rad(20))
	local w = Instance.new("WeldConstraint")
	w.Part0 = h
	w.Part1 = leaf
	w.Parent = leaf
	leaf.Parent = tool
	return tool
end
local function giveFruits(plr: Player, n: number)
	local bp = plr:FindFirstChild("Backpack")
	if not bp then
		return
	end
	for _ = 1, n do
		makeFruitTool().Parent = bp
	end
end

------------------------------------------------------------------ flechas no mapa
local pickupFolder = Instance.new("Folder")
pickupFolder.Name = "ArrowPickups"
pickupFolder.Parent = workspace

local spawnParts: { BasePart } = {}
local function collectSpawnParts()
	local world = workspace:FindFirstChild("MoriohCho")
	local roads = world and world:FindFirstChild("Greybox") and world.Greybox:FindFirstChild("Roads")
	if roads then
		for _, d in roads:GetDescendants() do
			if d:IsA("BasePart") and d.Size.Y < 4 and math.max(d.Size.X, d.Size.Z) > 12 then
				table.insert(spawnParts, d)
			end
		end
	end
end

local function randomSpot(): Vector3?
	for _ = 1, 12 do
		local p = spawnParts[rng:NextInteger(1, #spawnParts)]
		if not p then
			return nil
		end
		local lp = Vector3.new(rng:NextNumber(-0.45, 0.45) * p.Size.X, 0, rng:NextNumber(-0.45, 0.45) * p.Size.Z)
		local top = p.CFrame:PointToWorldSpace(lp) + Vector3.new(0, 40, 0)
		local params = RaycastParams.new()
		params.FilterType = Enum.RaycastFilterType.Exclude
		params.FilterDescendantsInstances = { pickupFolder, standsFolder }
		local res = workspace:Raycast(top, Vector3.new(0, -80, 0), params)
		if res and res.Instance == p and not inSafe(res.Position) then
			return res.Position
		end
	end
	return nil
end

local function decorate(part: BasePart, color: Color3)
	local glow = Instance.new("PointLight")
	glow.Color = color
	glow.Range = 8
	glow.Brightness = 1.5
	glow.Parent = part
	local sp = Instance.new("ParticleEmitter")
	sp.Texture = "rbxasset://textures/particles/sparkles_main.dds"
	sp.Color = ColorSequence.new(color)
	sp.LightEmission = 1
	sp.Size = NumberSequence.new(0.35, 0)
	sp.Lifetime = NumberRange.new(0.6, 1.2)
	sp.Rate = 6
	sp.Speed = NumberRange.new(0.5, 1.5)
	sp.Parent = part
end

-- kind = "arrow" | "fruit"
local spawnPickup: (string) -> ()
spawnPickup = function(kind: string)
	local pos = randomSpot()
	if not pos then
		task.delay(10, spawnPickup, kind)
		return
	end
	local m = Instance.new("Model")
	local body = Instance.new("Part")
	body.Anchored = true
	body.CanCollide = false
	if kind == "arrow" then
		m.Name = "FlechaNoChao"
		body.Name = "Shaft"
		body.Size = Vector3.new(0.3, 3.2, 0.3)
		body.Color = Color3.fromHex("c9a24a")
		body.Material = Enum.Material.Metal
		body.CFrame = CFrame.new(pos + Vector3.new(0, 1.4, 0)) * CFrame.Angles(0, 0, math.rad(18))
		decorate(body, Color3.fromHex("ffd66b"))
	else
		m.Name = "RokakacaNoChao"
		body.Name = "Fruit"
		body.Shape = Enum.PartType.Ball
		body.Size = Vector3.new(1.2, 1.2, 1.2)
		body.Color = FRUIT_COLOR
		body.CFrame = CFrame.new(pos + Vector3.new(0, 0.6, 0))
		decorate(body, Color3.fromHex("ffb3dc"))
	end
	body.Parent = m
	local pp = Instance.new("ProximityPrompt")
	pp.ActionText = if kind == "arrow" then "Pegar flecha" else "Pegar fruta"
	pp.ObjectText = if kind == "arrow" then "Flecha misteriosa" else "Rokakaca"
	pp.HoldDuration = 0.4
	pp.MaxActivationDistance = 9
	pp.RequiresLineOfSight = false
	pp.Parent = body
	pp.Triggered:Connect(function(plr)
		if not m.Parent then
			return
		end
		m:Destroy()
		if kind == "arrow" then
			giveArrows(plr, 1)
		else
			giveFruits(plr, 1)
		end
		evFx:FireClient(plr, if kind == "arrow" then "arrowPicked" else "fruitPicked", {})
		task.delay(if kind == "arrow" then C.ArrowRespawn else C.FruitRespawn, spawnPickup, kind)
	end)
	m.PrimaryPart = body
	m.Parent = pickupFolder
end

task.spawn(function()
	workspace:WaitForChild("MoriohCho", 30)
	task.wait(3)
	collectSpawnParts()
	for _ = 1, C.ArrowSpawnCount do
		spawnPickup("arrow")
	end
	for _ = 1, C.FruitSpawnCount do
		spawnPickup("fruit")
	end
end)

------------------------------------------------------------------ boneco do stand (provisório)
local function buildDummy(plr: Player, s: PState): Model?
	local root = rootOf(plr)
	if not root or not s.stand then
		return nil
	end
	local data = StandData.ById[s.stand]
	local color = StandData.skinColor(s.stand, s.skin)
	local m = Instance.new("Model")
	m.Name = "Stand_" .. plr.Name
	m:SetAttribute("Owner", plr.UserId)
	m:SetAttribute("StandId", s.stand)
	m:SetAttribute("StandName", data and data.name or "?")
	local function part(name: string, size: Vector3, off: CFrame, body: BasePart?): BasePart
		local p = Instance.new("Part")
		p.Name = name
		p.Size = size
		p.Color = color
		p.Material = Enum.Material.SmoothPlastic
		p.Transparency = 0.15
		p.CanCollide = false
		p.CanQuery = false
		p.CanTouch = false
		p.Massless = true
		p.CastShadow = false
		if body then
			p.CFrame = body.CFrame * off
			local w = Instance.new("Weld")
			w.Name = "J"
			w.Part0 = body
			w.Part1 = p
			w.C0 = off
			w.Parent = p
		end
		p.Parent = m
		return p
	end
	local torso = part("Torso", Vector3.new(2, 2, 1), CFrame.new(), nil)
	torso.CFrame = root.CFrame * CFrame.new(1.8, 1.2, 2.6)
	torso.Massless = false
	part("Head", Vector3.new(1.2, 1.2, 1.2), CFrame.new(0, 1.6, 0), torso)
	part("LeftArm", Vector3.new(0.9, 2, 0.9), CFrame.new(-1.45, 0, 0), torso)
	part("RightArm", Vector3.new(0.9, 2, 0.9), CFrame.new(1.45, 0, 0), torso)
	part("LeftLeg", Vector3.new(0.9, 1.8, 0.9), CFrame.new(-0.5, -1.9, 0.1) * CFrame.Angles(math.rad(-15), 0, 0), torso)
	part("RightLeg", Vector3.new(0.9, 1.8, 0.9), CFrame.new(0.5, -1.9, 0.1) * CFrame.Angles(math.rad(-10), 0, 0), torso)
	-- olhos para dar cara de "boneco"
	local face = Instance.new("Decal")
	face.Texture = "rbxasset://textures/face.png"
	face.Face = Enum.NormalId.Front
	face.Parent = m:FindFirstChild("Head")
	m.PrimaryPart = torso

	-- segue o jogador com AlignPosition/AlignOrientation
	local target = Instance.new("Attachment")
	target.Name = "StandTarget"
	target.CFrame = CFrame.new(1.8, 1.2, 2.6)
	target.Parent = root
	local a0 = Instance.new("Attachment")
	a0.Parent = torso
	local ap = Instance.new("AlignPosition")
	ap.Attachment0 = a0
	ap.Attachment1 = target
	ap.MaxForce = 1e6
	ap.Responsiveness = 60
	ap.Parent = torso
	local ao = Instance.new("AlignOrientation")
	ao.Attachment0 = a0
	ao.Attachment1 = target
	ao.MaxTorque = 1e6
	ao.Responsiveness = 50
	ao.Parent = torso
	m.Parent = standsFolder
	pcall(function()
		torso:SetNetworkOwner(plr)
	end)
	s.targetAtt = target
	return m
end

local function unsummon(plr: Player, s: PState)
	s.summoned = false
	if s.model then
		s.model:Destroy()
		s.model = nil
	end
	if s.targetAtt then
		s.targetAtt:Destroy()
		s.targetAtt = nil
	end
	plr:SetAttribute("Summoned", false)
end

local function summon(plr: Player, s: PState): boolean
	if not s.stand then
		return false
	end
	if s.summoned and s.model and s.model.Parent then
		return true
	end
	s.model = buildDummy(plr, s)
	s.summoned = s.model ~= nil
	plr:SetAttribute("Summoned", s.summoned)
	if s.summoned then
		evFx:FireAllClients("summon", { model = s.model })
	end
	return s.summoned
end

-- stand vai para a frente enquanto ataca e volta para trás depois
local function standForward(s: PState, dur: number)
	s.attackUntil = math.max(s.attackUntil, now() + dur)
	if s.targetAtt then
		s.targetAtt.CFrame = CFrame.new(0, 0.6, -3.2)
	end
	if s.model then
		s.model:SetAttribute("Attacking", true)
	end
end

------------------------------------------------------------------ combate
local function tagCombat(s: PState)
	s.combatUntil = now() + C.CombatTag
end

local function spend(s: PState, amount: number): boolean
	if s.energy < amount then
		return false
	end
	s.energy -= amount
	s.lastSpend = now()
	return true
end

local function protected(plr: Player, s: PState): boolean
	local root = rootOf(plr)
	if not root then
		return true
	end
	return now() > s.combatUntil and inSafe(root.Position)
end

------------------------------------------------------------------ level / XP / status
local P = StandData.Progress
local function statPer(id: string): number
	for _, st in StandData.Stats do
		if st.id == id then
			return st.per
		end
	end
	return 0
end
local function maxEnergy(s: PState): number
	return C.MaxEnergy + (s.stats.estamina or 0) * statPer("estamina")
end
local function dmgMult(s: PState?): number
	return if s then 1 + (s.stats.forca or 0) * statPer("forca") else 1
end
local function defMult(s: PState): number
	return 1 - math.min((s.stats.defesa or 0) * statPer("defesa"), StandData.MaxDefense)
end

local function publishProgress(plr: Player, s: PState)
	plr:SetAttribute("Level", s.level)
	plr:SetAttribute("Xp", math.floor(s.xp))
	plr:SetAttribute("XpNext", StandData.xpToNext(s.level))
	plr:SetAttribute("Points", s.points)
	for id, v in s.stats do
		plr:SetAttribute("Stat_" .. id, v)
	end
	plr:SetAttribute("MaxEnergy", maxEnergy(s))
end

local function applyStats(plr: Player, s: PState)
	local hum = humOf(plr)
	if hum then
		local mx = 100 + (s.stats.vida or 0) * statPer("vida")
		local frac = hum.Health / math.max(hum.MaxHealth, 1)
		hum.MaxHealth = mx
		hum.Health = math.clamp(frac * mx, 0, mx)
	end
	publishProgress(plr, s)
end

local function addXp(plr: Player, s: PState, amount: number)
	if amount <= 0 or s.level >= P.MaxLevel then
		return
	end
	s.xp += amount
	local ups = 0
	while s.level < P.MaxLevel and s.xp >= StandData.xpToNext(s.level) do
		s.xp -= StandData.xpToNext(s.level)
		s.level += 1
		s.points += P.PointsPerLevel
		ups += 1
	end
	publishProgress(plr, s)
	if ups > 0 then
		evFx:FireClient(plr, "levelUp", { level = s.level, points = s.points })
	end
end

-- aplica um golpe em um jogador. Retorna true se acertou.
local function damagePlayer(attacker: Player, victim: Player, ab: StandData.Ability, dir: Vector3): boolean
	local vs = states[victim]
	local hum = humOf(victim)
	local root = rootOf(victim)
	if not vs or not hum or not root or hum.Health <= 0 then
		return false
	end
	if now() < vs.iframeUntil then
		return false
	end
	if protected(victim, vs) then
		return false
	end
	local as = states[attacker]
	if as then
		tagCombat(as)
	end
	tagCombat(vs)
	local dmg = ab.damage * dmgMult(as) * defMult(vs)
	local stun = ab.stun
	local knock = ab.knock
	local blocked = false
	if vs.blocking then
		if ab.guardBreak then
			-- golpe que quebra a defesa: leva metade do dano e fica desnorteado
			vs.blocking = false
			victim:SetAttribute("Blocking", false)
			dmg *= 0.5
			stun = C.DazeTime
			vs.dazedUntil = now() + C.DazeTime
			evFx:FireAllClients("guardBreak", { pos = root.Position, victim = victim.UserId, dazed = C.DazeTime })
		else
			blocked = true
			vs.energy = math.max(vs.energy - C.BlockEnergyPerHit, 0)
			vs.lastSpend = now()
			dmg *= (1 - C.BlockReduction)
			stun = 0
			knock *= 0.2
			if vs.energy <= 0 then
				-- energia acabou defendendo: defesa quebra
				vs.blocking = false
				victim:SetAttribute("Blocking", false)
				stun = C.GuardBreakStun
				vs.dazedUntil = now() + C.GuardBreakStun
				evFx:FireAllClients("guardBreak", { pos = root.Position, victim = victim.UserId, dazed = C.GuardBreakStun })
			end
		end
	end
	hum:TakeDamage(dmg)
	if as then
		addXp(attacker, as, dmg * P.XpPerDamage)
	end
	hum:SetAttribute("LastHitBy", attacker.UserId)
	if stun > 0 then
		vs.stunUntil = math.max(vs.stunUntil, now() + stun)
	end
	local fd = Vector3.new(dir.X, 0, dir.Z)
	if fd.Magnitude < 0.05 then
		fd = Vector3.new(0, 0, 1)
	end
	local vel = fd.Unit * knock + Vector3.new(0, if knock > 30 then knock * 0.35 else 0, 0)
	if knock > 0 or stun > 0 then
		evKnock:FireClient(victim, vel, stun)
	end
	evFx:FireAllClients("hit", {
		pos = root.Position,
		victim = victim.UserId,
		attacker = attacker.UserId,
		ability = ab.id,
		kind = ab.kind,
		stand = as and as.stand or "",
		blocked = blocked,
		dmg = dmg,
	})
	return true
end

-- primeiro ponto de parede/obstáculo na direção do golpe (para quebrar a casa no lugar certo)
local function wallPoint(plr: Player, origin: Vector3, dir: Vector3, dist: number): Vector3?
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = { plr.Character :: Instance, standsFolder, pickupFolder }
	local res = workspace:Raycast(origin, dir * dist, params)
	return res and res.Position
end

local function doAbility(plr: Player, s: PState, ab: StandData.Ability, aim: Vector3)
	local root = rootOf(plr)
	if not root then
		return
	end
	local origin = root.Position
	local toAim = aim - origin
	if toAim.Magnitude < 0.1 then
		toAim = root.CFrame.LookVector
	end
	local dir = toAim.Unit
	local flat = Vector3.new(dir.X, 0, dir.Z)
	if flat.Magnitude < 0.05 then
		flat = Vector3.new(root.CFrame.LookVector.X, 0, root.CFrame.LookVector.Z)
	end
	flat = flat.Unit

	if ab.kind == "special" then
		if ab.id == "timestop" then
			local dur = ab.duration or 4
			standForward(s, 0.8)
			local frozen = {}
			for _, other in Players:GetPlayers() do
				local os_ = states[other]
				local r = rootOf(other)
				if other ~= plr and os_ and r and (r.Position - origin).Magnitude < ab.radius and not protected(other, os_) then
					os_.frozenUntil = now() + dur
					table.insert(frozen, other.UserId)
				end
			end
			tagCombat(s)
			evFx:FireAllClients("timestop", { caster = plr.UserId, pos = origin, radius = ab.radius, dur = dur, frozen = frozen })
		elseif ab.id == "repair" then
			standForward(s, 0.6)
			local n = if bfRestoreNear then bfRestoreNear:Invoke(origin, ab.radius) else 0
			evFx:FireAllClients("repair", { pos = origin, radius = ab.radius, houses = n })
		elseif ab.id == "heal" then
			standForward(s, 0.6)
			for _, other in Players:GetPlayers() do
				local r = rootOf(other)
				local h = humOf(other)
				if r and h and h.Health > 0 and (r.Position - origin).Magnitude < ab.radius then
					h.Health = math.min(h.Health - ab.damage, h.MaxHealth)
				end
			end
			evFx:FireAllClients("heal", { pos = origin, radius = ab.radius })
		end
		return
	end

	-- centro do golpe
	local center: Vector3
	if ab.kind == "area" and ab.range <= 0 then
		center = origin
	elseif ab.range > 10 then
		center = origin + dir * math.min(toAim.Magnitude, ab.range)
	else
		center = origin + flat * (ab.range * 0.6)
	end
	standForward(s, if ab.kind == "barrage" then 0.35 else 0.7)

	-- jogadores
	local hits = 0
	for _, other in Players:GetPlayers() do
		if other ~= plr then
			local r = rootOf(other)
			if r and (r.Position - center).Magnitude <= ab.radius + 1.5 then
				local d = if ab.kind == "area" then (r.Position - center) else flat
				if d.Magnitude < 0.1 then
					d = flat
				end
				if damagePlayer(plr, other, ab, d.Unit) then
					hits += 1
				end
			end
		end
	end

	-- casas
	if ab.blocks[2] > 0 then
		local pt: Vector3? = nil
		if ab.kind == "area" then
			pt = center
		else
			pt = wallPoint(plr, origin, (if ab.range > 10 then dir else flat), math.max(ab.range, 6))
		end
		if pt then
			local n = bfHit:Invoke(pt, rng:NextInteger(ab.blocks[1], ab.blocks[2]), ab.reach, plr)
			-- XP de quebrar casa, com teto por minuto
			if now() - s.blockXpStart > 60 then
				s.blockXpStart = now()
				s.blockXpGot = 0
			end
			local gain = math.min((tonumber(n) or 0) * P.XpPerBlock, P.XpBlockCapPerMin - s.blockXpGot)
			if gain > 0 then
				s.blockXpGot += gain
				addXp(plr, s, gain)
			end
		end
	end

	if ab.kind ~= "barrage" or hits > 0 then
		evFx:FireAllClients("swing", { attacker = plr.UserId, ability = ab.id, kind = ab.kind, pos = center, radius = ab.radius, stand = s.stand })
	end
end

------------------------------------------------------------------ remotes
local function canAct(s: PState): boolean
	local t = now()
	return t >= s.stunUntil and t >= s.frozenUntil and not s.rolling
end

evSummon.OnServerEvent:Connect(function(plr)
	local s = states[plr]
	if not s or not s.stand then
		return
	end
	if now() - s.summonAt < C.SummonCooldown then
		return
	end
	s.summonAt = now()
	if s.summoned then
		unsummon(plr, s)
	else
		summon(plr, s)
	end
end)

evAbility.OnServerEvent:Connect(function(plr, abilityId: any, aim: any)
	local s = states[plr]
	if not s or not s.stand or typeof(abilityId) ~= "string" or typeof(aim) ~= "Vector3" then
		return
	end
	if aim.X ~= aim.X or aim.Magnitude > 1e5 then -- NaN / absurdo
		return
	end
	local ab = StandData.ability(s.stand, abilityId)
	if not ab or not canAct(s) or s.blocking then
		return
	end
	local hum = humOf(plr)
	if not hum or hum.Health <= 0 then
		return
	end
	local cd = if ab.kind == "barrage" then (ab.tick or 0.11) * 0.9 else ab.cd
	if now() < (s.cds[ab.id] or 0) then
		return
	end
	local cost = if ab.kind == "barrage" then ab.energy * (ab.tick or 0.11) else ab.energy
	if not spend(s, cost) then
		return
	end
	if not s.summoned then
		summon(plr, s)
	end
	s.cds[ab.id] = now() + cd
	if ab.kind ~= "barrage" then
		evCd:FireClient(plr, ab.id, ab.cd)
	end
	doAbility(plr, s, ab, aim)
end)

evBlock.OnServerEvent:Connect(function(plr, on: any)
	local s = states[plr]
	if not s then
		return
	end
	local want = on == true and canAct(s) and s.energy > 0
	s.blocking = want
	plr:SetAttribute("Blocking", want)
end)

evDash.OnServerEvent:Connect(function(plr)
	local s = states[plr]
	if not s or not canAct(s) then
		return
	end
	if now() - s.dashAt < C.DashCooldown then
		return
	end
	if not spend(s, C.DashEnergy) then
		return
	end
	s.dashAt = now()
	s.iframeUntil = now() + C.DashIFrames
	evCd:FireClient(plr, "dash", C.DashCooldown)
	evFx:FireAllClients("dash", { userId = plr.UserId })
end)

-- flecha: quem NÃO tem stand ganha um aleatório na hora (sem roleta)
evUseArrow.OnServerEvent:Connect(function(plr)
	local s = states[plr]
	if not s or s.rolling then
		return
	end
	local ch = plr.Character
	local tool = ch and ch:FindFirstChild("Flecha")
	if not tool or not tool:IsA("Tool") then
		return
	end
	if s.stand then
		evFx:FireClient(plr, "notice", { text = "Você já tem um stand. Coma uma Rokakaca para tirar ele." })
		return
	end
	tool:Destroy()
	local standId, skin = StandData.roll(rng)
	s.stand = standId
	s.skin = skin
	table.clear(s.cds)
	plr:SetAttribute("Stand", standId)
	plr:SetAttribute("StandSkin", skin or "")
	evRoll:FireClient(plr, standId, skin)
end)

-- Rokakaca: tira o stand
evUseFruit.OnServerEvent:Connect(function(plr)
	local s = states[plr]
	if not s then
		return
	end
	local ch = plr.Character
	local tool = ch and ch:FindFirstChild("Rokakaca")
	if not tool or not tool:IsA("Tool") then
		return
	end
	if not s.stand then
		evFx:FireClient(plr, "notice", { text = "Você não tem stand para tirar." })
		return
	end
	tool:Destroy()
	unsummon(plr, s)
	s.stand = nil
	s.skin = nil
	table.clear(s.cds)
	plr:SetAttribute("Stand", "")
	plr:SetAttribute("StandSkin", "")
	evFx:FireClient(plr, "notice", { text = "Seu stand foi embora. Use uma flecha para despertar outro." })
end)

-- distribuir pontos de status
evAddStat.OnServerEvent:Connect(function(plr, statId: any, amount: any)
	local s = states[plr]
	if not s or typeof(statId) ~= "string" or s.stats[statId] == nil then
		return
	end
	local n = math.clamp(math.floor(tonumber(amount) or 1), 1, math.max(s.points, 1))
	if s.points < n then
		return
	end
	s.points -= n
	s.stats[statId] += n
	applyStats(plr, s)
end)

evSaveLayout.OnServerEvent:Connect(function(plr, json: any)
	local s = states[plr]
	if s and typeof(json) == "string" and #json < 3000 then
		s.layout = json
		plr:SetAttribute("MobileLayout", json)
	end
end)

------------------------------------------------------------------ entrar / sair
local function save(plr: Player, s: PState)
	if not store or not s.loaded then
		return
	end
	local data = {
		stand = s.stand,
		skin = s.skin,
		arrows = if plr.Parent then itemCount(plr, "Flecha") else s.arrowsSaved,
		fruits = if plr.Parent then itemCount(plr, "Rokakaca") else s.fruitsSaved,
		layout = s.layout,
		level = s.level,
		xp = s.xp,
		points = s.points,
		stats = s.stats,
	}
	for attempt = 1, 3 do
		local ok = pcall(function()
			(store :: DataStore):SetAsync("u" .. plr.UserId, data)
		end)
		if ok then
			return
		end
		task.wait(attempt)
	end
end

local function onCharacter(plr: Player, ch: Model)
	local s = states[plr]
	if not s then
		return
	end
	unsummon(plr, s)
	s.blocking = false
	s.stunUntil, s.frozenUntil = 0, 0
	plr:SetAttribute("Blocking", false)
	local hum = ch:WaitForChild("Humanoid", 10) :: Humanoid?
	if hum then
		applyStats(plr, s)
		hum.Health = hum.MaxHealth
		hum.Died:Connect(function()
			unsummon(plr, s)
			-- XP de abate para quem deu o último golpe
			local by = hum:GetAttribute("LastHitBy")
			local killer = if typeof(by) == "number" then Players:GetPlayerByUserId(by) else nil
			local ks = killer and states[killer]
			if killer and ks and killer ~= plr then
				addXp(killer, ks, P.XpPerKill)
				evFx:FireClient(killer, "notice", { text = "Você derrotou " .. plr.DisplayName .. "  +" .. P.XpPerKill .. " XP" })
			end
		end)
	end
end

Players.PlayerAdded:Connect(function(plr)
	local s: PState = {
		stand = nil, skin = nil, summoned = false, model = nil, targetAtt = nil, cds = {},
		energy = C.MaxEnergy, lastSpend = 0, blocking = false, stunUntil = 0, iframeUntil = 0,
		combatUntil = 0, frozenUntil = 0, dashAt = 0, summonAt = 0, attackUntil = 0,
		layout = "", loaded = false, arrowsSaved = 0, fruitsSaved = 0, rolling = false, dazedUntil = 0,
		level = 1, xp = 0, points = 0, stats = { forca = 0, estamina = 0, vida = 0, defesa = 0 },
		blockXpStart = 0, blockXpGot = 0,
	}
	states[plr] = s
	plr:SetAttribute("Energy", C.MaxEnergy)
	plr.CharacterAdded:Connect(function(ch)
		onCharacter(plr, ch)
	end)
	if plr.Character then
		task.spawn(onCharacter, plr, plr.Character)
	end
	local data: any = nil
	if store then
		local ok = pcall(function()
			data = (store :: DataStore):GetAsync("u" .. plr.UserId)
		end)
		s.loaded = ok
	end
	if type(data) == "table" then
		if type(data.stand) == "string" and StandData.ById[data.stand] then
			s.stand = data.stand
			s.skin = if type(data.skin) == "string" then data.skin else nil
		end
		if type(data.layout) == "string" then
			s.layout = data.layout
		end
		if type(data.level) == "number" then
			s.level = math.clamp(math.floor(data.level), 1, P.MaxLevel)
			s.xp = math.max(tonumber(data.xp) or 0, 0)
			s.points = math.max(math.floor(tonumber(data.points) or 0), 0)
			if type(data.stats) == "table" then
				for id in s.stats do
					s.stats[id] = math.max(math.floor(tonumber(data.stats[id]) or 0), 0)
				end
			end
		end
		plr:WaitForChild("Backpack", 10)
		local n = math.clamp(tonumber(data.arrows) or 0, 0, 99)
		if n > 0 then
			giveArrows(plr, n)
		end
		local nf = math.clamp(tonumber(data.fruits) or 0, 0, 99)
		if nf > 0 then
			giveFruits(plr, nf)
		end
	end
	applyStats(plr, s)
	plr:SetAttribute("Stand", s.stand or "")
	plr:SetAttribute("StandSkin", s.skin or "")
	plr:SetAttribute("MobileLayout", s.layout)
end)

Players.PlayerRemoving:Connect(function(plr)
	local s = states[plr]
	if not s then
		return
	end
	s.arrowsSaved = itemCount(plr, "Flecha")
	s.fruitsSaved = itemCount(plr, "Rokakaca")
	unsummon(plr, s)
	save(plr, s)
	states[plr] = nil
end)

game:BindToClose(function()
	if RunService:IsStudio() then
		return
	end
	for plr, s in states do
		task.spawn(save, plr, s)
	end
	task.wait(3)
end)

------------------------------------------------------------------ laço: energia, combate, zonas, stand
local acc = 0
RunService.Heartbeat:Connect(function(dt)
	acc += dt
	if acc < 0.1 then
		return
	end
	local step = acc
	acc = 0
	local t = now()
	for plr, s in states do
		-- energia
		if not s.blocking and t - s.lastSpend > 0.6 then
			local mx = maxEnergy(s)
			s.energy = math.min(s.energy + C.EnergyRegen * (1 + (s.stats.estamina or 0) * 0.01) * step, mx)
		end
		local e = math.floor(s.energy + 0.5)
		if plr:GetAttribute("Energy") ~= e then
			plr:SetAttribute("Energy", e)
		end
		local inCombat = t < s.combatUntil
		if plr:GetAttribute("InCombat") ~= inCombat then
			plr:SetAttribute("InCombat", inCombat)
		end
		plr:SetAttribute("CombatLeft", if inCombat then math.ceil(s.combatUntil - t) else 0)
		local root = rootOf(plr)
		local safe = root ~= nil and inSafe(root.Position)
		if plr:GetAttribute("SafeZone") ~= safe then
			plr:SetAttribute("SafeZone", safe)
		end
		local dazed = t < s.dazedUntil
		if plr:GetAttribute("Dazed") ~= dazed then
			plr:SetAttribute("Dazed", dazed)
		end
		local stunned = t < s.stunUntil
		if plr:GetAttribute("Stunned") ~= stunned then
			plr:SetAttribute("Stunned", stunned)
		end
		local frozen = t < s.frozenUntil
		if plr:GetAttribute("TimeStopped") ~= frozen then
			plr:SetAttribute("TimeStopped", frozen)
			if root then
				root.Anchored = frozen
			end
		end
		-- stand volta para trás depois de atacar
		if s.targetAtt and s.attackUntil > 0 and t > s.attackUntil then
			s.attackUntil = 0
			s.targetAtt.CFrame = CFrame.new(1.8, 1.2, 2.6)
			if s.model then
				s.model:SetAttribute("Attacking", false)
			end
		end
	end
end)

------------------------------------------------------------------ testes / admin
local standEvents = Instance.new("Folder")
standEvents.Name = "StandEvents"
local bfGive = Instance.new("BindableFunction")
bfGive.Name = "GiveArrows"
bfGive.OnInvoke = function(plr: any, n: any)
	if typeof(plr) == "Instance" and plr:IsA("Player") then
		giveArrows(plr, math.clamp(tonumber(n) or 1, 1, 50))
		return true
	end
	return false
end
bfGive.Parent = standEvents
local bfFruit = Instance.new("BindableFunction")
bfFruit.Name = "GiveFruits"
bfFruit.OnInvoke = function(plr: any, n: any)
	if typeof(plr) == "Instance" and plr:IsA("Player") then
		giveFruits(plr, math.clamp(tonumber(n) or 1, 1, 50))
		return true
	end
	return false
end
bfFruit.Parent = standEvents
local bfXp = Instance.new("BindableFunction")
bfXp.Name = "GiveXp"
bfXp.OnInvoke = function(plr: any, n: any)
	local s = typeof(plr) == "Instance" and states[plr :: Player]
	if s then
		addXp(plr, s, tonumber(n) or 100)
		return s.level
	end
	return 0
end
bfXp.Parent = standEvents
local bfSet = Instance.new("BindableFunction")
bfSet.Name = "SetStand"
bfSet.OnInvoke = function(plr: any, id: any, skin: any)
	local s = typeof(plr) == "Instance" and states[plr :: Player]
	if s and typeof(id) == "string" and StandData.ById[id] then
		unsummon(plr, s)
		s.stand = id
		s.skin = if typeof(skin) == "string" then skin else nil
		;(plr :: Player):SetAttribute("Stand", id)
		;(plr :: Player):SetAttribute("StandSkin", s.skin or "")
		return true
	end
	return false
end
bfSet.Parent = standEvents
local bfSafe = Instance.new("BindableFunction")
bfSafe.Name = "SafeBoxes"
bfSafe.OnInvoke = function()
	return #safeBoxes
end
bfSafe.Parent = standEvents
standEvents.Parent = ServerStorage
