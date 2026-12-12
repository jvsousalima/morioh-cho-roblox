--!strict
-- Lado do cliente da destruição de casas:
-- • destroços com física só neste cliente (blocos + lascas + poeira), somem sozinhos;
-- • tremida/lascas quando um bloco leva dano;
-- • reconstrução estilo "rebobinar": cada pedaço volta voando para o lugar;
-- • ferramenta de teste "Soco do Stand": clicar/segurar = rajada ORA, F = golpe forte, G = golpe de área.
-- Modo Leve (celular): menos lascas, destroços somem mais rápido, sem partículas extras.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")
local Debris = game:GetService("Debris")

local player = Players.LocalPlayer
local remotes = ReplicatedStorage:WaitForChild("DestructionRemotes")
local evCollapse = remotes:WaitForChild("Collapse") :: RemoteEvent
local evHitFx = remotes:WaitForChild("HitFx") :: RemoteEvent
local evRestore = remotes:WaitForChild("Restore") :: RemoteEvent
local evPunch = remotes:WaitForChild("Punch") :: RemoteEvent

local function pal(...: string): { Color3 }
	local t = {}
	for _, h in { ... } do
		table.insert(t, Color3.fromHex(h))
	end
	return t
end
-- cores de reserva por variante (quando o bloco não tem o atributo Colors)
local PALETTES: { [string]: { Color3 } } = {
	V1 = pal("f2c9b8", "f6ddd0", "3e7f86", "a8a39a", "6b4a3a", "f7f5ef"),
	V2 = pal("cfe6d4", "b5553c", "f7f5ef", "a8a39a", "4e8f7a"),
	V3 = pal("f4ebd8", "b26e52", "8f563f", "ede7da", "a8a39a"),
	V4 = pal("5e4433", "3f2d22", "56627a", "e8e0cf", "a8a39a"),
	V5 = pal("c9b8dd", "2f3b5c", "f7f5ef", "d65a7a", "a8a39a"),
}
local DUST = Color3.fromHex("d9cbb4")

-- As texturas de cor (SurfaceAppearance) dos blocos NÃO são baixadas sozinhas quando o bloco
-- aparece: sem isso a casa quebrada fica branca. Script não consegue ler SurfaceAppearance.ColorMap,
-- então os ids ficam aqui (mesmos do DestructionPrep / BACKLOG).
local TEXTURES: { [string]: string } = {
	V1 = "rbxassetid://128438413616042",
	V2 = "rbxassetid://127475579206912",
	V3 = "rbxassetid://107863293680712",
	V4 = "rbxassetid://105537470850464",
	V5 = "rbxassetid://139894297947350",
	Luna = "rbxassetid://87276920986878",
	Cafe = "rbxassetid://105784469077071",
}
local ROUGHNESS = "rbxassetid://132643056397088"
local function textureIds(variant: string?): { string }
	local ids = { ROUGHNESS }
	if variant and TEXTURES[variant] then
		table.insert(ids, TEXTURES[variant])
	else
		for _, id in TEXTURES do
			table.insert(ids, id)
		end
	end
	return ids
end

-- pré-carrega texturas (já) e malhas dos blocos médios (em segundo plano)
task.spawn(function()
	local pre = ReplicatedStorage:WaitForChild("DestructPreload", 30)
	if pre then
		local all = pre:GetDescendants()
		pcall(function()
			game:GetService("ContentProvider"):PreloadAsync(textureIds(nil))
		end)
		task.wait(3)
		pcall(function()
			game:GetService("ContentProvider"):PreloadAsync(all)
		end)
	end
end)

local folder = Instance.new("Folder")
folder.Name = "LocalDebris"
folder.Parent = workspace

local function isLight(): boolean
	local a = player:GetAttribute("GfxLight")
	if a ~= nil then
		return a == true
	end
	return UserInputService.TouchEnabled and not UserInputService.KeyboardEnabled
end

------------------------------------------------------------------ controle de quantidade
local MAX_PARTS_PC, MAX_PARTS_LIGHT = 900, 220
local live: { BasePart } = {}
local rest: (BasePart) -> ()
local debrisOf: { [BasePart]: BasePart } = {} -- bloco do servidor -> destroço local
local houseOf: { [BasePart]: Instance } = {} -- destroço/lasca -> casa

local function track(p: BasePart, house: Instance?)
	table.insert(live, p)
	if house then
		houseOf[p] = house
	end
	local max = if isLight() then MAX_PARTS_LIGHT else MAX_PARTS_PC
	while #live > max do
		local old = table.remove(live, 1)
		if old then
			houseOf[old] = nil
			if old.Parent then
				-- o mais antigo afunda no chão em vez de sumir de repente
				old.Anchored = true
				old.CanCollide = false
				TweenService:Create(old, TweenInfo.new(0.8), { Transparency = 1, CFrame = old.CFrame - Vector3.new(0, 1, 0) }):Play()
				Debris:AddItem(old, 0.9)
			end
		end
	end
end

local function untrack(p: BasePart)
	local i = table.find(live, p)
	if i then
		table.remove(live, i)
	end
	houseOf[p] = nil
end

local function sinkAndRemove(p: BasePart, after: number)
	task.delay(after, function()
		if not p.Parent then
			return
		end
		p.Anchored = true
		p.CanCollide = false
		local t = TweenService:Create(p, TweenInfo.new(1.2, Enum.EasingStyle.Quad, Enum.EasingDirection.In), {
			CFrame = p.CFrame - Vector3.new(0, math.max(p.Size.Y, 1.5), 0),
			Transparency = 1,
		})
		t:Play()
		t.Completed:Wait()
		untrack(p)
		for k, v in debrisOf do
			if v == p then
				debrisOf[k] = nil
			end
		end
		p:Destroy()
	end)
end

------------------------------------------------------------------ entulho: dorme, acorda, chuta
-- Entulho fica no chão até a casa se reconstruir. Para não pesar, quando para de se mexer ele
-- "dorme" (Anchored, sem custo de física) e vira grupo Rubble (colide com o jogador: dá para pisar).
-- Quando o jogador passa correndo por ele, acorda e leva um chute.
local awake: { [BasePart]: number } = {} -- peça -> checagens seguidas parada
local awakeSince: { [BasePart]: number } = {}
local asleep: { BasePart } = {}

rest = function(p: BasePart)
	awake[p] = 0
	awakeSince[p] = os.clock()
end

local function wake(p: BasePart, impulse: Vector3?)
	p.Anchored = false
	if impulse then
		p:ApplyImpulse(impulse * p.AssemblyMass)
		p:ApplyAngularImpulse(Vector3.new(math.random() - 0.5, math.random() - 0.5, math.random() - 0.5) * p.AssemblyMass * 4)
	end
	awake[p] = 0
	awakeSince[p] = os.clock()
end

local function wakeNear(pos: Vector3, r: number)
	for i = #asleep, 1, -1 do
		local p = asleep[i]
		if not p.Parent then
			asleep[i] = asleep[#asleep]
			asleep[#asleep] = nil
		elseif (p.Position - pos).Magnitude < r then
			asleep[i] = asleep[#asleep]
			asleep[#asleep] = nil
			wake(p, Vector3.new(0, 4, 0))
		end
	end
end

local sleepAcc, kickAcc = 0, 0
RunService.Heartbeat:Connect(function(dt)
	sleepAcc += dt
	kickAcc += dt
	if sleepAcc >= 0.2 then
		sleepAcc = 0
		local now = os.clock()
		for p, n in awake do
			local age = now - (awakeSince[p] or now)
			if not p.Parent then
				awake[p] = nil
				awakeSince[p] = nil
			elseif (p.AssemblyLinearVelocity.Magnitude < 0.6 and p.AssemblyAngularVelocity.Magnitude < 0.8) or age > 15 then
				if n >= 2 or age > 15 then
					p.Anchored = true
					p.CollisionGroup = "Rubble"
					awake[p] = nil
					awakeSince[p] = nil
					table.insert(asleep, p)
				else
					awake[p] = n + 1
				end
			else
				awake[p] = 0
			end
		end
	end
	if kickAcc >= 0.08 then
		kickAcc = 0
		local ch = player.Character
		local root = ch and ch:FindFirstChild("HumanoidRootPart") :: BasePart?
		if not root then
			return
		end
		local v = root.AssemblyLinearVelocity
		local flat = Vector3.new(v.X, 0, v.Z)
		local speed = flat.Magnitude
		if speed < 4 then
			return
		end
		local rp = root.Position
		for i = #asleep, 1, -1 do
			local p = asleep[i]
			if not p.Parent then
				asleep[i] = asleep[#asleep]
				asleep[#asleep] = nil
				continue
			end
			local off = p.Position - rp
			local reach = math.max(p.Size.X, p.Size.Z) * 0.5 + 2.2
			if math.abs(off.Y) < 3.5 and Vector3.new(off.X, 0, off.Z).Magnitude < reach then
				asleep[i] = asleep[#asleep]
				asleep[#asleep] = nil
				-- peça leve voa mais que peça grande
				local k = math.clamp(6 / math.max(p.Size.Magnitude, 1), 0.3, 1.4)
				wake(p, flat.Unit * speed * 1.1 * k + Vector3.new(0, 7 * k, 0))
			end
		end
	end
end)

------------------------------------------------------------------ efeitos
local function dustPuff(pos: Vector3, size: number)
	if isLight() then
		return
	end
	local a = Instance.new("Part")
	a.Anchored = true
	a.CanCollide = false
	a.CanQuery = false
	a.CanTouch = false
	a.Transparency = 1
	a.Size = Vector3.one
	a.CFrame = CFrame.new(pos)
	local e = Instance.new("ParticleEmitter")
	e.Color = ColorSequence.new(DUST)
	e.LightEmission = 0
	e.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, size * 0.5), NumberSequenceKeypoint.new(1, size * 1.6) })
	e.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.25), NumberSequenceKeypoint.new(1, 1) })
	e.Lifetime = NumberRange.new(1.2, 2.2)
	e.Speed = NumberRange.new(4, 10)
	e.SpreadAngle = Vector2.new(180, 180)
	e.Drag = 3
	e.Acceleration = Vector3.new(0, 2, 0)
	e.Rate = 0
	e.Texture = "rbxasset://textures/particles/smoke_main.dds"
	e.Parent = a
	a.Parent = folder
	e:Emit(math.floor(6 + size * 2))
	Debris:AddItem(a, 3)
end

local function chips(pos: Vector3, colors: { Color3 }, n: number, speed: number, house: Instance?)
	if isLight() then
		n = math.max(1, math.floor(n / 3))
	end
	for _ = 1, n do
		local p = Instance.new("Part")
		local s = 0.35 + math.random() * 0.9
		p.Size = Vector3.new(s, s * (0.4 + math.random() * 0.6), s * (0.5 + math.random() * 0.8))
		p.Color = colors[math.random(1, #colors)]
		p.Material = Enum.Material.SmoothPlastic
		p.TopSurface = Enum.SurfaceType.Smooth
		p.BottomSurface = Enum.SurfaceType.Smooth
		p.CanQuery = false
		p.CanTouch = false
		p.CollisionGroup = "Debris"
		p.CFrame = CFrame.new(pos + Vector3.new(math.random() - 0.5, math.random() - 0.5, math.random() - 0.5) * 1.5)
			* CFrame.Angles(math.random() * 6, math.random() * 6, math.random() * 6)
		p.Parent = folder
		local dir = Vector3.new(math.random() - 0.5, math.random() * 0.8 + 0.2, math.random() - 0.5).Unit
		p.AssemblyLinearVelocity = dir * speed * (0.6 + math.random() * 0.6)
		p.AssemblyAngularVelocity = Vector3.new(math.random() - 0.5, math.random() - 0.5, math.random() - 0.5) * 20
		track(p, house)
		sinkAndRemove(p, if isLight() then 2.5 else 5 + math.random() * 2)
	end
end

local function colorsFor(house: Instance?): { Color3 }
	local cm = house and house:FindFirstChild("Chunks")
	local v = cm and cm:GetAttribute("Variant")
	return (v and PALETTES[v :: string]) or PALETTES.V1
end

local function shake(intensity: number)
	local cam = workspace.CurrentCamera
	if not cam then
		return
	end
	local t0 = os.clock()
	local conn
	conn = RunService.RenderStepped:Connect(function()
		local t = os.clock() - t0
		if t > 0.35 then
			conn:Disconnect()
			return
		end
		local k = intensity * (1 - t / 0.35)
		cam.CFrame = cam.CFrame * CFrame.Angles((math.random() - 0.5) * k, (math.random() - 0.5) * k, 0)
	end)
end

local function nearCamera(pos: Vector3, dist: number): boolean
	local cam = workspace.CurrentCamera
	return cam ~= nil and (cam.CFrame.Position - pos).Magnitude < dist
end

------------------------------------------------------------------ destroços
local hexCache: { [string]: { Color3 } } = {}
local function chunkColors(src: BasePart, house: Instance?): { Color3 }
	local a = src:GetAttribute("Colors")
	if type(a) == "string" and a ~= "" then
		local c = hexCache[a]
		if not c then
			c = {}
			for h in string.gmatch(a, "%x%x%x%x%x%x") do
				table.insert(c, Color3.fromHex(h))
			end
			hexCache[a] = c
		end
		if #c > 0 then
			return c
		end
	end
	return colorsFor(house)
end

-- desfaz um bloco em vários pedacinhos de entulho (Parts simples, baratas)
local function fragments(src: BasePart, cf: CFrame, size: Vector3, house: Instance?, vel: Vector3, spread: number): BasePart?
	local colors = chunkColors(src, house)
	local vol = size.X * size.Y * size.Z
	local n = math.clamp(math.floor(vol ^ (1 / 3) * 2.4), 4, 12)
	if isLight() then
		n = math.max(3, math.floor(n / 3))
	end
	local unit = math.clamp(vol ^ (1 / 3) * 0.26, 0.5, 1.5)
	local biggest: BasePart? = nil
	for i = 1, n do
		local p = Instance.new("Part")
		local s = unit * (0.55 + math.random() * 0.6)
		p.Size = Vector3.new(s * (0.8 + math.random() * 0.5), s * (0.5 + math.random() * 0.6), s * (0.7 + math.random() * 0.6))
		-- 1ª cor (a dominante) aparece mais
		p.Color = if math.random() < 0.55 then colors[1] else colors[math.random(1, #colors)]
		p.Material = Enum.Material.SmoothPlastic
		p.TopSurface = Enum.SurfaceType.Smooth
		p.BottomSurface = Enum.SurfaceType.Smooth
		p.CastShadow = not isLight() and i <= 3
		p.CanQuery = false
		p.CanTouch = false
		p.CollisionGroup = "Debris"
		local off = Vector3.new((math.random() - 0.5) * size.X, (math.random() - 0.5) * size.Y, (math.random() - 0.5) * size.Z) * 0.7
		p.CFrame = cf * CFrame.new(off) * CFrame.Angles(math.random() * 6, math.random() * 6, math.random() * 6)
		p.Parent = folder
		local jitter = Vector3.new(math.random() - 0.5, math.random() * 0.6, math.random() - 0.5) * spread
		p.AssemblyLinearVelocity = vel + jitter + off.Unit * spread * 0.3
		p.AssemblyAngularVelocity = Vector3.new(math.random() - 0.5, math.random() - 0.5, math.random() - 0.5) * 14
		track(p, house)
		rest(p)
		if not biggest or s > biggest.Size.X then
			biggest = p
		end
	end
	return biggest
end

-- bloco que caiu inteiro: ao bater no chão esfarela em entulho
local function watchLanding(d: BasePart, src: BasePart, house: Instance?)
	local wasFalling = false
	local t0 = os.clock()
	local conn
	conn = RunService.Heartbeat:Connect(function()
		if not d.Parent then
			conn:Disconnect()
			return
		end
		local vy = d.AssemblyLinearVelocity.Y
		local timeout = os.clock() - t0 > 4
		if vy < -14 then
			wasFalling = true
		end
		if (wasFalling and vy > -4) or timeout then
			conn:Disconnect()
			local pos = d.Position
			local v = d.AssemblyLinearVelocity
			local f = fragments(src, d.CFrame, d.Size, house, Vector3.new(v.X, 6, v.Z) * 0.6, 12)
			if debrisOf[src] == d then
				debrisOf[src] = f
			end
			untrack(d)
			d:Destroy()
			dustPuff(pos - Vector3.new(0, 1, 0), 3)
			if nearCamera(pos, 60) then
				shake(0.012)
			end
		end
	end)
end

local function spawnDebris(src: BasePart, house: Instance, mode: string, origin: Vector3, power: number)
	if not src.Parent then
		return
	end
	local small = math.max(src.Size.X, src.Size.Y, src.Size.Z) < 3.2
	local vel = Vector3.zero
	if mode == "blast" then
		-- atingido em cheio: voa para longe do golpe
		local away = (src.Position - origin)
		away = Vector3.new(away.X, math.max(away.Y, 0) + 2, away.Z)
		if away.Magnitude < 0.1 then
			away = Vector3.new(0, 1, 0)
		end
		vel = away.Unit * (16 + power * 6) * (0.7 + math.random() * 0.6) + Vector3.new(0, 6, 0)
		if not small then
			-- bloco grande vira entulho na hora
			debrisOf[src] = fragments(src, src.CFrame, src.Size, house, vel, 10 + power * 3)
			return
		end
	end
	local d = src:Clone() :: BasePart
	for _, ch in d:GetChildren() do
		if not ch:IsA("SurfaceAppearance") then
			ch:Destroy()
		end
	end
	d.Transparency = 0
	d.CastShadow = not isLight()
	d.Anchored = false
	d.CanCollide = true
	d.CanQuery = false
	d.CanTouch = false
	d.CollisionGroup = "Debris"
	d.Parent = folder
	if mode == "blast" then
		d.AssemblyLinearVelocity = vel
		d.AssemblyAngularVelocity = Vector3.new(math.random() - 0.5, math.random() - 0.5, math.random() - 0.5) * 12
	else
		d.AssemblyLinearVelocity = Vector3.new((math.random() - 0.5) * 4, -2, (math.random() - 0.5) * 4)
		d.AssemblyAngularVelocity = Vector3.new(math.random() - 0.5, math.random() - 0.5, math.random() - 0.5) * 1.5
	end
	debrisOf[src] = d
	track(d, house)
	if not small then
		watchLanding(d, src, house) -- bloco grande esfarela ao bater no chão
	else
		rest(d)
	end
end

evCollapse.OnClientEvent:Connect(function(house: Instance, blasted: { BasePart }, fallen: { BasePart }, origin: Vector3, power: number)
	if not house or not house.Parent then
		return
	end
	wakeNear(origin, 10 + power * 2)
	for _, p in pairs(blasted) do
		spawnDebris(p, house, "blast", origin, power)
	end
	-- os de cima caem em cascata (de baixo para cima, como no anime)
	local list = {}
	for _, p in pairs(fallen) do
		table.insert(list, p)
	end
	table.sort(list, function(a, b)
		return a.Position.Y < b.Position.Y
	end)
	for i, p in list do
		task.delay(0.05 * i + math.random() * 0.08, spawnDebris, p, house, "fall", origin, power)
	end
	if nearCamera(origin, 80) then
		shake(if #list > 3 then 0.03 else 0.015)
	end
	dustPuff(origin, 4)
end)

evHitFx.OnClientEvent:Connect(function(parts: { BasePart }, pos: Vector3)
	for _, p in pairs(parts) do
		if p and p.Parent then
			local base = p.CFrame
			task.spawn(function()
				for _ = 1, 4 do
					p.CFrame = base * CFrame.new((math.random() - 0.5) * 0.25, 0, (math.random() - 0.5) * 0.25)
					task.wait(0.03)
				end
				p.CFrame = base
			end)
		end
	end
	chips(pos, if parts[1] then chunkColors(parts[1], parts[1].Parent and parts[1].Parent.Parent) else colorsFor(nil), 3, 20, nil)
end)

------------------------------------------------------------------ bloco médio -> mini blocos
-- O servidor marca o médio com Split quando cria os mini blocos dele. Aqui o médio só some
-- depois que as malhas dos mini blocos carregaram (senão pisca um buraco maior por um instante).
local CollectionService = game:GetService("CollectionService")
local ContentProvider = game:GetService("ContentProvider")

local function onSplit(med: BasePart)
	local cm = med.Parent
	if not cm then
		return
	end
	local kids = {}
	for _, c in cm:GetChildren() do
		if c:GetAttribute("Medium") == med.Name then
			table.insert(kids, c)
		end
	end
	task.spawn(function()
		local done = false
		task.delay(1.5, function()
			done = true
		end)
		task.spawn(function()
			pcall(function()
				ContentProvider:PreloadAsync(kids)
			end)
			done = true
		end)
		while not done do
			task.wait()
		end
		if med.Parent then
			med.LocalTransparencyModifier = 1
		end
	end)
end

-- A casa original continua visível até as malhas dos blocos médios carregarem (no máx. 2,5 s).
-- Só então ela some neste cliente; quando os blocos vão embora (reconstrução), ela volta.
local function swapOriginal(cm: Instance)
	local house = cm.Parent
	if not house then
		return
	end
	local meds = cm:GetChildren()
	for _, id in textureIds(cm:GetAttribute("Variant")) do
		table.insert(meds, id :: any)
	end
	local done = false
	task.delay(2.5, function()
		done = true
	end)
	task.spawn(function()
		pcall(function()
			ContentProvider:PreloadAsync(meds)
		end)
		done = true
	end)
	while not done do
		task.wait()
	end
	if cm.Parent ~= house then
		return
	end
	local parts = {}
	for _, d in house:GetDescendants() do
		if d:IsA("MeshPart") and not d:IsDescendantOf(cm) and not d:FindFirstAncestor("Interior") then
			d.LocalTransparencyModifier = 1
			table.insert(parts, d)
		end
	end
	cm.AncestryChanged:Connect(function()
		if cm.Parent ~= house then
			for _, p in parts do
				p.LocalTransparencyModifier = 0
			end
		end
	end)
end

local function watchChunks(cm: Instance)
	task.spawn(swapOriginal, cm)
	for _, c in cm:GetChildren() do
		if c:IsA("BasePart") and c:GetAttribute("IsMedium") then
			if c:GetAttribute("Split") then
				onSplit(c)
			end
			c:GetAttributeChangedSignal("Split"):Connect(function()
				onSplit(c)
			end)
		end
	end
	cm.ChildAdded:Connect(function(c)
		if c:IsA("BasePart") and c:GetAttribute("IsMedium") then
			if c:GetAttribute("Split") then
				task.defer(onSplit, c)
			end
			c:GetAttributeChangedSignal("Split"):Connect(function()
				onSplit(c)
			end)
		end
	end)
end
CollectionService:GetInstanceAddedSignal("DestructChunks"):Connect(watchChunks)
for _, cm in CollectionService:GetTagged("DestructChunks") do
	watchChunks(cm)
end

------------------------------------------------------------------ reconstrução (rebobinar)
local function sparkle(p: BasePart)
	if isLight() then
		return
	end
	local e = Instance.new("ParticleEmitter")
	e.Color = ColorSequence.new(Color3.fromHex("ff9ad5"), Color3.fromHex("fff4b0"))
	e.LightEmission = 1
	e.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.5), NumberSequenceKeypoint.new(1, 0) })
	e.Transparency = NumberSequence.new(0.1)
	e.Lifetime = NumberRange.new(0.3, 0.6)
	e.Speed = NumberRange.new(0.5, 2)
	e.Rate = 25
	e.Texture = "rbxasset://textures/particles/sparkles_main.dds"
	e.Parent = p
end

evRestore.OnClientEvent:Connect(function(house: Instance, dead: { BasePart })
	if not house then
		return
	end
	-- de onde cada pedaço volta (pega antes de limpar o entulho)
	local starts: { [BasePart]: CFrame } = {}
	for _, src in pairs(dead) do
		local d = src and debrisOf[src]
		if d and d.Parent then
			starts[src] = d.CFrame
		end
	end
	-- entulho e lascas da casa somem
	for _, p in table.clone(live) do
		if houseOf[p] == house then
			untrack(p)
			p:Destroy()
		end
	end
	local center = (house :: Model):GetPivot().Position
	-- muitos mini blocos: só uma parte volta voando (o resto aparece junto com a casa)
	local list = {}
	for _, src in pairs(dead) do
		table.insert(list, src)
	end
	local cap = if isLight() then 50 else 220
	if #list > cap then
		table.sort(list, function(a, b)
			return (starts[a] ~= nil and 1 or 0) > (starts[b] ~= nil and 1 or 0)
		end)
		list = table.move(list, 1, cap, 1, {})
	end
	for gi, src in list do
		if not src or not src.Parent then
			continue
		end
		local startCF: CFrame
		if starts[src] then
			startCF = starts[src]
		else
			local ang = math.random() * math.pi * 2
			local r = 8 + math.random() * 10
			startCF = CFrame.new(center + Vector3.new(math.cos(ang) * r, -src.Size.Y * 0.3, math.sin(ang) * r))
				* CFrame.Angles(math.random() * 3, math.random() * 3, math.random() * 3)
		end
		debrisOf[src] = nil
		local g = src:Clone() :: BasePart
		for _, ch in g:GetChildren() do
			if not ch:IsA("SurfaceAppearance") then
				ch:Destroy()
			end
		end
		g.Anchored = true
		g.CanCollide = false
		g.CanQuery = false
		g.Transparency = 0
		g.CFrame = startCF
		g.Parent = folder
		if gi % 3 == 1 then
			sparkle(g)
		end
		local delayT = math.random() * 0.5
		local dur = 1.3 + math.random() * 0.5
		task.delay(delayT, function()
			-- sobe um pouco girando ao contrário e encaixa (rebobinar)
			local mid = startCF.Position:Lerp(src.Position, 0.5) + Vector3.new(0, 4 + math.random() * 4, 0)
			local t1 = TweenService:Create(g, TweenInfo.new(dur * 0.45, Enum.EasingStyle.Sine, Enum.EasingDirection.Out), {
				CFrame = CFrame.new(mid) * startCF.Rotation:Lerp(src.CFrame.Rotation, 0.5),
			})
			t1:Play()
			t1.Completed:Wait()
			local t2 = TweenService:Create(g, TweenInfo.new(dur * 0.55, Enum.EasingStyle.Back, Enum.EasingDirection.Out), {
				CFrame = src.CFrame,
			})
			t2:Play()
		end)
		Debris:AddItem(g, 2.9)
	end
end)

------------------------------------------------------------------ ferramenta de teste: Soco do Stand
local function oraPop(pos: Vector3, text: string, big: boolean)
	local a = Instance.new("Part")
	a.Anchored = true
	a.CanCollide = false
	a.CanQuery = false
	a.CanTouch = false
	a.Transparency = 1
	a.Size = Vector3.one
	a.CFrame = CFrame.new(pos + Vector3.new((math.random() - 0.5) * 3, math.random() * 2, (math.random() - 0.5) * 3))
	local bb = Instance.new("BillboardGui")
	bb.Size = UDim2.fromOffset(if big then 220 else 120, if big then 90 else 50)
	bb.AlwaysOnTop = true
	bb.LightInfluence = 0
	local t = Instance.new("TextLabel")
	t.BackgroundTransparency = 1
	t.Size = UDim2.fromScale(1, 1)
	t.Font = Enum.Font.LuckiestGuy
	t.TextScaled = true
	t.Text = text
	t.TextColor3 = Color3.fromHex("ff7ac8")
	t.TextStrokeColor3 = Color3.fromHex("2a1030")
	t.TextStrokeTransparency = 0
	t.Rotation = (math.random() - 0.5) * 30
	t.Parent = bb
	bb.Parent = a
	a.Parent = folder
	TweenService:Create(t, TweenInfo.new(0.5), { TextTransparency = 1, TextStrokeTransparency = 1 }):Play()
	Debris:AddItem(a, 0.6)
end

local function aimPoint(screen: Vector2?, maxDist: number): Vector3?
	local cam = workspace.CurrentCamera
	local ch = player.Character
	local root = ch and ch:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not cam or not ch or not root then
		return nil
	end
	local sp = screen or UserInputService:GetMouseLocation()
	local ray = cam:ViewportPointToRay(sp.X, sp.Y)
	local params = RaycastParams.new()
	params.FilterDescendantsInstances = { ch, folder }
	params.FilterType = Enum.RaycastFilterType.Exclude
	local res = workspace:Raycast(ray.Origin, ray.Direction * 400, params)
	local pos = if res then res.Position else ray.Origin + ray.Direction * 400
	local off = pos - root.Position
	if off.Magnitude > maxDist then
		pos = root.Position + off.Unit * maxDist
	end
	return pos
end

local holding = false
local function equippedTool(): Tool?
	local ch = player.Character
	local t = ch and ch:FindFirstChild("StandPunchTest")
	return if t and t:IsA("Tool") then t else nil
end

local RANGE = { ora = 20, heavy = 22, area = 32 }
local function punch(kind: string)
	local pos = aimPoint(nil, RANGE[kind] or 20)
	if not pos then
		return
	end
	evPunch:FireServer(pos, kind)
	oraPop(pos, if kind == "area" then "ゴゴゴ… ドォン!!" elseif kind == "heavy" then "ドラァ!!" else "ORA", kind ~= "ora")
	if kind == "area" then
		shake(0.05)
	end
end

local function hookTool(tool: Tool)
	tool.Activated:Connect(function()
		if holding then
			return
		end
		holding = true
		task.spawn(function()
			while holding and equippedTool() == tool do
				punch("ora")
				task.wait(0.12)
			end
		end)
	end)
	tool.Deactivated:Connect(function()
		holding = false
	end)
	tool.Unequipped:Connect(function()
		holding = false
	end)
end

local function watchBackpack()
	local bp = player:WaitForChild("Backpack")
	for _, t in bp:GetChildren() do
		if t:IsA("Tool") and t.Name == "StandPunchTest" and not t:GetAttribute("Hooked") then
			t:SetAttribute("Hooked", true)
			hookTool(t)
		end
	end
	bp.ChildAdded:Connect(function(t)
		if t:IsA("Tool") and t.Name == "StandPunchTest" and not t:GetAttribute("Hooked") then
			t:SetAttribute("Hooked", true)
			hookTool(t)
		end
	end)
end
player.CharacterAdded:Connect(function()
	holding = false
	task.defer(watchBackpack)
end)
if player.Character then
	task.defer(watchBackpack)
end

UserInputService.InputBegan:Connect(function(input, gp)
	if gp then
		return
	end
	if not equippedTool() then
		return
	end
	if input.KeyCode == Enum.KeyCode.F then
		punch("heavy")
	elseif input.KeyCode == Enum.KeyCode.G then
		punch("area") -- simula um stand de área grande
	end
end)
