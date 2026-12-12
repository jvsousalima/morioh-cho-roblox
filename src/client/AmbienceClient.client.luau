--!strict
-- Ambiente (cliente): luzes da noite, janelas acesas, céu, pétalas/folhas, pássaros, gaivotas,
-- vapor dos bueiros, fumaça da usina, sons ambientes e o "ゴゴゴ" perto de lugares misteriosos.
-- Tudo é local e leve: efeitos seguem a câmera e somem no modo Leve (celular).
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local Lighting = game:GetService("Lighting")
local UserInputService = game:GetService("UserInputService")
local TweenService = game:GetService("TweenService")
local CollectionService = game:GetService("CollectionService")

local player = Players.LocalPlayer
local isMobile = UserInputService.TouchEnabled and not UserInputService.KeyboardEnabled

local PETAL = "rbxassetid://70816500692598"
local LEAF = "rbxassetid://92244614823187"
local SMOKE = "rbxasset://textures/particles/smoke_main.dds"

------------------------------------------------------------------ noite: luzes e janelas
local function nightFactor(h: number): number
	-- 0 = dia, 1 = noite; transições 17.5–19 e 5–6.5
	if h >= 19 or h < 5 then
		return 1
	elseif h >= 17.5 then
		return (h - 17.5) / 1.5
	elseif h < 6.5 then
		return 1 - (h - 5) / 1.5
	end
	return 0
end

type Glow = { part: BasePart, color: Color3, mat: Enum.Material, lit: boolean }
local glows: { [BasePart]: Glow } = {}
local lamps: { [Light]: boolean } = {}
local WARM = Color3.fromRGB(255, 205, 130)

local function hash(p: BasePart): number
	local v = p.Position
	return (math.floor(v.X * 7 + v.Z * 13 + v.Y * 3) % 100) / 100
end

local function considerPart(p: BasePart)
	local n = p.Name
	local glass = string.find(n, "_Glass") ~= nil
	local lamp = string.find(n, "_Lamp") ~= nil or n == "Bulb" or n == "LampHead"
	local signp = string.find(n, "_Sign") ~= nil
	if not (glass or lamp or signp) then
		return
	end
	if glass and hash(p) > 0.55 then
		return -- só parte das janelas acende
	end
	glows[p] = { part = p, color = p.Color, mat = p.Material, lit = false }
end

local function considerLight(l: Light)
	-- luzes de rua/cidade (fora dos interiores, que ficam sempre acesas)
	if l:FindFirstAncestor("Interiors") or l:FindFirstAncestor("LocalTrain") then
		return
	end
	if l.Parent and l.Parent:IsA("BasePart") and ((l.Parent :: BasePart).Name == "Part" or (l.Parent :: BasePart).Name == "Bulb") then
		lamps[l] = true
	end
end

local mc = workspace:WaitForChild("MoriohCho", 30)
if mc then
	for _, d in mc:GetDescendants() do
		if d:IsA("BasePart") then
			considerPart(d)
		elseif d:IsA("Light") then
			considerLight(d)
		end
	end
	mc.DescendantAdded:Connect(function(d)
		if d:IsA("BasePart") then
			considerPart(d)
		elseif d:IsA("Light") then
			considerLight(d)
		end
	end)
	mc.DescendantRemoving:Connect(function(d)
		if d:IsA("BasePart") then
			glows[d] = nil
		elseif d:IsA("Light") then
			lamps[d] = nil
		end
	end)
end

local cc = Lighting:FindFirstChildOfClass("ColorCorrectionEffect")
local ccDay = if cc then { cc.TintColor, cc.Brightness, cc.Saturation } else nil
local lastNight = -1
task.spawn(function()
	while true do
		local f = nightFactor(Lighting.ClockTime)
		local on = f > 0.5
		if math.abs(f - lastNight) > 0.02 then
			lastNight = f
			if cc and ccDay then
				cc.TintColor = (ccDay[1] :: Color3):Lerp(Color3.fromRGB(190, 200, 255), f)
				cc.Brightness = (ccDay[2] :: number) + 0.04 * f
				cc.Saturation = (ccDay[3] :: number) - 0.1 * f
			end
		end
		-- aplica aos poucos para não travar
		local n = 0
		for p, g in glows do
			if g.lit ~= on then
				g.lit = on
				if on then
					p.Color = if string.find(p.Name, "_Sign") then g.color else WARM
					p.Material = Enum.Material.Neon
				else
					p.Color = g.color
					p.Material = g.mat
				end
				n += 1
				if n % 300 == 0 then
					task.wait()
				end
			end
		end
		for l in lamps do
			l.Enabled = on
		end
		task.wait(2)
	end
end)

------------------------------------------------------------------ partículas que seguem a câmera
local anchor = Instance.new("Part")
anchor.Name = "AmbienceAnchor"
anchor.Anchored = true
anchor.CanCollide = false
anchor.CanQuery = false
anchor.CanTouch = false
anchor.Transparency = 1
anchor.Size = Vector3.new(160, 1, 160)
anchor.Parent = workspace

local function emitter(tex: string, rate: number, color: ColorSequence, size: number): ParticleEmitter
	local e = Instance.new("ParticleEmitter")
	e.Texture = tex
	e.Rate = rate
	e.Lifetime = NumberRange.new(7, 11)
	e.Speed = NumberRange.new(2, 5)
	e.SpreadAngle = Vector2.new(40, 40)
	e.EmissionDirection = Enum.NormalId.Bottom
	e.Acceleration = Vector3.new(4, -1.6, 2)
	e.Drag = 0.4
	e.Rotation = NumberRange.new(0, 360)
	e.RotSpeed = NumberRange.new(-120, 120)
	e.Size = NumberSequence.new(size)
	e.Color = color
	e.LightInfluence = 0.6
	e.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1), NumberSequenceKeypoint.new(0.1, 0), NumberSequenceKeypoint.new(0.85, 0), NumberSequenceKeypoint.new(1, 1) })
	e.Orientation = Enum.ParticleOrientation.VelocityPerpendicular
	e.Parent = anchor
	return e
end
local petals = emitter(PETAL, if isMobile then 6 else 14, ColorSequence.new(Color3.new(1, 1, 1)), 0.55)
local leaves = emitter(LEAF, if isMobile then 2 else 5, ColorSequence.new(Color3.fromRGB(255, 255, 255), Color3.fromRGB(230, 180, 110)), 0.7)

------------------------------------------------------------------ pássaros (bandos em V que circulam)
type Flock = { parts: { BasePart }, center: Vector3, radius: number, speed: number, phase: number, height: number }
local flocks: { Flock } = {}
local birdFolder = Instance.new("Folder")
birdFolder.Name = "Birds"
birdFolder.Parent = workspace
local function newFlock(center: Vector3, radius: number, height: number, n: number, color: Color3, size: number)
	local f: Flock = { parts = {}, center = center, radius = radius, speed = 0.05 + math.random() * 0.04, phase = math.random() * 6.28, height = height }
	for i = 1, n do
		local b = Instance.new("WedgePart")
		b.Anchored = true
		b.CanCollide = false
		b.CanQuery = false
		b.CanTouch = false
		b.CastShadow = false
		b.Color = color
		b.Size = Vector3.new(size * 2.2, 0.15, size)
		b.Parent = birdFolder
		table.insert(f.parts, b)
	end
	table.insert(flocks, f)
end
newFlock(Vector3.new(-400, 0, -900), 220, 110, 5, Color3.fromRGB(40, 40, 50), 1.2)
newFlock(Vector3.new(150, 0, -200), 260, 130, 6, Color3.fromRGB(40, 40, 50), 1.2)
newFlock(Vector3.new(-600, 0, -1500), 300, 150, 4, Color3.fromRGB(40, 40, 50), 1.2)
newFlock(Vector3.new(700, 0, 1350), 180, 70, 7, Color3.fromRGB(245, 245, 245), 1.8) -- gaivotas do porto
newFlock(Vector3.new(400, 0, 1500), 240, 90, 5, Color3.fromRGB(245, 245, 245), 1.8)

------------------------------------------------------------------ vapor dos bueiros e fumaça da usina
local function smokeAt(parent: BasePart, rate: number, size: number, life: number, color: Color3, speed: number)
	local att = Instance.new("Attachment")
	att.Parent = parent
	local e = Instance.new("ParticleEmitter")
	e.Texture = SMOKE
	e.Rate = rate
	e.Lifetime = NumberRange.new(life * 0.7, life)
	e.Speed = NumberRange.new(speed * 0.6, speed)
	e.SpreadAngle = Vector2.new(12, 12)
	e.EmissionDirection = Enum.NormalId.Top
	e.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, size * 0.4), NumberSequenceKeypoint.new(1, size * 2.2) })
	e.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.55), NumberSequenceKeypoint.new(1, 1) })
	e.Color = ColorSequence.new(color)
	e.Acceleration = Vector3.new(3, 0.5, 1)
	e.LightInfluence = 0.8
	e.Parent = att
	return e
end
-- vapor em alguns bueiros aleatórios (entradas do esgoto ficam iguais aos outros, sem pista)
local steamCount = 0
local function addSteam(p: Instance)
	if not p:IsA("BasePart") or p.Name ~= "Manhole" then
		return
	end
	steamCount += 1
	if steamCount % 23 ~= 0 then
		return
	end
	smokeAt(p, 1.5, 3, 3.5, Color3.fromRGB(235, 235, 240), 4)
end
task.spawn(function()
	local street = mc and mc:WaitForChild("Street", 30)
	local holes = street and street:WaitForChild("Manholes", 30)
	if not holes then
		return
	end
	for _, p in holes:GetChildren() do
		addSteam(p)
	end
	holes.ChildAdded:Connect(addSteam)
end)

local plantFire: BasePart? = nil
task.spawn(function()
	local lm = mc and mc:WaitForChild("Landmarks", 20)
	local plant = lm and lm:WaitForChild("Plant", 60)
	local stack = plant and plant:WaitForChild("Plant_Red", 60)
	if stack and stack:IsA("BasePart") then
		local top = Instance.new("Part")
		top.Name = "StackSmoke"
		top.Anchored = true
		top.CanCollide = false
		top.CanQuery = false
		top.CanTouch = false
		top.Transparency = 1
		top.Size = Vector3.new(6, 1, 6)
		top.Position = stack.Position + Vector3.new(0, stack.Size.Y / 2 + 2, 0)
		top.Parent = workspace
		smokeAt(top, 5, 14, 9, Color3.fromRGB(215, 215, 220), 14)
		plantFire = top
	end
end)

------------------------------------------------------------------ ゴゴゴ nos lugares misteriosos
local MYSTERY = {
	Vector3.new(1000, 52, 515), -- pedra com rosto
	Vector3.new(-520, 100, -1770), -- cemitério da colina
	Vector3.new(860, 60, -230), -- casa da garota (beco)
	Vector3.new(-198, 130, -2040), -- túnel da floresta
}
for _, pos in MYSTERY do
	local p = Instance.new("Part")
	p.Name = "MenacingAnchor"
	p.Anchored = true
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	p.Transparency = 1
	p.Size = Vector3.new(1, 1, 1)
	p.Position = pos
	p.Parent = workspace
	local bg = Instance.new("BillboardGui")
	bg.Size = UDim2.fromScale(16, 6)
	bg.MaxDistance = 140
	bg.LightInfluence = 0
	local t = Instance.new("TextLabel")
	t.Size = UDim2.fromScale(1, 1)
	t.BackgroundTransparency = 1
	t.Text = "ゴ ゴ ゴ ゴ"
	t.TextScaled = true
	t.Font = Enum.Font.GothamBlack
	t.TextColor3 = Color3.fromRGB(170, 90, 230)
	t.TextStrokeColor3 = Color3.fromRGB(40, 10, 60)
	t.TextStrokeTransparency = 0
	t.Parent = bg
	bg.Parent = p
	CollectionService:AddTag(t, "MenacingText")
end

-- todos os ゴゴゴ tremem levemente
task.spawn(function()
	local i = 0
	while true do
		i += 1
		local camPos = workspace.CurrentCamera.CFrame.Position
		for _, inst in CollectionService:GetTagged("Menacing") do
			local g = inst:FindFirstChild("Gogogo")
			local lbl = g and g:FindFirstChildOfClass("TextLabel")
			if lbl and g:IsA("BillboardGui") then
				local a = g.Adornee or g.Parent
				local p = if a and a:IsA("BasePart") then a.Position elseif inst:IsA("Model") then inst:GetPivot().Position else nil
				g.Enabled = p ~= nil and (p - camPos).Magnitude < g.MaxDistance
				lbl.Rotation = -8 + math.sin(i * 0.9) * 3
			end
		end
		for _, lbl in CollectionService:GetTagged("MenacingText") do
			local bg = (lbl :: TextLabel).Parent :: BillboardGui
			local anchor = bg.Parent :: BasePart
			bg.Enabled = (anchor.Position - camPos).Magnitude < bg.MaxDistance;
			(lbl :: TextLabel).Rotation = -6 + math.sin(i * 0.8) * 3
		end
		task.wait(0.12)
	end
end)

------------------------------------------------------------------ linhas de velocidade (queda/corrida rápida)
local gui = Instance.new("ScreenGui")
gui.Name = "SpeedLines"
gui.ResetOnSpawn = false
gui.IgnoreGuiInset = true
gui.Parent = player:WaitForChild("PlayerGui")
local holder = Instance.new("Frame")
holder.BackgroundTransparency = 1
holder.Size = UDim2.fromScale(1, 1)
holder.Parent = gui
local vignette = Instance.new("ImageLabel")
vignette.BackgroundTransparency = 1
vignette.Size = UDim2.fromScale(1, 1)
vignette.Image = "rbxasset://textures/ui/TopBar/WhiteOverlayAsset.png"
vignette.ImageTransparency = 1
vignette.Visible = false
vignette.Parent = holder
local lines: { Frame } = {}
for i = 1, 22 do
	local f = Instance.new("Frame")
	f.AnchorPoint = Vector2.new(0.5, 0.5)
	f.BorderSizePixel = 0
	f.BackgroundColor3 = Color3.new(1, 1, 1)
	f.BackgroundTransparency = 1
	f.Size = UDim2.new(0.35, 0, 0, 2)
	local a = (i / 22) * math.pi * 2
	f.Position = UDim2.fromScale(0.5 + math.cos(a) * 0.55, 0.5 + math.sin(a) * 0.55)
	f.Rotation = math.deg(a)
	f.Parent = holder
	lines[i] = f
end

------------------------------------------------------------------ sons ambientes
local soundGroup = Instance.new("SoundGroup")
soundGroup.Name = "Ambience"
soundGroup.Volume = 0.6
soundGroup.Parent = game:GetService("SoundService")
local function amb(id: string, vol: number): Sound
	local s = Instance.new("Sound")
	s.SoundId = id
	s.Looped = true
	s.Volume = 0
	s:SetAttribute("Target", vol)
	s.SoundGroup = soundGroup
	s.Parent = soundGroup
	s:Play()
	return s
end
local birds = amb("rbxassetid://9119383684", 0.35)
local night = amb("rbxassetid://9125485532", 0.3)
local harbor = amb("rbxassetid://9112869530", 0.55)
local gulls = amb("rbxassetid://9112870701", 0.35)
local drips = amb("rbxassetid://9126190860", 0.6)
local PORT = Vector3.new(700, 0, 1400)

local function fade(s: Sound, v: number)
	if math.abs(s.Volume - v) > 0.01 then
		TweenService:Create(s, TweenInfo.new(1.5), { Volume = v }):Play()
	end
end

task.spawn(function()
	while true do
		local ch = player.Character
		local root = ch and ch:FindFirstChild("HumanoidRootPart")
		if root and root:IsA("BasePart") then
			local pos = root.Position
			local underground = pos.Y < -24
			local f = nightFactor(Lighting.ClockTime)
			local portK = math.clamp(1 - ((Vector3.new(pos.X, 0, pos.Z) - PORT).Magnitude - 150) / 350, 0, 1)
			local indoor = workspace:Raycast(pos, Vector3.new(0, 40, 0)) ~= nil
			local outK = if underground then 0 elseif indoor then 0.35 else 1
			fade(birds, (birds:GetAttribute("Target") :: number) * (1 - f) * outK * (1 - portK * 0.6))
			fade(night, (night:GetAttribute("Target") :: number) * f * outK)
			fade(harbor, (harbor:GetAttribute("Target") :: number) * portK * outK)
			fade(gulls, (gulls:GetAttribute("Target") :: number) * portK * (1 - f) * outK)
			fade(drips, if underground then (drips:GetAttribute("Target") :: number) else 0)
		end
		task.wait(1)
	end
end)

------------------------------------------------------------------ laço por quadro
local t = 0
RunService.RenderStepped:Connect(function(dt)
	t += dt
	local cam = workspace.CurrentCamera
	if not cam then
		return
	end
	local cp = cam.CFrame.Position
	local underground = cp.Y < -24
	anchor.CFrame = CFrame.new(cp + Vector3.new(0, 28, 0))
	local day = nightFactor(Lighting.ClockTime) < 0.6
	petals.Enabled = not underground
	leaves.Enabled = not underground and day
	-- pássaros
	for _, f in flocks do
		local a = f.phase + t * f.speed * 6.28
		local c = f.center + Vector3.new(math.cos(a) * f.radius, f.height + math.sin(a * 2) * 8, math.sin(a) * f.radius)
		local dir = Vector3.new(-math.sin(a), 0, math.cos(a))
		local flap = math.sin(t * 9 + f.phase) * 0.35
		for i, b in f.parts do
			local row = (i + 1) // 2
			local side = if i % 2 == 0 then 1 else -1
			local off = -dir * row * 5 + dir:Cross(Vector3.yAxis) * side * row * 4
			local pos = c + off + Vector3.new(0, math.sin(t * 2 + i) * 0.8, 0)
			b.CFrame = CFrame.lookAt(pos, pos + dir) * CFrame.Angles(0, math.pi / 2, flap * side)
		end
	end
	-- linhas de velocidade
	local ch = player.Character
	local root = ch and ch:FindFirstChild("HumanoidRootPart")
	local v = if root and root:IsA("BasePart") then root.AssemblyLinearVelocity.Magnitude else 0
	local k = math.clamp((v - 45) / 60, 0, 1)
	for i, f in lines do
		local flick = 0.5 + 0.5 * math.sin(t * 40 + i * 2.3)
		f.BackgroundTransparency = 1 - k * 0.55 * flick
	end
end)

------------------------------------------------------------------ contorno "inverted hull" visto por dentro
-- A casca de contorno da estação, vista de DENTRO do hall/plataforma, pinta tudo de preto.
-- Só nesses volumes (caixas abaixo) ela some para este jogador; fora deles o contorno fica sempre.
local STATION_INSIDE = {
	-- hall + 2º andar (Blender x -7.7..33.7, y -6.2..6.2) e a ala/torre
	{ c = Vector3.new(-404.6, 20, -885), h = Vector3.new(76, 16, 23) },
	{ c = Vector3.new(-530, 18, -880), h = Vector3.new(52, 16, 24) },
	-- plataforma coberta
	{ c = Vector3.new(-404.6, 11, -917), h = Vector3.new(92, 7, 9) },
}
local stnShell: BasePart? = nil
task.spawn(function()
	while true do
		if not (stnShell and stnShell.Parent) then
			local icons = mc and mc:FindFirstChild("Icons")
			local st = icons and icons:FindFirstChild("Station")
			local o = st and st:FindFirstChild("Stn_Outline")
			stnShell = if o and o:IsA("BasePart") then o else nil
		end
		if stnShell then
			local cam = workspace.CurrentCamera.CFrame.Position
			local inside = false
			for _, b in STATION_INSIDE do
				local d = cam - b.c
				if math.abs(d.X) < b.h.X and math.abs(d.Y) < b.h.Y and math.abs(d.Z) < b.h.Z then
					inside = true
					break
				end
			end
			stnShell.LocalTransparencyModifier = if inside then 1 else 0
		end
		task.wait(0.15)
	end
end)

------------------------------------------------------------------ céu JoJo: dia (mostarda/menta/roxo) e noite
-- As texturas ficam como atributos no Sky (DayBk, NightBk...). O esgoto (SewerClient) não mexe no Sky.
task.spawn(function()
	local sky = Lighting:WaitForChild("Sky", 20)
	if not sky or not sky:IsA("Sky") then
		return
	end
	local faces = { "Bk", "Ft", "Lf", "Rt", "Up", "Dn" }
	local current = ""
	while true do
		local mode = if nightFactor(Lighting.ClockTime) > 0.5 then "Night" else "Day"
		if mode ~= current then
			current = mode
			for _, f in faces do
				local id = sky:GetAttribute(mode .. f)
				if typeof(id) == "string" then
					(sky :: any)["Skybox" .. f] = id
				end
			end
		end
		task.wait(2)
	end
end)
