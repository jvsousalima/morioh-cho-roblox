--!strict
-- Painel de ADM SÓ PARA TESTES (cliente). Só existe dentro do Studio e só para o dono.
-- Abrir/fechar: /adm (ou /admin) no chat, ou a tecla F2.
-- Voar: WASD + câmera (olhar para cima sobe), Espaço sobe, Ctrl/Q desce, Shift acelera.
-- Teleporte por clique: ligue no painel e use Ctrl + clique.
local RunService = game:GetService("RunService")
if not RunService:IsStudio() then
	return
end

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")
local TextChatService = game:GetService("TextChatService")

local player = Players.LocalPlayer
local remote = ReplicatedStorage:WaitForChild("AdminDev", 20) :: RemoteFunction?
if not remote then
	return
end
-- espera o servidor marcar o dono
local t0 = os.clock()
while not player:GetAttribute("DevAdmin") and os.clock() - t0 < 10 do
	task.wait(0.2)
end
if not player:GetAttribute("DevAdmin") then
	return
end
local rf = remote :: RemoteFunction


------------------------------------------------------------------ estado
local state = {
	fly = false,
	noclip = false,
	clickTp = false,
	god = false,
	walk = 16,
	jump = 50,
	flySpeed = 80,
}

local function humanoid(): Humanoid?
	local c = player.Character
	return c and c:FindFirstChildOfClass("Humanoid")
end
local function rootPart(): BasePart?
	local c = player.Character
	local r = c and c:FindFirstChild("HumanoidRootPart")
	return if r and r:IsA("BasePart") then r else nil
end

------------------------------------------------------------------ voo
local flyAtt: Attachment? = nil
local flyVel: LinearVelocity? = nil
local flyAlign: AlignOrientation? = nil

local function stopFly()
	if flyVel then
		flyVel:Destroy()
	end
	if flyAlign then
		flyAlign:Destroy()
	end
	if flyAtt then
		flyAtt:Destroy()
	end
	flyVel, flyAlign, flyAtt = nil, nil, nil
	local hum = humanoid()
	if hum then
		hum.PlatformStand = false
		hum:ChangeState(Enum.HumanoidStateType.Freefall)
	end
end

local function startFly()
	local root = rootPart()
	local hum = humanoid()
	if not root or not hum then
		return
	end
	stopFly()
	local att = Instance.new("Attachment")
	att.Name = "AdminFlyAtt"
	att.Parent = root
	local lv = Instance.new("LinearVelocity")
	lv.Attachment0 = att
	lv.MaxForce = math.huge
	lv.RelativeTo = Enum.ActuatorRelativeTo.World
	lv.VectorVelocity = Vector3.zero
	lv.Parent = root
	local ao = Instance.new("AlignOrientation")
	ao.Mode = Enum.OrientationAlignmentMode.OneAttachment
	ao.Attachment0 = att
	ao.RigidityEnabled = true
	ao.CFrame = root.CFrame.Rotation
	ao.Parent = root
	flyAtt, flyVel, flyAlign = att, lv, ao
	hum.PlatformStand = true
end

RunService.RenderStepped:Connect(function()
	if not state.fly or not flyVel or not flyAlign then
		return
	end
	local cam = workspace.CurrentCamera
	local cf = cam.CFrame
	-- direção pedida pelo jogador (teclado, controle ou analógico do celular), relativa à câmera
	local fwd, side = 0, 0
	local hum = humanoid()
	local md = if hum then hum.MoveDirection else Vector3.zero
	if md.Magnitude > 0.05 then
		local flatLook = Vector3.new(cf.LookVector.X, 0, cf.LookVector.Z)
		local flatRight = Vector3.new(cf.RightVector.X, 0, cf.RightVector.Z)
		if flatLook.Magnitude > 0.01 then
			fwd = md:Dot(flatLook.Unit)
		end
		if flatRight.Magnitude > 0.01 then
			side = md:Dot(flatRight.Unit)
		end
	elseif not UserInputService:GetFocusedTextBox() then
		if UserInputService:IsKeyDown(Enum.KeyCode.W) then
			fwd += 1
		end
		if UserInputService:IsKeyDown(Enum.KeyCode.S) then
			fwd -= 1
		end
		if UserInputService:IsKeyDown(Enum.KeyCode.D) then
			side += 1
		end
		if UserInputService:IsKeyDown(Enum.KeyCode.A) then
			side -= 1
		end
	end
	-- olhar para cima e andar para frente faz subir
	local dir = cf.LookVector * fwd + cf.RightVector * side
	local up = 0
	local typing = UserInputService:GetFocusedTextBox() ~= nil
	if typing then
		-- digitando no chat: não mexe
	elseif UserInputService:IsKeyDown(Enum.KeyCode.Space) then
		up += 1
	end
	if not typing and (UserInputService:IsKeyDown(Enum.KeyCode.LeftControl) or UserInputService:IsKeyDown(Enum.KeyCode.Q)) then
		up -= 1
	end
	dir += Vector3.new(0, up, 0)
	local speed = state.flySpeed * (if UserInputService:IsKeyDown(Enum.KeyCode.LeftShift) then 2.5 else 1)
	flyVel.VectorVelocity = if dir.Magnitude > 0.01 then dir.Unit * speed else Vector3.zero
	local look = cam.CFrame.LookVector
	local flat = Vector3.new(look.X, 0, look.Z)
	if flat.Magnitude > 0.01 then
		flyAlign.CFrame = CFrame.lookAt(Vector3.zero, flat)
	end
end)

------------------------------------------------------------------ noclip / velocidade
local savedCollide: { [BasePart]: boolean } = {}
RunService.Stepped:Connect(function()
	local c = player.Character
	if not c then
		return
	end
	if state.noclip then
		for _, p in c:GetDescendants() do
			if p:IsA("BasePart") and p.CanCollide then
				if savedCollide[p] == nil then
					savedCollide[p] = true
				end
				p.CanCollide = false
			end
		end
	end
	local hum = c:FindFirstChildOfClass("Humanoid")
	if hum then
		-- com velocidade padrão quem manda é o combate (defesa/atordoado deixam mais lento)
		if state.walk ~= 16 and hum.WalkSpeed ~= state.walk then
			hum.WalkSpeed = state.walk
		end
		hum.UseJumpPower = true
		if hum.JumpPower ~= state.jump then
			hum.JumpPower = state.jump
		end
	end
end)

local function setNoclip(on: boolean)
	state.noclip = on
	if not on then
		for p in savedCollide do
			if p.Parent then
				p.CanCollide = true
			end
		end
		table.clear(savedCollide)
	end
end

player.CharacterAdded:Connect(function()
	table.clear(savedCollide)
	flyVel, flyAlign, flyAtt = nil, nil, nil
	if state.fly then
		task.wait(0.5)
		startFly()
	end
	if state.god then
		rf:InvokeServer("god", true)
	end
end)

------------------------------------------------------------------ teleporte por clique
UserInputService.InputBegan:Connect(function(input, processed)
	if processed or not state.clickTp then
		return
	end
	if input.UserInputType == Enum.UserInputType.MouseButton1 and UserInputService:IsKeyDown(Enum.KeyCode.LeftControl) then
		local cam = workspace.CurrentCamera
		local m = UserInputService:GetMouseLocation()
		local ray = cam:ViewportPointToRay(m.X, m.Y)
		local params = RaycastParams.new()
		params.FilterType = Enum.RaycastFilterType.Exclude
		params.FilterDescendantsInstances = { player.Character :: Instance }
		local hit = workspace:Raycast(ray.Origin, ray.Direction * 3000, params)
		local c = player.Character
		if hit and c then
			c:PivotTo(CFrame.new(hit.Position + Vector3.new(0, 4, 0)) * c:GetPivot().Rotation)
		end
	end
end)

------------------------------------------------------------------ interface
local INK = Color3.fromRGB(24, 22, 32)
local PANEL = Color3.fromRGB(36, 33, 48)
local BTN = Color3.fromRGB(58, 54, 78)
local ON = Color3.fromRGB(120, 70, 200)
local GOLD = Color3.fromRGB(255, 214, 90)

local gui = Instance.new("ScreenGui")
gui.Name = "AdminDevPanel"
gui.ResetOnSpawn = false
gui.DisplayOrder = 50
gui.Enabled = false
gui.Parent = player:WaitForChild("PlayerGui")

local frame = Instance.new("Frame")
frame.Size = UDim2.fromOffset(340, 440)
frame.Position = UDim2.new(1, -360, 0.5, -220)
frame.BackgroundColor3 = PANEL
frame.Active = true
frame.Parent = gui
Instance.new("UICorner", frame).CornerRadius = UDim.new(0, 10)
local stroke = Instance.new("UIStroke")
stroke.Color = ON
stroke.Thickness = 2
stroke.Parent = frame

local function text(parent: Instance, t: string, size: number, color: Color3?): TextLabel
	local l = Instance.new("TextLabel")
	l.BackgroundTransparency = 1
	l.Text = t
	l.TextSize = size
	l.Font = Enum.Font.GothamBold
	l.TextColor3 = color or Color3.new(1, 1, 1)
	l.TextXAlignment = Enum.TextXAlignment.Left
	l.Parent = parent
	return l
end

local title = text(frame, "ADM  (só teste, só no Studio)", 16, GOLD)
title.Size = UDim2.new(1, -50, 0, 34)
title.Position = UDim2.fromOffset(12, 2)

local close = Instance.new("TextButton")
close.Size = UDim2.fromOffset(28, 28)
close.Position = UDim2.new(1, -36, 0, 4)
close.BackgroundColor3 = Color3.fromRGB(170, 60, 70)
close.Text = "X"
close.Font = Enum.Font.GothamBlack
close.TextSize = 14
close.TextColor3 = Color3.new(1, 1, 1)
close.Parent = frame
Instance.new("UICorner", close).CornerRadius = UDim.new(0, 6)
close.MouseButton1Click:Connect(function()
	gui.Enabled = false
end)

-- arrastar pela barra de título
do
	local dragging = false
	local start: Vector2, startPos: UDim2 = Vector2.zero, frame.Position
	title.Active = true
	title.InputBegan:Connect(function(i)
		if i.UserInputType == Enum.UserInputType.MouseButton1 or i.UserInputType == Enum.UserInputType.Touch then
			dragging = true
			start = Vector2.new(i.Position.X, i.Position.Y)
			startPos = frame.Position
		end
	end)
	UserInputService.InputChanged:Connect(function(i)
		if dragging and (i.UserInputType == Enum.UserInputType.MouseMovement or i.UserInputType == Enum.UserInputType.Touch) then
			local d = Vector2.new(i.Position.X, i.Position.Y) - start
			frame.Position = UDim2.new(startPos.X.Scale, startPos.X.Offset + d.X, startPos.Y.Scale, startPos.Y.Offset + d.Y)
		end
	end)
	UserInputService.InputEnded:Connect(function(i)
		if i.UserInputType == Enum.UserInputType.MouseButton1 or i.UserInputType == Enum.UserInputType.Touch then
			dragging = false
		end
	end)
end

-- abas
local tabBar = Instance.new("Frame")
tabBar.BackgroundTransparency = 1
tabBar.Size = UDim2.new(1, -20, 0, 30)
tabBar.Position = UDim2.fromOffset(10, 38)
tabBar.Parent = frame
local tl = Instance.new("UIListLayout")
tl.FillDirection = Enum.FillDirection.Horizontal
tl.Padding = UDim.new(0, 6)
tl.Parent = tabBar

local pages: { [string]: ScrollingFrame } = {}
local tabButtons: { [string]: TextButton } = {}
local function showTab(name: string)
	for n, p in pages do
		p.Visible = n == name
		tabButtons[n].BackgroundColor3 = if n == name then ON else BTN
	end
end

local function makePage(name: string): ScrollingFrame
	local b = Instance.new("TextButton")
	b.Size = UDim2.fromOffset(74, 28)
	b.BackgroundColor3 = BTN
	b.Text = name
	b.Font = Enum.Font.GothamBold
	b.TextSize = 13
	b.TextColor3 = Color3.new(1, 1, 1)
	b.Parent = tabBar
	Instance.new("UICorner", b).CornerRadius = UDim.new(0, 6)
	local page = Instance.new("ScrollingFrame")
	page.Size = UDim2.new(1, -20, 1, -82)
	page.Position = UDim2.fromOffset(10, 74)
	page.BackgroundColor3 = INK
	page.BorderSizePixel = 0
	page.ScrollBarThickness = 6
	page.AutomaticCanvasSize = Enum.AutomaticSize.Y
	page.CanvasSize = UDim2.new()
	page.Visible = false
	page.Parent = frame
	Instance.new("UICorner", page).CornerRadius = UDim.new(0, 8)
	local pad = Instance.new("UIPadding")
	pad.PaddingTop = UDim.new(0, 8)
	pad.PaddingLeft = UDim.new(0, 8)
	pad.PaddingRight = UDim.new(0, 12)
	pad.PaddingBottom = UDim.new(0, 8)
	pad.Parent = page
	local l = Instance.new("UIListLayout")
	l.Padding = UDim.new(0, 6)
	l.SortOrder = Enum.SortOrder.LayoutOrder
	l.Parent = page
	pages[name] = page
	tabButtons[name] = b
	b.MouseButton1Click:Connect(function()
		showTab(name)
	end)
	return page
end

local order = 0
local function button(page: Instance, label: string, cb: () -> ()): TextButton
	order += 1
	local b = Instance.new("TextButton")
	b.LayoutOrder = order
	b.Size = UDim2.new(1, 0, 0, 30)
	b.BackgroundColor3 = BTN
	b.Text = label
	b.Font = Enum.Font.GothamMedium
	b.TextSize = 14
	b.TextColor3 = Color3.new(1, 1, 1)
	b.TextXAlignment = Enum.TextXAlignment.Left
	b.Parent = page
	Instance.new("UICorner", b).CornerRadius = UDim.new(0, 6)
	local p = Instance.new("UIPadding")
	p.PaddingLeft = UDim.new(0, 10)
	p.Parent = b
	b.MouseButton1Click:Connect(cb)
	return b
end

local function header(page: Instance, t: string)
	order += 1
	local l = text(page, t, 13, GOLD)
	l.LayoutOrder = order
	l.Size = UDim2.new(1, 0, 0, 20)
end

local function toggle(page: Instance, label: string, get: () -> boolean, set: (boolean) -> ())
	local b: TextButton
	local function refresh()
		b.Text = (if get() then "● " else "○ ") .. label
		b.BackgroundColor3 = if get() then ON else BTN
	end
	b = button(page, label, function()
		set(not get())
		refresh()
	end)
	refresh()
end

local function stepper(page: Instance, label: string, get: () -> number, set: (number) -> (), step: number, min: number, max: number)
	order += 1
	local row = Instance.new("Frame")
	row.LayoutOrder = order
	row.Size = UDim2.new(1, 0, 0, 30)
	row.BackgroundColor3 = BTN
	row.Parent = page
	Instance.new("UICorner", row).CornerRadius = UDim.new(0, 6)
	local l = text(row, "", 14)
	l.Size = UDim2.new(1, -90, 1, 0)
	l.Position = UDim2.fromOffset(10, 0)
	local function refresh()
		l.Text = label .. ": " .. tostring(get())
	end
	for i, s in { -1, 1 } do
		local b = Instance.new("TextButton")
		b.Size = UDim2.fromOffset(36, 24)
		b.Position = UDim2.new(1, if i == 1 then -80 else -40, 0, 3)
		b.BackgroundColor3 = ON
		b.Text = if s < 0 then "−" else "+"
		b.Font = Enum.Font.GothamBlack
		b.TextSize = 16
		b.TextColor3 = Color3.new(1, 1, 1)
		b.Parent = row
		Instance.new("UICorner", b).CornerRadius = UDim.new(0, 5)
		b.MouseButton1Click:Connect(function()
			set(math.clamp(get() + s * step, min, max))
			refresh()
		end)
	end
	refresh()
end

------------------------------------------------------------------ aba Mover
local pMove = makePage("Mover")
header(pMove, "Movimento")
toggle(pMove, "Voar (Espaço sobe, Ctrl/Q desce, Shift rápido)", function()
	return state.fly
end, function(v)
	state.fly = v
	if v then
		startFly()
	else
		stopFly()
	end
end)
stepper(pMove, "Velocidade do voo", function()
	return state.flySpeed
end, function(v)
	state.flySpeed = v
end, 20, 20, 600)
toggle(pMove, "Atravessar paredes (noclip)", function()
	return state.noclip
end, setNoclip)
stepper(pMove, "Velocidade andando", function()
	return state.walk
end, function(v)
	state.walk = v
end, 8, 8, 300)
stepper(pMove, "Força do pulo", function()
	return state.jump
end, function(v)
	state.jump = v
end, 10, 20, 400)
button(pMove, "Voltar ao normal (16 / 50)", function()
	state.walk, state.jump = 16, 50
	showTab("Mover")
	-- recria a aba para atualizar os números
	for _, c in pMove:GetChildren() do
		if c:IsA("Frame") then
			local l = c:FindFirstChildOfClass("TextLabel")
			if l and string.find(l.Text, "andando") then
				l.Text = "Velocidade andando: 16"
			elseif l and string.find(l.Text, "pulo") then
				l.Text = "Força do pulo: 50"
			end
		end
	end
end)
toggle(pMove, "Teleporte com Ctrl + clique", function()
	return state.clickTp
end, function(v)
	state.clickTp = v
end)

------------------------------------------------------------------ aba Lugares
local pPlaces = makePage("Lugares")
local placesLoaded = false
local function loadPlaces()
	if placesLoaded then
		return
	end
	placesLoaded = true
	local ok, list = pcall(function()
		return rf:InvokeServer("places")
	end)
	if not ok or type(list) ~= "table" then
		header(pPlaces, "Não consegui carregar os lugares")
		return
	end
	local lastCat = ""
	for _, p in list do
		if p.cat ~= lastCat then
			lastCat = p.cat
			header(pPlaces, p.cat)
		end
		button(pPlaces, "> " .. p.name, function()
			if state.fly then
				stopFly()
			end
			rf:InvokeServer("tp", p.i)
			if state.fly then
				task.wait(0.3)
				startFly()
			end
		end)
	end
end

------------------------------------------------------------------ aba Itens
local pItems = makePage("Itens")
local itemsLoaded = false
local function loadItems()
	if itemsLoaded then
		return
	end
	itemsLoaded = true
	header(pItems, "Ações")
	button(pItems, "Pegar todos os fragmentos/itens", function()
		rf:InvokeServer("collectall")
	end)
	local ok, list = pcall(function()
		return rf:InvokeServer("items")
	end)
	if not ok or type(list) ~= "table" then
		header(pItems, "Não consegui carregar os itens")
		return
	end
	local lastCat = ""
	for _, it in list do
		if it.cat ~= lastCat then
			lastCat = it.cat
			header(pItems, it.cat .. " (ir até)")
		end
		button(pItems, "> " .. it.title, function()
			rf:InvokeServer("tpitem", it.id)
		end)
	end
end

------------------------------------------------------------------ aba Mundo
local pWorld = makePage("Mundo")
header(pWorld, "Hora do dia")
for _, h in { { "Manhã (7h)", 7 }, { "Meio-dia", 12 }, { "Pôr do sol (18h)", 18 }, { "Noite (22h)", 22 } } do
	button(pWorld, h[1], function()
		rf:InvokeServer("time", h[2])
	end)
end
button(pWorld, "Ciclo normal (20 min)", function()
	rf:InvokeServer("time", nil)
end)
header(pWorld, "Personagem")
toggle(pWorld, "Imortal", function()
	return state.god
end, function(v)
	state.god = v
	rf:InvokeServer("god", v)
end)
button(pWorld, "Curar", function()
	rf:InvokeServer("heal")
end)
button(pWorld, "Renascer", function()
	rf:InvokeServer("respawn")
end)
header(pWorld, "Progresso (teste)")
toggle(pWorld, "Zerou o jogo (libera túmulos)", function()
	return Players.LocalPlayer:GetAttribute("ZerouJogo") == true
end, function(v)
	rf:InvokeServer("finished", v)
end)
header(pWorld, "Destruição (teste)")
button(pWorld, "Pegar Soco do Stand (clique = ORA, F = forte, G = área)", function()
	rf:InvokeServer("standpunch")
end)
button(pWorld, "Reconstruir casas agora", function()
	rf:InvokeServer("regen")
end)

pages.Mover.Visible = true
tabButtons.Mover.BackgroundColor3 = ON
tabButtons.Lugares.MouseButton1Click:Connect(loadPlaces)
tabButtons.Itens.MouseButton1Click:Connect(loadItems)

------------------------------------------------------------------ abrir: /adm no chat ou F2
local function togglePanel()
	gui.Enabled = not gui.Enabled
end

if TextChatService.ChatVersion == Enum.ChatVersion.TextChatService then
	local cmd = Instance.new("TextChatCommand")
	cmd.Name = "AdminDevCommand"
	cmd.PrimaryAlias = "/adm"
	cmd.SecondaryAlias = "/admin"
	cmd.Parent = TextChatService
	cmd.Triggered:Connect(togglePanel)
else
	player.Chatted:Connect(function(msg)
		local m = string.lower(msg)
		if m == "/adm" or m == "/admin" then
			togglePanel()
		end
	end)
end

UserInputService.InputBegan:Connect(function(input, processed)
	if not processed and input.KeyCode == Enum.KeyCode.F2 then
		togglePanel()
	end
end)
