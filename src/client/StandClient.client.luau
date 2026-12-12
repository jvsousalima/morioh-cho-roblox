--!strict
-- Stands + PvP (cliente): controles, HUD estilo lista de habilidades à direita (com recarga),
-- barras de vida/energia, roleta da flecha, botões de celular móveis e efeitos.
-- Quem decide se o golpe vale é o servidor (Stands.server).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local Lighting = game:GetService("Lighting")
local HttpService = game:GetService("HttpService")
local Debris = game:GetService("Debris")

local player = Players.LocalPlayer
local StandData = require(ReplicatedStorage:WaitForChild("Common"):WaitForChild("StandData"))
local C = StandData.Combat
local remotes = ReplicatedStorage:WaitForChild("StandRemotes")
local evSummon = remotes:WaitForChild("Summon") :: RemoteEvent
local evAbility = remotes:WaitForChild("Ability") :: RemoteEvent
local evBlock = remotes:WaitForChild("Block") :: RemoteEvent
local evDash = remotes:WaitForChild("Dash") :: RemoteEvent
local evUseArrow = remotes:WaitForChild("UseArrow") :: RemoteEvent
local evSaveLayout = remotes:WaitForChild("SaveLayout") :: RemoteEvent
local evRoll = remotes:WaitForChild("Roll") :: RemoteEvent
local evCd = remotes:WaitForChild("Cooldown") :: RemoteEvent
local evFx = remotes:WaitForChild("Fx") :: RemoteEvent
local evKnock = remotes:WaitForChild("Knock") :: RemoteEvent

local isTouch = UserInputService.TouchEnabled and not UserInputService.KeyboardEnabled

-- sons (Creator Store, livres). Trocar por sons próprios depois.
local SND = {
	light = { "rbxassetid://132504023010884", "rbxassetid://126895218143022", "rbxassetid://96439476779754" },
	heavy = "rbxassetid://137499859855978",
	ground = "rbxassetid://79476956608476",
	whoosh = "rbxassetid://111254855668531",
}

local FONT = Font.new("rbxasset://fonts/families/GothamSSm.json", Enum.FontWeight.Bold)
local FONT_REG = Font.new("rbxasset://fonts/families/GothamSSm.json", Enum.FontWeight.Medium)

------------------------------------------------------------------ util
local function myStand(): StandData.Stand?
	local id = player:GetAttribute("Stand")
	return if typeof(id) == "string" then StandData.ById[id] else nil
end

local function charParts(): (Model?, Humanoid?, BasePart?)
	local ch = player.Character
	local hum = ch and ch:FindFirstChildOfClass("Humanoid")
	local root = ch and ch:FindFirstChild("HumanoidRootPart") :: BasePart?
	return ch, hum, root
end

local function aimPoint(): Vector3?
	local cam = workspace.CurrentCamera
	local ch, _, root = charParts()
	if not cam or not ch or not root then
		return nil
	end
	local sp: Vector2
	if isTouch then
		sp = cam.ViewportSize / 2
	else
		sp = UserInputService:GetMouseLocation()
	end
	local ray = cam:ViewportPointToRay(sp.X, sp.Y)
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	local ignore: { Instance } = { ch }
	for _, n in { "Stands", "LocalDebris", "ArrowPickups" } do
		local f = workspace:FindFirstChild(n)
		if f then
			table.insert(ignore, f)
		end
	end
	params.FilterDescendantsInstances = ignore
	local res = workspace:Raycast(ray.Origin, ray.Direction * 300, params)
	local pos = if res then res.Position else ray.Origin + ray.Direction * 300
	-- mira atrás do jogador (câmera de lado) vira "para frente"
	if (pos - root.Position):Dot(cam.CFrame.LookVector) < 0 then
		pos = root.Position + cam.CFrame.LookVector * 20
	end
	return pos
end

local function sound(id: string, at: Vector3?, vol: number?)
	local s = Instance.new("Sound")
	s.SoundId = id
	s.Volume = vol or 0.6
	s.PlaybackSpeed = 0.95 + math.random() * 0.1
	if at then
		local a = Instance.new("Attachment")
		a.WorldPosition = at
		a.Parent = workspace.Terrain
		s.RollOffMinDistance = 10
		s.RollOffMaxDistance = 120
		s.Parent = a
		Debris:AddItem(a, 3)
	else
		s.Parent = workspace
		Debris:AddItem(s, 3)
	end
	s:Play()
end

-- tremor de tela LEVE (pedido do usuário)
local shakeK = 0
local function shake(k: number)
	shakeK = math.max(shakeK, k)
end
RunService.RenderStepped:Connect(function(dt)
	if shakeK > 0.0005 then
		local cam = workspace.CurrentCamera
		cam.CFrame *= CFrame.Angles((math.random() - 0.5) * shakeK, (math.random() - 0.5) * shakeK, 0)
		shakeK *= math.exp(-dt * 14)
	end
end)

------------------------------------------------------------------ HUD (vidro translúcido, tudo arredondado)
local gui = Instance.new("ScreenGui")
gui.Name = "StandHUD"
gui.ResetOnSpawn = false
gui.IgnoreGuiInset = true
gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
gui.Parent = player:WaitForChild("PlayerGui")

local GLASS = Color3.fromHex("2a3147")
local function corner(p: Instance, r: number)
	local c = Instance.new("UICorner")
	c.CornerRadius = UDim.new(0, r)
	c.Parent = p
end
local function round(p: Instance)
	local c = Instance.new("UICorner")
	c.CornerRadius = UDim.new(1, 0) -- cápsula / círculo
	c.Parent = p
end
local function stroke(p: Instance, t: number, color: Color3?)
	local s = Instance.new("UIStroke")
	s.Thickness = 1
	s.Color = color or Color3.new(1, 1, 1)
	s.Transparency = t
	s.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	s.Parent = p
	return s
end
-- "vidro": fundo escuro translúcido, um pouco mais claro em cima (brilho), borda clara fraca.
-- (UIGradient em TextLabel/TextButton apagaria o texto: neles vai só a cor)
local function glass(p: GuiObject, alpha: number?)
	p.BackgroundColor3 = GLASS
	p.BackgroundTransparency = alpha or 0.32
	p.BorderSizePixel = 0
	if not (p:IsA("TextLabel") or p:IsA("TextButton")) then
		local g = Instance.new("UIGradient")
		g.Rotation = 90
		g.Color = ColorSequence.new({
			ColorSequenceKeypoint.new(0, Color3.fromHex("ffffff")),
			ColorSequenceKeypoint.new(0.45, Color3.fromHex("c9d2e8")),
			ColorSequenceKeypoint.new(1, Color3.fromHex("8a94ad")),
		})
		g.Parent = p
	end
	if p:IsA("TextLabel") or p:IsA("TextButton") then
		(p :: any).TextStrokeTransparency = 0.75
	end
	stroke(p, 0.78)
end
local function label(parent: Instance, text: string, size: number, font: Font?): TextLabel
	local t = Instance.new("TextLabel")
	t.BackgroundTransparency = 1
	t.FontFace = font or FONT
	t.TextSize = size
	t.TextColor3 = Color3.new(1, 1, 1)
	t.Text = text
	t.Parent = parent
	return t
end

-- lista de habilidades à direita
local ROW_H = if isTouch then 24 else 28
local panel = Instance.new("Frame")
panel.Name = "Abilities"
panel.AnchorPoint = Vector2.new(1, 0.5)
panel.Position = UDim2.new(1, -14, 0.5, 0)
panel.Size = UDim2.fromOffset(if isTouch then 160 else 200, 400)
panel.BackgroundTransparency = 1
panel.Parent = gui
local list = Instance.new("UIListLayout")
list.Padding = UDim.new(0, 4)
list.VerticalAlignment = Enum.VerticalAlignment.Center
list.HorizontalAlignment = Enum.HorizontalAlignment.Right
list.SortOrder = Enum.SortOrder.LayoutOrder
list.Parent = panel

local header = label(panel, "", 14)
header.Size = UDim2.new(1, -6, 0, 20)
header.TextXAlignment = Enum.TextXAlignment.Right
header.TextStrokeTransparency = 0.6
header.LayoutOrder = 0

type Row = { frame: Frame, fill: Frame, secs: TextLabel, accent: Frame, id: string }
local rows: { [string]: Row } = {}
local cdEnd: { [string]: number } = {}
local cdLen: { [string]: number } = {}

local function keyText(k: string): string
	if k == "MouseButton1" then
		return "M1"
	end
	return k
end

local function makeRow(id: string, key: string, name: string, color: Color3, order: number): Row
	local f = Instance.new("Frame")
	f.Name = id
	f.Size = UDim2.new(1, 0, 0, ROW_H)
	f.LayoutOrder = order
	f.ClipsDescendants = true
	glass(f)
	round(f)
	-- recarga: cápsula clara que diminui
	local fill = Instance.new("Frame")
	fill.Name = "Cd"
	fill.BackgroundColor3 = Color3.new(1, 1, 1)
	fill.BackgroundTransparency = 0.82
	fill.BorderSizePixel = 0
	fill.Size = UDim2.fromScale(0, 1)
	fill.Parent = f
	round(fill)
	-- bolinha de tecla
	local kb = Instance.new("TextLabel")
	kb.Size = UDim2.fromOffset(ROW_H - 6, ROW_H - 6)
	kb.Position = UDim2.new(0, 3, 0.5, 0)
	kb.AnchorPoint = Vector2.new(0, 0.5)
	kb.BackgroundColor3 = color
	kb.BackgroundTransparency = 0.55
	kb.FontFace = FONT
	kb.TextSize = if isTouch then 10 else 11
	kb.TextColor3 = Color3.new(1, 1, 1)
	kb.Text = keyText(key)
	kb.Parent = f
	round(kb)
	local n = label(f, name, if isTouch then 11 else 13, FONT_REG)
	n.Position = UDim2.new(0, ROW_H + 4, 0, 0)
	n.Size = UDim2.new(1, -ROW_H - 50, 1, 0)
	n.TextXAlignment = Enum.TextXAlignment.Left
	n.TextTruncate = Enum.TextTruncate.AtEnd
	n.TextStrokeTransparency = 0.8
	local secs = label(f, "", if isTouch then 11 else 12)
	secs.AnchorPoint = Vector2.new(1, 0)
	secs.Position = UDim2.new(1, -10, 0, 0)
	secs.Size = UDim2.new(0, 40, 1, 0)
	secs.TextXAlignment = Enum.TextXAlignment.Right
	secs.TextColor3 = Color3.fromHex("ffe2a6")
	f.Parent = panel
	local r: Row = { frame = f, fill = fill, secs = secs, accent = kb :: any, id = id }
	rows[id] = r
	return r
end

local function rebuildRows()
	for _, r in rows do
		r.frame:Destroy()
	end
	table.clear(rows)
	local s = myStand()
	if not s then
		header.Text = "Sem stand · ache uma flecha"
		header.TextColor3 = Color3.fromHex("cfd3dc")
		makeRow("dash", StandData.Keys.Dash, "Esquiva", Color3.fromHex("9aa3b5"), 90)
		makeRow("block", StandData.Keys.Block, "Defesa", Color3.fromHex("9aa3b5"), 91)
		return
	end
	local skinId = player:GetAttribute("StandSkin")
	local skinName = ""
	for _, k in s.skins do
		if k.id == skinId then
			skinName = " · " .. k.name
		end
	end
	local col = StandData.skinColor(s.id, if typeof(skinId) == "string" and skinId ~= "" then skinId else nil)
	header.Text = s.name .. skinName
	header.TextColor3 = col
	makeRow("summon", StandData.Keys.Summon, "Invocar stand", col, 1)
	for i, a in s.abilities do
		makeRow(a.id, a.key, a.name, col, 1 + i)
	end
	makeRow("dash", StandData.Keys.Dash, "Esquiva", Color3.fromHex("9aa3b5"), 90)
	makeRow("block", StandData.Keys.Block, "Defesa", Color3.fromHex("9aa3b5"), 91)
end
player:GetAttributeChangedSignal("Stand"):Connect(rebuildRows)
player:GetAttributeChangedSignal("StandSkin"):Connect(rebuildRows)
rebuildRows()

-- barras (embaixo, no centro): level + XP, vida, energia
local bars = Instance.new("Frame")
bars.AnchorPoint = Vector2.new(0.5, 1)
bars.Position = UDim2.new(0.5, 0, 1, if isTouch then -10 else -20)
bars.Size = UDim2.fromOffset(280, 44)
bars.BackgroundTransparency = 1
bars.Parent = gui
local function bar(y: number, color: Color3, h: number): (Frame, TextLabel)
	local bg = Instance.new("Frame")
	bg.Position = UDim2.fromOffset(0, y)
	bg.Size = UDim2.new(1, 0, 0, h)
	glass(bg, 0.35)
	round(bg)
	bg.ClipsDescendants = true
	bg.Parent = bars
	local fg = Instance.new("Frame")
	fg.Size = UDim2.fromScale(1, 1)
	fg.BackgroundColor3 = color
	fg.BackgroundTransparency = 0.15
	fg.BorderSizePixel = 0
	fg.Parent = bg
	round(fg)
	local t = label(bg, "", if h >= 12 then 10 else 9)
	t.Size = UDim2.fromScale(1, 1)
	t.TextStrokeTransparency = 0.5
	return fg, t
end
local xpFill, xpText = bar(0, Color3.fromHex("ffd27a"), 8)
local hpFill, hpText = bar(13, Color3.fromHex("5fd38a"), 14)
local enFill, enText = bar(32, Color3.fromHex("58c7ff"), 10)

-- pílula de estado (em cima)
local pill = Instance.new("TextLabel")
pill.AnchorPoint = Vector2.new(0.5, 0)
pill.Position = UDim2.new(0.5, 0, 0, if isTouch then 54 else 64)
pill.Size = UDim2.fromOffset(170, 22)
glass(pill, 0.35)
round(pill)
pill.FontFace = FONT
pill.TextSize = 11
pill.TextColor3 = Color3.new(1, 1, 1)
pill.Visible = false
pill.Parent = gui
local pillStroke = pill:FindFirstChildOfClass("UIStroke") :: UIStroke

-- aviso rápido (toast)
local function toast(text: string, color: Color3?)
	local t = Instance.new("TextLabel")
	t.AnchorPoint = Vector2.new(0.5, 0)
	t.Position = UDim2.new(0.5, 0, 0, 104)
	t.AutomaticSize = Enum.AutomaticSize.X
	t.Size = UDim2.fromOffset(0, 28)
	glass(t, 0.3)
	round(t)
	t.FontFace = FONT
	t.TextSize = 13
	t.TextColor3 = color or Color3.new(1, 1, 1)
	t.Text = "   " .. text .. "   "
	t.Parent = gui
	TweenService:Create(t, TweenInfo.new(0.35, Enum.EasingStyle.Quad), { Position = UDim2.new(0.5, 0, 0, 92) }):Play()
	task.delay(2.8, function()
		TweenService:Create(t, TweenInfo.new(0.4), { TextTransparency = 1, BackgroundTransparency = 1 }):Play()
		Debris:AddItem(t, 0.5)
	end)
end

------------------------------------------------------------------ status (level / pontos), estilo GPO
local statBtn = Instance.new("TextButton")
statBtn.AnchorPoint = Vector2.new(0, 1)
statBtn.Position = UDim2.new(0, 14, 1, if isTouch then -60 else -64)
statBtn.Size = UDim2.fromOffset(96, 26)
glass(statBtn, 0.35)
round(statBtn)
statBtn.FontFace = FONT
statBtn.TextSize = 12
statBtn.TextColor3 = Color3.new(1, 1, 1)
statBtn.AutoButtonColor = false
statBtn.Text = "Status"
statBtn.Parent = gui

local statPanel = Instance.new("Frame")
statPanel.AnchorPoint = Vector2.new(0, 1)
statPanel.Position = UDim2.new(0, 14, 1, if isTouch then -92 else -96)
statPanel.Size = UDim2.fromOffset(250, 210)
glass(statPanel, 0.3)
corner(statPanel, 18)
statPanel.Visible = false
statPanel.Parent = gui
local spTitle = label(statPanel, "", 14)
spTitle.Position = UDim2.fromOffset(16, 8)
spTitle.Size = UDim2.new(1, -32, 0, 22)
spTitle.TextXAlignment = Enum.TextXAlignment.Left
local spPts = label(statPanel, "", 12, FONT_REG)
spPts.Position = UDim2.fromOffset(16, 28)
spPts.Size = UDim2.new(1, -32, 0, 18)
spPts.TextXAlignment = Enum.TextXAlignment.Left
spPts.TextColor3 = Color3.fromHex("ffd27a")
local statLabels: { [string]: TextLabel } = {}
local addStat = remotes:WaitForChild("AddStat") :: RemoteEvent
for i, st in StandData.Stats do
	local y = 52 + (i - 1) * 38
	local row = Instance.new("Frame")
	row.Position = UDim2.fromOffset(10, y)
	row.Size = UDim2.new(1, -20, 0, 32)
	glass(row, 0.5)
	round(row)
	row.Parent = statPanel
	local n = label(row, st.name, 13)
	n.Position = UDim2.fromOffset(14, 0)
	n.Size = UDim2.new(0, 90, 0, 18)
	n.TextXAlignment = Enum.TextXAlignment.Left
	local d = label(row, st.desc, 9, FONT_REG)
	d.Position = UDim2.fromOffset(14, 16)
	d.Size = UDim2.new(1, -90, 0, 14)
	d.TextXAlignment = Enum.TextXAlignment.Left
	d.TextTransparency = 0.35
	local v = label(row, "0", 13)
	v.AnchorPoint = Vector2.new(1, 0)
	v.Position = UDim2.new(1, -40, 0, 0)
	v.Size = UDim2.new(0, 40, 1, 0)
	v.TextXAlignment = Enum.TextXAlignment.Right
	statLabels[st.id] = v
	local plus = Instance.new("TextButton")
	plus.AnchorPoint = Vector2.new(1, 0.5)
	plus.Position = UDim2.new(1, -5, 0.5, 0)
	plus.Size = UDim2.fromOffset(24, 24)
	plus.BackgroundColor3 = Color3.fromHex("ffd27a")
	plus.BackgroundTransparency = 0.3
	plus.FontFace = FONT
	plus.TextSize = 16
	plus.TextColor3 = Color3.fromHex("1c2233")
	plus.Text = "+"
	plus.Parent = row
	round(plus)
	local sid = st.id
	plus.Activated:Connect(function()
		addStat:FireServer(sid, 1)
	end)
end
statBtn.Activated:Connect(function()
	statPanel.Visible = not statPanel.Visible
end)
local function refreshStats()
	local lv = player:GetAttribute("Level") or 1
	local pts = player:GetAttribute("Points") or 0
	spTitle.Text = "Nível " .. tostring(lv)
	spPts.Text = tostring(pts) .. " pontos para distribuir"
	statBtn.Text = if pts > 0 then "Status  +" .. tostring(pts) else "Status"
	for id, l in statLabels do
		l.Text = tostring(player:GetAttribute("Stat_" .. id) or 0)
	end
end
player.AttributeChanged:Connect(function(a)
	if a == "Level" or a == "Points" or string.sub(a, 1, 5) == "Stat_" then
		refreshStats()
	end
end)
refreshStats()

------------------------------------------------------------------ flecha: stand novo (sem roleta)
local rolling = false
local function playRoulette(standId: string, skinId: string?)
	local res = StandData.ById[standId]
	if not res then
		return
	end
	local skinName = nil
	if skinId then
		for _, k in res.skins do
			if k.id == skinId then
				skinName = k.name
			end
		end
	end
	local card = Instance.new("Frame")
	card.AnchorPoint = Vector2.new(0.5, 0.5)
	card.Position = UDim2.fromScale(0.5, 0.42)
	card.Size = UDim2.fromOffset(340, 84)
	glass(card, 0.3)
	corner(card, 24)
	card.Parent = gui
	local t1 = label(card, "Seu stand despertou", 12, FONT_REG)
	t1.Size = UDim2.new(1, 0, 0, 30)
	t1.TextTransparency = 0.25
	local t2 = label(card, res.name .. (if skinName then "  ·  " .. skinName else ""), 20)
	t2.Position = UDim2.fromOffset(0, 26)
	t2.Size = UDim2.new(1, 0, 0, 30)
	t2.TextColor3 = StandData.skinColor(standId, skinId)
	local t3 = label(card, res.desc, 11, FONT_REG)
	t3.Position = UDim2.fromOffset(12, 54)
	t3.Size = UDim2.new(1, -24, 0, 22)
	t3.TextWrapped = true
	t3.TextTransparency = 0.2
	task.delay(3.2, function()
		for _, d in card:GetDescendants() do
			if d:IsA("TextLabel") then
				TweenService:Create(d, TweenInfo.new(0.4), { TextTransparency = 1 }):Play()
			end
		end
		TweenService:Create(card, TweenInfo.new(0.4), { BackgroundTransparency = 1 }):Play()
		Debris:AddItem(card, 0.5)
	end)
end
evRoll.OnClientEvent:Connect(function(standId: string, skinId: string?)
	task.spawn(playRoulette, standId, skinId)
end)

------------------------------------------------------------------ ações
local blocking = false
local barrageHeld = false

local function holdingTool(): boolean
	local ch = player.Character
	return ch ~= nil and ch:FindFirstChildOfClass("Tool") ~= nil
end

local function localCdLeft(id: string): number
	return math.max((cdEnd[id] or 0) - os.clock(), 0)
end

local function useAbility(id: string)
	if rolling or blocking then
		return
	end
	local s = myStand()
	if not s then
		return
	end
	local ab = StandData.ability(s.id, id)
	if not ab or localCdLeft(id) > 0 then
		return
	end
	if (player:GetAttribute("Energy") or 0) < (if ab.kind == "barrage" then 1 else ab.energy) then
		toast("Sem energia", Color3.fromHex("58c7ff"))
		return
	end
	local aim = aimPoint()
	if aim then
		evAbility:FireServer(id, aim)
	end
end

local function startBarrage()
	if barrageHeld then
		return
	end
	barrageHeld = true
	task.spawn(function()
		while barrageHeld do
			local s = myStand()
			if not s or holdingTool() then
				break
			end
			local ab = StandData.ability(s.id, "barrage")
			if not ab then
				break
			end
			useAbility("barrage")
			task.wait(ab.tick or 0.11)
		end
		barrageHeld = false
	end)
end

local function setBlock(on: boolean)
	if blocking == on then
		return
	end
	blocking = on
	evBlock:FireServer(on)
end

local function dash()
	local _, hum, root = charParts()
	if not hum or not root or localCdLeft("dash") > 0 then
		return
	end
	if (player:GetAttribute("Energy") or 0) < C.DashEnergy or player:GetAttribute("Stunned") or player:GetAttribute("TimeStopped") then
		return
	end
	local dir = hum.MoveDirection
	if dir.Magnitude < 0.1 then
		local lv = workspace.CurrentCamera.CFrame.LookVector
		dir = Vector3.new(lv.X, 0, lv.Z)
	end
	dir = dir.Unit
	cdEnd["dash"] = os.clock() + C.DashCooldown
	cdLen["dash"] = C.DashCooldown
	root.AssemblyLinearVelocity = dir * C.DashSpeed + Vector3.new(0, 8, 0)
	evDash:FireServer()
	sound(SND.whoosh, root.Position, 0.5)
end

local function summon()
	if myStand() and not rolling then
		evSummon:FireServer()
	end
end

evCd.OnClientEvent:Connect(function(id: string, secs: number)
	cdEnd[id] = os.clock() + secs
	cdLen[id] = secs
end)

evKnock.OnClientEvent:Connect(function(vel: Vector3, stun: number)
	local _, hum, root = charParts()
	if root and hum then
		root.AssemblyLinearVelocity = vel
		if vel.Y > 20 then
			hum:ChangeState(Enum.HumanoidStateType.FallingDown)
		end
	end
end)

------------------------------------------------------------------ teclado / mouse
local KEYS: { [Enum.KeyCode]: string } = {}
local function keyFor(name: string): Enum.KeyCode?
	local ok, k = pcall(function()
		return (Enum.KeyCode :: any)[name]
	end)
	return if ok then k else nil
end

UserInputService.InputBegan:Connect(function(input, gp)
	if gp then
		return
	end
	if input.UserInputType == Enum.UserInputType.MouseButton1 then
		if myStand() and not holdingTool() then
			startBarrage()
		end
		return
	end
	if input.UserInputType ~= Enum.UserInputType.Keyboard then
		return
	end
	local k = input.KeyCode
	if k == keyFor(StandData.Keys.Summon) then
		summon()
	elseif k == keyFor(StandData.Keys.Block) then
		setBlock(true)
	elseif k == keyFor(StandData.Keys.Dash) then
		dash()
	else
		local s = myStand()
		if s then
			for _, a in s.abilities do
				if a.key ~= "MouseButton1" and keyFor(a.key) == k then
					useAbility(a.id)
				end
			end
		end
	end
end)
UserInputService.InputEnded:Connect(function(input)
	if input.UserInputType == Enum.UserInputType.MouseButton1 then
		barrageHeld = false
	elseif input.KeyCode == keyFor(StandData.Keys.Block) then
		setBlock(false)
	end
end)

------------------------------------------------------------------ botões do celular (móveis)
type Btn = { id: string, button: TextButton, cd: TextLabel, default: UDim2 }
local btns: { [string]: Btn } = {}
local editing = false
local mobileGui: ScreenGui? = nil

local function saveLayout()
	local data = {}
	for id, b in btns do
		local p = b.button.Position
		data[id] = { p.X.Scale, p.Y.Scale }
	end
	evSaveLayout:FireServer(HttpService:JSONEncode(data))
end

local function loadLayout(): { [string]: { number } }
	local raw = player:GetAttribute("MobileLayout")
	if typeof(raw) == "string" and raw ~= "" then
		local ok, t = pcall(HttpService.JSONDecode, HttpService, raw)
		if ok and type(t) == "table" then
			return t
		end
	end
	return {}
end

local function buildMobile()
	if not isTouch then
		return
	end
	if mobileGui then
		mobileGui:Destroy()
	end
	table.clear(btns)
	local mg = Instance.new("ScreenGui")
	mg.Name = "StandButtons"
	mg.ResetOnSpawn = false
	mg.Parent = player:WaitForChild("PlayerGui")
	mobileGui = mg
	local saved = loadLayout()
	local function mk(id: string, text: string, size: number, pos: UDim2, onDown: () -> (), onUp: (() -> ())?)
		local b = Instance.new("TextButton")
		b.Name = id
		b.AnchorPoint = Vector2.new(0.5, 0.5)
		b.Size = UDim2.fromOffset(size, size)
		local sv = saved[id]
		b.Position = if sv then UDim2.fromScale(sv[1], sv[2]) else pos
		glass(b, 0.4)
		b.AutoButtonColor = false
		b.FontFace = FONT
		b.TextSize = if size > 70 then 16 else 12
		b.TextWrapped = true
		b.TextColor3 = Color3.new(1, 1, 1)
		b.Text = text
		b.Parent = mg
		round(b)
		local cd = label(b, "", 16)
		cd.Size = UDim2.fromScale(1, 1)
		cd.BackgroundColor3 = Color3.new(0, 0, 0)
		cd.BackgroundTransparency = 1
		cd.TextColor3 = Color3.fromHex("ffd27a")
		round(cd)
		btns[id] = { id = id, button = b, cd = cd, default = pos }
		-- arrastar no modo edição
		local dragging: InputObject? = nil
		b.InputBegan:Connect(function(input)
			if input.UserInputType ~= Enum.UserInputType.Touch and input.UserInputType ~= Enum.UserInputType.MouseButton1 then
				return
			end
			if editing then
				dragging = input
			else
				onDown()
			end
		end)
		b.InputEnded:Connect(function(input)
			if dragging == input then
				dragging = nil
				saveLayout()
			elseif not editing and onUp then
				onUp()
			end
		end)
		UserInputService.InputChanged:Connect(function(input)
			if dragging and (input == dragging or input.UserInputType == Enum.UserInputType.MouseMovement) then
				local vp = workspace.CurrentCamera.ViewportSize
				local p = input.Position
				b.Position = UDim2.fromScale(math.clamp(p.X / vp.X, 0.03, 0.97), math.clamp(p.Y / vp.Y, 0.05, 0.95))
			end
		end)
	end
	-- posições padrão: em volta do botão de pular (canto inferior direito)
	mk("barrage", "RAJADA", 86, UDim2.fromScale(0.80, 0.62), function()
		startBarrage()
	end, function()
		barrageHeld = false
	end)
	mk("summon", "Q\nStand", 56, UDim2.fromScale(0.93, 0.36), summon)
	mk("block", "F\nDefesa", 60, UDim2.fromScale(0.68, 0.80), function()
		setBlock(true)
	end, function()
		setBlock(false)
	end)
	mk("dash", "Esquiva", 56, UDim2.fromScale(0.68, 0.62), dash)
	local s = myStand()
	if s then
		local slots = { UDim2.fromScale(0.80, 0.42), UDim2.fromScale(0.89, 0.50), UDim2.fromScale(0.70, 0.46), UDim2.fromScale(0.93, 0.64) }
		local n = 0
		for _, a in s.abilities do
			if a.kind ~= "barrage" then
				n += 1
				local id = a.id
				mk(id, a.key .. "\n" .. a.name, 58, slots[n] or UDim2.fromScale(0.6, 0.5), function()
					useAbility(id)
				end)
			end
		end
	end
	-- botão de editar
	local ed = Instance.new("TextButton")
	ed.AnchorPoint = Vector2.new(1, 0)
	ed.Position = UDim2.new(1, -10, 0, 50)
	ed.Size = UDim2.fromOffset(96, 28)
	glass(ed, 0.35)
	ed.FontFace = FONT
	ed.TextSize = 12
	ed.TextColor3 = Color3.new(1, 1, 1)
	ed.Text = "✎ Botões"
	ed.Parent = mg
	round(ed)
	local reset = ed:Clone()
	reset.Position = UDim2.new(1, -112, 0, 50)
	reset.Text = "↺ Padrão"
	reset.Visible = false
	reset.Parent = mg
	ed.Activated:Connect(function()
		editing = not editing
		ed.Text = if editing then "✓ Pronto" else "✎ Botões"
		reset.Visible = editing
		for _, b in btns do
			local st = b.button:FindFirstChildOfClass("UIStroke")
			if st then
				st.Color = if editing then Color3.fromHex("ffd27a") else Color3.new(1, 1, 1)
				st.Transparency = if editing then 0 else 0.8
				st.Thickness = if editing then 2 else 1
			end
		end
		if not editing then
			saveLayout()
		end
	end)
	reset.Activated:Connect(function()
		for _, b in btns do
			b.button.Position = b.default
		end
		saveLayout()
	end)
end
player:GetAttributeChangedSignal("Stand"):Connect(buildMobile)
buildMobile()

------------------------------------------------------------------ flecha (ferramenta)
local evUseFruit = remotes:WaitForChild("UseFruit") :: RemoteEvent
local function hookArrow(t: Instance)
	if t:IsA("Tool") and (t.Name == "Flecha" or t.Name == "Rokakaca") and not t:GetAttribute("Hooked") then
		t:SetAttribute("Hooked", true)
		local fruit = t.Name == "Rokakaca"
		t.Activated:Connect(function()
			if fruit then
				evUseFruit:FireServer()
			elseif not rolling then
				evUseArrow:FireServer()
			end
		end)
	end
end
local function watchBackpack()
	local bp = player:WaitForChild("Backpack")
	for _, t in bp:GetChildren() do
		hookArrow(t)
	end
	bp.ChildAdded:Connect(hookArrow)
end
player.CharacterAdded:Connect(function()
	blocking = false
	barrageHeld = false
	task.defer(watchBackpack)
end)
task.defer(watchBackpack)

------------------------------------------------------------------ atualização do HUD + velocidade
RunService.Heartbeat:Connect(function()
	local t = os.clock()
	for id, r in rows do
		local left: number
		if id == "summon" then
			left = 0
			r.accent.BackgroundTransparency = if player:GetAttribute("Summoned") then 0.05 else 0.55
		elseif id == "block" then
			left = 0
			r.accent.BackgroundTransparency = if player:GetAttribute("Blocking") then 0.05 else 0.55
		else
			left = math.max((cdEnd[id] or 0) - t, 0)
		end
		local len = cdLen[id] or 1
		r.fill.Size = UDim2.fromScale(if left > 0 then left / len else 0, 1)
		r.secs.Text = if left > 0 then string.format("%.1fs", left) else ""
		local b = btns[id]
		if b then
			b.cd.Text = if left > 0 then string.format("%.0f", math.ceil(left)) else ""
			b.cd.BackgroundTransparency = if left > 0 then 0.45 else 1
		end
	end
	local _, hum = charParts()
	if hum then
		local hp = math.max(hum.Health, 0)
		hpFill.Size = UDim2.fromScale(hp / math.max(hum.MaxHealth, 1), 1)
		hpText.Text = string.format("%d / %d", math.floor(hp + 0.5), hum.MaxHealth)
		-- velocidade: parado no tempo / atordoado / defendendo
		local want = 16
		if player:GetAttribute("TimeStopped") then
			want = 0
		elseif player:GetAttribute("Stunned") then
			want = 4
		elseif player:GetAttribute("Blocking") then
			want = C.BlockWalkSpeed
		end
		if hum.WalkSpeed <= 16 and hum.WalkSpeed ~= want then
			hum.WalkSpeed = want
		end
	end
	local e = player:GetAttribute("Energy") or 0
	local emx = player:GetAttribute("MaxEnergy") or C.MaxEnergy
	enFill.Size = UDim2.fromScale(math.clamp(e / emx, 0, 1), 1)
	enText.Text = string.format("ENERGIA %d / %d", e, emx)
	local xp, xn = player:GetAttribute("Xp") or 0, player:GetAttribute("XpNext") or 100
	xpFill.Size = UDim2.fromScale(math.clamp(xp / math.max(xn, 1), 0, 1), 1)
	xpText.Text = string.format("NV %d  ·  %d / %d XP", player:GetAttribute("Level") or 1, xp, xn)
	-- pílula de estado
	local text, color = nil, nil
	if player:GetAttribute("TimeStopped") then
		text, color = "TEMPO PARADO", Color3.fromHex("b9a6ff")
	elseif player:GetAttribute("Dazed") then
		text, color = "DESNORTEADO", Color3.fromHex("ffb26b")
	elseif player:GetAttribute("Stunned") then
		text, color = "ATORDOADO", Color3.fromHex("ffb26b")
	elseif player:GetAttribute("InCombat") then
		text, color = "EM COMBATE  " .. tostring(player:GetAttribute("CombatLeft") or "") .. "s", Color3.fromHex("ff6b7a")
	elseif player:GetAttribute("SafeZone") then
		text, color = "ZONA SEGURA", Color3.fromHex("6bffb0")
	end
	pill.Visible = text ~= nil
	if text then
		pill.Text = text
		pill.TextColor3 = color :: Color3
		pillStroke.Color = color :: Color3
	end
end)

------------------------------------------------------------------ efeitos
local fxFolder = Instance.new("Folder")
fxFolder.Name = "StandFx"
fxFolder.Parent = workspace

local function popText(pos: Vector3, text: string, color: Color3, big: boolean)
	local a = Instance.new("Part")
	a.Anchored = true
	a.CanCollide = false
	a.CanQuery = false
	a.CanTouch = false
	a.Transparency = 1
	a.Size = Vector3.one
	a.CFrame = CFrame.new(pos + Vector3.new((math.random() - 0.5) * 3, 1 + math.random() * 2, (math.random() - 0.5) * 3))
	local bb = Instance.new("BillboardGui")
	bb.Size = UDim2.fromOffset(if big then 200 else 110, if big then 70 else 44)
	bb.AlwaysOnTop = true
	bb.LightInfluence = 0
	bb.MaxDistance = 120
	local t = Instance.new("TextLabel")
	t.BackgroundTransparency = 1
	t.Size = UDim2.fromScale(1, 1)
	t.Font = Enum.Font.LuckiestGuy
	t.TextScaled = true
	t.Text = text
	t.TextColor3 = color
	t.TextStrokeColor3 = Color3.fromHex("1a0f24")
	t.TextStrokeTransparency = 0
	t.Rotation = (math.random() - 0.5) * 30
	t.Parent = bb
	bb.Parent = a
	a.Parent = fxFolder
	TweenService:Create(bb, TweenInfo.new(0.5), { StudsOffset = Vector3.new(0, 1.5, 0) }):Play()
	TweenService:Create(t, TweenInfo.new(0.5), { TextTransparency = 1, TextStrokeTransparency = 1 }):Play()
	Debris:AddItem(a, 0.6)
end

local function ring(pos: Vector3, radius: number, color: Color3)
	local p = Instance.new("Part")
	p.Anchored = true
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	p.Shape = Enum.PartType.Cylinder
	p.Material = Enum.Material.Neon
	p.Color = color
	p.Transparency = 0.3
	p.Size = Vector3.new(0.3, 2, 2)
	p.CFrame = CFrame.new(pos - Vector3.new(0, 2.5, 0)) * CFrame.Angles(0, 0, math.rad(90))
	p.Parent = fxFolder
	TweenService:Create(p, TweenInfo.new(0.45, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), {
		Size = Vector3.new(0.3, radius * 2, radius * 2),
		Transparency = 1,
	}):Play()
	Debris:AddItem(p, 0.5)
end

local CRY: { [string]: string } = { wold = "MUDA", diamord = "DORA" }

local cc = Instance.new("ColorCorrectionEffect")
cc.Name = "TimeStopCC"
cc.Enabled = false
cc.Parent = Lighting

evFx.OnClientEvent:Connect(function(kind: string, d: any)
	local me = player.UserId
	if kind == "hit" then
		local heavy = d.kind ~= "barrage"
		local col = if d.blocked then Color3.fromHex("7fc8ff") else Color3.fromHex("ff7ac8")
		local text = if d.blocked then "DEFENDEU" else (if heavy then (CRY[d.stand] or "ORA") .. "!!" else (CRY[d.stand] or "ORA"))
		popText(d.pos, text, col, heavy)
		if heavy then
			sound(SND.heavy, d.pos, 0.7)
		else
			sound(SND.light[math.random(1, #SND.light)], d.pos, 0.45)
		end
		if d.victim == me or d.attacker == me then
			shake(if heavy then 0.018 else 0.005)
		end
	elseif kind == "swing" then
		if d.kind == "area" then
			ring(d.pos, d.radius, Color3.fromHex("ffd27a"))
			sound(SND.ground, d.pos, 0.7)
			if d.attacker == me then
				shake(0.02)
			end
		elseif d.kind == "melee" then
			sound(SND.whoosh, d.pos, 0.5)
		end
	elseif kind == "guardBreak" then
		popText(d.pos, "DEFESA QUEBRADA!", Color3.fromHex("ffb26b"), true)
		sound(SND.heavy, d.pos, 0.8)
		if d.victim == me then
			shake(0.02)
		end
	elseif kind == "timestop" then
		local _, _, root = charParts()
		local inside = root ~= nil and (root.Position - d.pos).Magnitude < d.radius
		if d.caster == me or inside then
			cc.Enabled = true
			cc.Saturation = 0
			cc.TintColor = Color3.new(1, 1, 1)
			-- flash invertido e depois tudo cinza
			TweenService:Create(cc, TweenInfo.new(0.25), { Saturation = -1, Contrast = 0.25, TintColor = Color3.fromHex("c9c2ff") }):Play()
			toast("時よ止まれ!  O tempo parou.", Color3.fromHex("c9c2ff"))
			sound(SND.ground, nil, 0.8)
			task.delay(d.dur, function()
				TweenService:Create(cc, TweenInfo.new(0.5), { Saturation = 0, Contrast = 0, TintColor = Color3.new(1, 1, 1) }):Play()
				task.delay(0.55, function()
					cc.Enabled = false
				end)
			end)
		end
	elseif kind == "repair" then
		ring(d.pos, d.radius, Color3.fromHex("ff9ad5"))
		if d.houses > 0 then
			popText(d.pos, "ドララ!", Color3.fromHex("ff9ad5"), true)
		end
	elseif kind == "heal" then
		ring(d.pos, d.radius, Color3.fromHex("6bffb0"))
	elseif kind == "summon" then
		local m = d.model
		if m and m.PrimaryPart then
			sound(SND.whoosh, m.PrimaryPart.Position, 0.4)
		end
	elseif kind == "arrowPicked" then
		toast("Você pegou uma Flecha! Segure ela e clique para usar.", Color3.fromHex("ffd27a"))
	elseif kind == "fruitPicked" then
		toast("Você pegou uma Rokakaca! Comer tira o seu stand.", Color3.fromHex("ffb3dc"))
	elseif kind == "notice" then
		toast(d.text)
	elseif kind == "levelUp" then
		toast("Subiu para o nível " .. d.level .. "!  Pontos: " .. d.points .. " (botão Status)", Color3.fromHex("ffd27a"))
		sound(SND.ground, nil, 0.4)
	end
end)

-- braços do stand socando enquanto ele ataca (só visual, em cada cliente)
local baseC0: { [Weld]: CFrame } = {}
RunService.RenderStepped:Connect(function()
	local f = workspace:FindFirstChild("Stands")
	if not f then
		return
	end
	for _, m in f:GetChildren() do
		local attacking = m:GetAttribute("Attacking") == true
		for _, armName in { "LeftArm", "RightArm" } do
			local arm = m:FindFirstChild(armName)
			local w = arm and arm:FindFirstChild("J") :: Weld?
			if w then
				local b = baseC0[w]
				if not b then
					b = w.C0
					baseC0[w] = b
				end
				if attacking then
					local z = -1.2 - math.random() * 1.6
					w.C0 = b * CFrame.new((math.random() - 0.5) * 0.6, 0.6 + (math.random() - 0.5) * 0.5, z) * CFrame.Angles(math.rad(90), 0, 0)
				elseif w.C0 ~= b then
					w.C0 = b
				end
			end
		end
	end
end)

-- desnorteado (defesa quebrada): câmera balança e a visão embaça um pouco
local dazeBlur = Instance.new("BlurEffect")
dazeBlur.Size = 0
dazeBlur.Enabled = false
dazeBlur.Parent = Lighting
RunService.RenderStepped:Connect(function()
	local dazed = player:GetAttribute("Dazed") == true
	if dazed then
		dazeBlur.Enabled = true
		dazeBlur.Size = 6
		local t = os.clock()
		local cam = workspace.CurrentCamera
		cam.CFrame *= CFrame.Angles(math.sin(t * 2.3) * 0.012, 0, math.sin(t * 1.7) * 0.03)
	elseif dazeBlur.Enabled then
		dazeBlur.Enabled = false
	end
end)
