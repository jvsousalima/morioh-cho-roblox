--!strict
-- Interações do mapa (estação, galeria, torre…), todas por tag do CollectionService + ProximityPrompt.
-- O servidor valida distância e faz cooldown; o cliente (InteractClient) mostra avisos, minigame e vistas.
--
-- Tags:
--   IxDoor        Part/Model: gira 90° na dobradiça (atributo Hinge = "L"/"R", Swing = graus). Fecha sozinha.
--   IxVending     máquina de bebida: solta uma lata pela saída (atributo Outlet = Vector3 local opcional).
--   IxTicket      máquina de bilhete: imprime um bilhete com destino.
--   IxGacha       gacha: solta uma cápsula com um item-homenagem.
--   IxClaw        máquina de pelúcia: 25% de chance.
--   IxArcade      fliperama: abre o minigame no cliente; recorde do servidor fica no atributo HighScore.
--   IxBinocular   binóculo: vista com zoom (cliente).
--   IxSecret      estante/quadro (Model): gira e revela passagem (atributos Pivot Vector3, Angle graus).
--   IxRead        papel/pôster: mostra texto (atributos Title, Text).
--   IxCollect     item escondido (atributo Id). Achados ficam por sessão.
--   IxLight       interruptor: liga/desliga luzes do Model em ObjectValue "Lights".
--   IxToast       genérico: atributos Action, Object, Lines ("a|b|c"), Menacing (bool) → aviso aleatório.
--   IxAnnounce    microfone: anúncio da estação para todos por perto.
--   IxPortal      gatilho invisível (Touched): leva para Target (Vector3) olhando para TargetYaw.
--   IxPose        faz pose: efeito ゴゴゴ no cliente.
local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Players = game:GetService("Players")
local TweenService = game:GetService("TweenService")
local Debris = game:GetService("Debris")

local remotes = Instance.new("Folder")
remotes.Name = "InteractRemotes"
local toast = Instance.new("RemoteEvent")
toast.Name = "Toast"
toast.Parent = remotes
local openUi = Instance.new("RemoteEvent")
openUi.Name = "OpenUi" -- (kind, part, data)
openUi.Parent = remotes
local arcadeScore = Instance.new("RemoteEvent")
arcadeScore.Name = "ArcadeScore"
arcadeScore.Parent = remotes
local collected = Instance.new("RemoteEvent")
collected.Name = "Collected" -- (id, foundCount, total)
collected.Parent = remotes
remotes.Parent = ReplicatedStorage

local MAX_DIST = 14
local lastUse: { [Player]: { [string]: number } } = {}
local found: { [Player]: { [string]: boolean } } = {}
local arcadeOpen: { [Player]: { part: BasePart, t: number } } = {}

Players.PlayerRemoving:Connect(function(p)
	lastUse[p] = nil
	found[p] = nil
	arcadeOpen[p] = nil
end)

local function partOf(inst: Instance): BasePart?
	if inst:IsA("BasePart") then
		return inst
	elseif inst:IsA("Model") then
		return inst.PrimaryPart or inst:FindFirstChildWhichIsA("BasePart", true)
	end
	return nil
end

local function near(plr: Player, part: BasePart): boolean
	local char = plr.Character
	local root = char and char:FindFirstChild("HumanoidRootPart")
	return root ~= nil and root:IsA("BasePart") and (root.Position - part.Position).Magnitude <= MAX_DIST + part.Size.Magnitude / 2
end

local function cooldown(plr: Player, key: string, secs: number): boolean
	local t = os.clock()
	local m = lastUse[plr]
	if not m then
		m = {}
		lastUse[plr] = m
	end
	if m[key] and t - m[key] < secs then
		return false
	end
	m[key] = t
	return true
end

local function pick<T>(list: { T }): T
	return list[math.random(1, #list)]
end

local function addPrompt(inst: Instance, action: string, object: string?, hold: number?): ProximityPrompt?
	local part = partOf(inst)
	if not part then
		return nil
	end
	local pp = Instance.new("ProximityPrompt")
	pp.ActionText = action
	pp.ObjectText = object or ""
	pp.HoldDuration = hold or 0
	pp.MaxActivationDistance = MAX_DIST
	pp.RequiresLineOfSight = false
	pp.Style = Enum.ProximityPromptStyle.Default
	pp.Parent = part
	return pp
end

-- pequena peça física que "sai" de uma máquina e some depois
local function popOut(from: BasePart, size: Vector3, color: Color3, shape: Enum.PartType?, lifetime: number?)
	local outlet = from:GetAttribute("Outlet")
	local pos = if typeof(outlet) == "Vector3"
		then from.CFrame:PointToWorldSpace(outlet)
		else from.CFrame:PointToWorldSpace(Vector3.new(0, -from.Size.Y / 2 + 1, -from.Size.Z / 2 - 0.6))
	local p = Instance.new("Part")
	p.Size = size
	p.Color = color
	p.Material = Enum.Material.SmoothPlastic
	if shape then
		p.Shape = shape
	end
	p.CFrame = CFrame.new(pos) * CFrame.Angles(0, math.random() * 6.28, 0)
	p.CanCollide = true
	p.Anchored = false
	p.Parent = workspace
	p.AssemblyLinearVelocity = from.CFrame.LookVector * 6 + Vector3.new(0, 4, 0)
	Debris:AddItem(p, lifetime or 10)
	return p
end

------------------------------------------------------------------ handlers
local DRINKS = {
	{ "Café Gelado Shinmori", Color3.fromRGB(120, 72, 40) },
	{ "Chá Verde Monte das Uvas", Color3.fromRGB(90, 160, 80) },
	{ "Refri de Uva Ultra", Color3.fromRGB(130, 60, 160) },
	{ "Leite com Estrela", Color3.fromRGB(240, 240, 250) },
	{ "Água do Porto", Color3.fromRGB(80, 160, 230) },
	{ "Energético ORA", Color3.fromRGB(240, 200, 40) },
}
local DESTINATIONS = { "Porto Shinmori", "Monte das Uvas", "Cabo Estrela", "Vila Sugimori", "Pedra do Anjo",
	"Estação Central (S-City)", "Túnel da Colina", "??? (bilhete sem destino)" }
local GACHA = {
	"Flecha dourada (réplica de plástico)", "Boné com estrela", "Chaveiro de tartaruga",
	"Pão estrela de borracha", "Mão de manequim (?!)", "Revista do Mangaká Rohen", "Dado de pedra da sorte",
	"Broche de coração", "Gato-planta de pelúcia", "Carta: Rei de Copas", "Chapéu de capitão",
}
local PLUSH = { Color3.fromRGB(255, 170, 200), Color3.fromRGB(150, 220, 255), Color3.fromRGB(255, 230, 120),
	Color3.fromRGB(170, 240, 170), Color3.fromRGB(220, 170, 255) }

local setup: { [string]: (Instance) -> () } = {}

setup.IxDoor = function(inst)
	local part = partOf(inst)
	if not part then
		return
	end
	local pp = addPrompt(inst, "Abrir", "Porta")
	if not pp then
		return
	end
	local closedPivot = if inst:IsA("Model") then inst:GetPivot() else (inst :: BasePart).CFrame
	local hinge = inst:GetAttribute("Hinge") == "R" and 1 or -1
	local swing = math.rad((inst:GetAttribute("Swing") :: number?) or 90)
	local size = if inst:IsA("Model") then (inst :: Model):GetExtentsSize() else part.Size
	local open = false
	local busy = false
	local function target(isOpen: boolean): CFrame
		if not isOpen then
			return closedPivot
		end
		local hingeCF = closedPivot * CFrame.new(hinge * size.X / 2, 0, 0)
		return hingeCF * CFrame.Angles(0, hinge * swing, 0) * hingeCF:ToObjectSpace(closedPivot)
	end
	local function setOpen(v: boolean)
		if busy or open == v then
			return
		end
		busy = true
		open = v
		pp.ActionText = if v then "Fechar" else "Abrir"
		local value = Instance.new("CFrameValue")
		value.Value = if inst:IsA("Model") then inst:GetPivot() else part.CFrame
		value.Changed:Connect(function(cf)
			if inst:IsA("Model") then
				inst:PivotTo(cf)
			else
				part.CFrame = cf
			end
		end)
		local tw = TweenService:Create(value, TweenInfo.new(0.45, Enum.EasingStyle.Quad), { Value = target(v) })
		tw:Play()
		tw.Completed:Wait()
		value:Destroy()
		busy = false
	end
	pp.Triggered:Connect(function(plr)
		if not near(plr, part) then
			return
		end
		setOpen(not open)
		if open then
			task.delay(7, function()
				setOpen(false)
			end)
		end
	end)
end

setup.IxVending = function(inst)
	local part = partOf(inst)
	local pp = addPrompt(inst, "Comprar bebida", "Máquina")
	if not part or not pp then
		return
	end
	pp.Triggered:Connect(function(plr)
		if not near(plr, part) or not cooldown(plr, "vend", 2) then
			return
		end
		local d = pick(DRINKS)
		popOut(part, Vector3.new(0.6, 1.0, 0.6), d[2], Enum.PartType.Cylinder, 12)
		toast:FireClient(plr, "🥤 " .. d[1], "Ka-chunk!")
	end)
end

setup.IxTicket = function(inst)
	local part = partOf(inst)
	local pp = addPrompt(inst, "Comprar bilhete", "Bilheteria automática")
	if not part or not pp then
		return
	end
	pp.Triggered:Connect(function(plr)
		if not near(plr, part) or not cooldown(plr, "ticket", 2) then
			return
		end
		popOut(part, Vector3.new(0.9, 0.05, 0.5), Color3.fromRGB(250, 235, 180), nil, 8)
		toast:FireClient(plr, "🎫 Bilhete: Shinmori → " .. pick(DESTINATIONS), "Guarde o bilhete até a catraca.")
	end)
end

setup.IxGacha = function(inst)
	local part = partOf(inst)
	local pp = addPrompt(inst, "Girar (100¥)", "Gacha")
	if not part or not pp then
		return
	end
	pp.Triggered:Connect(function(plr)
		if not near(plr, part) or not cooldown(plr, "gacha", 3) then
			return
		end
		popOut(part, Vector3.new(0.9, 0.9, 0.9), pick(PLUSH), Enum.PartType.Ball, 10)
		toast:FireClient(plr, "🔮 Cápsula: " .. pick(GACHA), "Gira-gira… pop!")
	end)
end

setup.IxClaw = function(inst)
	local part = partOf(inst)
	local pp = addPrompt(inst, "Jogar", "Máquina de pelúcia", 0.6)
	if not part or not pp then
		return
	end
	pp.Triggered:Connect(function(plr)
		if not near(plr, part) or not cooldown(plr, "claw", 3) then
			return
		end
		if math.random() < 0.25 then
			popOut(part, Vector3.new(1.2, 1.2, 1.2), pick(PLUSH), Enum.PartType.Ball, 15)
			toast:FireClient(plr, "🧸 Você pegou uma pelúcia!", "Yare yare… que sorte.")
		else
			toast:FireClient(plr, "A garra escorregou…", "Tenta de novo!")
		end
	end)
end

setup.IxArcade = function(inst)
	local part = partOf(inst)
	local pp = addPrompt(inst, "Jogar", (inst:GetAttribute("Game") :: string?) or "RUSH! Fliperama")
	if not part or not pp then
		return
	end
	if part:GetAttribute("HighScore") == nil then
		part:SetAttribute("HighScore", 0)
		part:SetAttribute("HighName", "---")
	end
	local label = inst:FindFirstChild("HighLabel", true)
	local function refresh()
		if label and label:IsA("TextLabel") then
			label.Text = "RECORDE\n" .. tostring(part:GetAttribute("HighScore")) .. "  " .. tostring(part:GetAttribute("HighName"))
		end
	end
	refresh()
	part:GetAttributeChangedSignal("HighScore"):Connect(refresh)
	pp.Triggered:Connect(function(plr)
		if not near(plr, part) or not cooldown(plr, "arcade", 1) then
			return
		end
		arcadeOpen[plr] = { part = part, t = os.clock() }
		openUi:FireClient(plr, "Arcade", part)
	end)
end

arcadeScore.OnServerEvent:Connect(function(plr, score)
	local s = arcadeOpen[plr]
	arcadeOpen[plr] = nil
	if not s or typeof(score) ~= "number" or score ~= score then
		return
	end
	-- a rodada dura 6 s; mais de ~16 toques/s é impossível
	local elapsed = os.clock() - s.t
	if elapsed < 5 or elapsed > 60 then
		return
	end
	local clamped = math.clamp(math.floor(score), 0, 100)
	if clamped > (s.part:GetAttribute("HighScore") :: number? or 0) then
		s.part:SetAttribute("HighScore", clamped)
		s.part:SetAttribute("HighName", plr.DisplayName)
		toast:FireClient(plr, "🏆 Novo recorde: " .. clamped, "Seu nome está na máquina!")
	end
end)

setup.IxBinocular = function(inst)
	local part = partOf(inst)
	local pp = addPrompt(inst, "Olhar", "Binóculo")
	if not part or not pp then
		return
	end
	pp.Triggered:Connect(function(plr)
		if near(plr, part) then
			openUi:FireClient(plr, "Binocular", part)
		end
	end)
end

setup.IxSecret = function(inst)
	if not inst:IsA("Model") then
		return
	end
	local part = partOf(inst)
	local pp = addPrompt(inst, (inst:GetAttribute("Action") :: string?) or "Examinar", (inst:GetAttribute("Object") :: string?) or "")
	if not part or not pp then
		return
	end
	local closed = inst:GetPivot()
	local pivotAttr = inst:GetAttribute("Pivot")
	local pivot = if typeof(pivotAttr) == "Vector3" then closed:PointToWorldSpace(pivotAttr) else closed.Position
	local angle = math.rad((inst:GetAttribute("Angle") :: number?) or 80)
	local busy = false
	pp.Triggered:Connect(function(plr)
		if busy or not near(plr, part) then
			return
		end
		busy = true
		pp.Enabled = false
		for _, p in Players:GetPlayers() do
			if near(p, part) then
				openUi:FireClient(p, "Menacing", part)
			end
		end
		local rot = CFrame.new(pivot) * CFrame.Angles(0, angle, 0) * CFrame.new(-pivot)
		local value = Instance.new("CFrameValue")
		value.Value = closed
		value.Changed:Connect(function(cf)
			inst:PivotTo(cf)
		end)
		local tw = TweenService:Create(value, TweenInfo.new(1.6, Enum.EasingStyle.Sine), { Value = rot * closed })
		tw:Play()
		tw.Completed:Wait()
		task.wait(14)
		local tw2 = TweenService:Create(value, TweenInfo.new(1.6, Enum.EasingStyle.Sine), { Value = closed })
		tw2:Play()
		tw2.Completed:Wait()
		value:Destroy()
		pp.Enabled = true
		busy = false
	end)
end

setup.IxRead = function(inst)
	local part = partOf(inst)
	local pp = addPrompt(inst, "Ler", (inst:GetAttribute("Title") :: string?) or "")
	if not part or not pp then
		return
	end
	pp.Triggered:Connect(function(plr)
		if near(plr, part) then
			openUi:FireClient(plr, "Read", part)
		end
	end)
end

local TOTAL_COLLECT = 0
local COLLECT_IDS: { string } = {}

-- painel de ADM de testes (AdminDev, só no Studio): "coletar todos os itens"
task.spawn(function()
	local b = game:GetService("ServerStorage"):WaitForChild("AdminCollectAll", 30)
	if not (b and b:IsA("BindableEvent")) then
		return
	end
	b.Event:Connect(function(plr: Player)
		local f = found[plr]
		if not f then
			f = {}
			found[plr] = f
		end
		local n = 0
		for _ in f do
			n += 1
		end
		-- um aviso por item novo, com a contagem subindo (a mensagem final aparece só uma vez)
		for _, id in COLLECT_IDS do
			if not f[id] then
				f[id] = true
				n += 1
				collected:FireClient(plr, id, n, TOTAL_COLLECT)
			end
		end
	end)
end)

setup.IxCollect = function(inst)
	local part = partOf(inst)
	local id = inst:GetAttribute("Id")
	if not part or typeof(id) ~= "string" then
		return
	end
	TOTAL_COLLECT += 1
	table.insert(COLLECT_IDS, id)
	local pp = addPrompt(inst, "Pegar", (inst:GetAttribute("Title") :: string?) or "???")
	if not pp then
		return
	end
	pp.Triggered:Connect(function(plr)
		if not near(plr, part) then
			return
		end
		local f = found[plr]
		if not f then
			f = {}
			found[plr] = f
		end
		if f[id] then
			return
		end
		f[id] = true
		local n = 0
		for _ in f do
			n += 1
		end
		collected:FireClient(plr, id, n, TOTAL_COLLECT)
	end)
end

setup.IxLight = function(inst)
	local part = partOf(inst)
	local pp = addPrompt(inst, "Interruptor", "Luz")
	local target = inst:FindFirstChild("Lights")
	if not part or not pp or not (target and target:IsA("ObjectValue")) then
		return
	end
	pp.Triggered:Connect(function(plr)
		if not near(plr, part) or not cooldown(plr, "light", 0.4) then
			return
		end
		local root = target.Value
		if not root then
			return
		end
		for _, d in root:GetDescendants() do
			if d:IsA("Light") then
				d.Enabled = not d.Enabled
			end
		end
	end)
end

local ANNOUNCE = {
	"ピンポンパンポン♪ O trem para Porto Shinmori chega na plataforma 1. Afaste-se da faixa amarela.",
	"ピンポンパンポン♪ Achado e perdido: um boné com estrela. Procure o guichê.",
	"ピンポンパンポン♪ Pedimos que não façam poses dramáticas nas escadas. Obrigado.",
	"ピンポンパンポン♪ …alguém deixou um saco de papel no armário 13. Por favor, NÃO abram.",
	"ピンポンパンポン♪ Bem-vindos a Shinmori-Cho, uma cidade tranquila. Muito tranquila.",
}

setup.IxToast = function(inst)
	local part = partOf(inst)
	local pp = addPrompt(inst, (inst:GetAttribute("Action") :: string?) or "Olhar", (inst:GetAttribute("Object") :: string?) or "")
	if not part or not pp then
		return
	end
	local raw = inst:GetAttribute("Lines")
	local lines = if typeof(raw) == "string" then string.split(raw, "|") else { "…" }
	local menacing = inst:GetAttribute("Menacing") == true
	pp.Triggered:Connect(function(plr)
		if not near(plr, part) or not cooldown(plr, "toast" .. inst:GetFullName(), 1.5) then
			return
		end
		toast:FireClient(plr, pick(lines), (inst:GetAttribute("Object") :: string?) or "")
		if menacing then
			openUi:FireClient(plr, "Menacing", part)
		end
	end)
end

setup.IxAnnounce = function(inst)
	local part = partOf(inst)
	local pp = addPrompt(inst, (inst:GetAttribute("Action") :: string?) or "Anunciar", "Microfone")
	if not part or not pp then
		return
	end
	pp.Triggered:Connect(function(plr)
		if not near(plr, part) or not cooldown(plr, "announce", 8) then
			return
		end
		local line = pick(ANNOUNCE)
		for _, p in Players:GetPlayers() do
			local root = p.Character and p.Character:FindFirstChild("HumanoidRootPart")
			if root and root:IsA("BasePart") and (root.Position - part.Position).Magnitude < 260 then
				toast:FireClient(p, "📢 " .. line, "Anúncio por " .. plr.DisplayName)
			end
		end
	end)
end

setup.IxPose = function(inst)
	local part = partOf(inst)
	local pp = addPrompt(inst, (inst:GetAttribute("Action") :: string?) or "Fazer pose", (inst:GetAttribute("Object") :: string?) or "")
	if not part or not pp then
		return
	end
	local POSES = { "Pose perfeita! ゴゴゴゴ", "Que estilo… DORA!", "Pose impecável. Até o gato-planta aprovaria.", "Yare yare… que pose." }
	pp.Triggered:Connect(function(plr)
		if not near(plr, part) or not cooldown(plr, "pose", 2) then
			return
		end
		openUi:FireClient(plr, "Menacing", part)
		toast:FireClient(plr, "✨ " .. pick(POSES), "ポーズ!")
	end)
end

local portalCd: { [Player]: number } = {}
Players.PlayerRemoving:Connect(function(p)
	portalCd[p] = nil
end)
setup.IxPortal = function(inst)
	if not inst:IsA("BasePart") then
		return
	end
	local target = inst:GetAttribute("Target")
	if typeof(target) ~= "Vector3" then
		return
	end
	local yaw = math.rad((inst:GetAttribute("TargetYaw") :: number?) or 0)
	inst.Touched:Connect(function(hit)
		local char = hit.Parent
		local plr = char and Players:GetPlayerFromCharacter(char)
		if not plr or not char then
			return
		end
		local t = os.clock()
		if portalCd[plr] and t - portalCd[plr] < 3 then
			return
		end
		portalCd[plr] = t
		openUi:FireClient(plr, "Menacing", inst)
		task.wait(0.25)
		if char.Parent then
			(char :: Model):PivotTo(CFrame.new(target) * CFrame.Angles(0, yaw, 0))
		end
	end)
end

for tag, fn in setup do
	for _, inst in CollectionService:GetTagged(tag) do
		task.spawn(fn, inst)
	end
	CollectionService:GetInstanceAddedSignal(tag):Connect(fn)
end
