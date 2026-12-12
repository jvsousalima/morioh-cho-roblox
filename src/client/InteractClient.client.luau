--!strict
-- Lado do cliente das interações (ver Interactables.server.luau):
-- avisos (toast), minigame do fliperama "RUSH!", binóculo, leitura de papéis,
-- efeito "ameaçador" (ゴゴゴ + vinheta) e contador de itens escondidos.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")
local RunService = game:GetService("RunService")
local CollectionService = game:GetService("CollectionService")

local player = Players.LocalPlayer
local remotes = ReplicatedStorage:WaitForChild("InteractRemotes")
local toastEv = remotes:WaitForChild("Toast") :: RemoteEvent
local openUi = remotes:WaitForChild("OpenUi") :: RemoteEvent
local arcadeScore = remotes:WaitForChild("ArcadeScore") :: RemoteEvent
local collectedEv = remotes:WaitForChild("Collected") :: RemoteEvent

local INK = Color3.fromRGB(30, 26, 36)
local CREAM = Color3.fromRGB(255, 248, 232)
local PURPLE = Color3.fromRGB(190, 90, 255)

local gui = Instance.new("ScreenGui")
gui.Name = "InteractGui"
gui.ResetOnSpawn = false
gui.IgnoreGuiInset = true
gui.DisplayOrder = 5
gui.Parent = player:WaitForChild("PlayerGui")

local function corner(p: GuiObject, r: number)
	local c = Instance.new("UICorner")
	c.CornerRadius = UDim.new(0, r)
	c.Parent = p
end
local function stroke(p: GuiObject, t: number, col: Color3?)
	local s = Instance.new("UIStroke")
	s.Thickness = t
	s.Color = col or INK
	s.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	s.Parent = p
end
local function label(parent: Instance, text: string, size: number, color: Color3?, font: Enum.Font?): TextLabel
	local l = Instance.new("TextLabel")
	l.BackgroundTransparency = 1
	l.Text = text
	l.TextSize = size
	l.TextColor3 = color or INK
	l.Font = font or Enum.Font.GothamBold
	l.TextWrapped = true
	l.Size = UDim2.fromScale(1, 1)
	l.Parent = parent
	return l
end

------------------------------------------------------------------ toast
local toastHolder = Instance.new("Frame")
toastHolder.BackgroundTransparency = 1
toastHolder.AnchorPoint = Vector2.new(0.5, 0)
toastHolder.Position = UDim2.new(0.5, 0, 0, 70)
toastHolder.Size = UDim2.fromOffset(420, 300)
toastHolder.Parent = gui
local list = Instance.new("UIListLayout")
list.Padding = UDim.new(0, 6)
list.HorizontalAlignment = Enum.HorizontalAlignment.Center
list.Parent = toastHolder

local function toast(title: string, sub: string?)
	local f = Instance.new("Frame")
	f.Size = UDim2.fromOffset(400, if sub and sub ~= "" then 58 else 40)
	f.BackgroundColor3 = CREAM
	f.BackgroundTransparency = 0.05
	corner(f, 10)
	stroke(f, 2.5)
	local t = label(f, title, 18)
	t.Size = UDim2.new(1, -16, 0, 30)
	t.Position = UDim2.fromOffset(8, 4)
	if sub and sub ~= "" then
		local s = label(f, sub, 14, Color3.fromRGB(110, 90, 130), Enum.Font.GothamMedium)
		s.Size = UDim2.new(1, -16, 0, 20)
		s.Position = UDim2.fromOffset(8, 32)
	end
	f.Parent = toastHolder
	local scale = Instance.new("UIScale")
	scale.Scale = 0.6
	scale.Parent = f
	TweenService:Create(scale, TweenInfo.new(0.25, Enum.EasingStyle.Back), { Scale = 1 }):Play()
	task.delay(3.2, function()
		TweenService:Create(f, TweenInfo.new(0.3), { BackgroundTransparency = 1 }):Play()
		task.wait(0.3)
		f:Destroy()
	end)
end
toastEv.OnClientEvent:Connect(toast)

------------------------------------------------------------------ ゴゴゴ / menacing
local function menacing(duration: number?)
	local holder = Instance.new("Frame")
	holder.BackgroundTransparency = 1
	holder.Size = UDim2.fromScale(1, 1)
	holder.Parent = gui
	local vignette = Instance.new("Frame")
	vignette.Size = UDim2.fromScale(1, 1)
	vignette.BackgroundColor3 = Color3.fromRGB(40, 0, 60)
	vignette.BackgroundTransparency = 1
	local grad = Instance.new("UIGradient")
	grad.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0.2),
		NumberSequenceKeypoint.new(0.35, 1),
		NumberSequenceKeypoint.new(0.65, 1),
		NumberSequenceKeypoint.new(1, 0.2),
	})
	grad.Parent = vignette
	vignette.Parent = holder
	TweenService:Create(vignette, TweenInfo.new(0.4), { BackgroundTransparency = 0.35 }):Play()
	local glyphs = {}
	for i = 1, 6 do
		local g = Instance.new("TextLabel")
		g.BackgroundTransparency = 1
		g.Text = "ゴ"
		g.Font = Enum.Font.GothamBlack
		g.TextSize = math.random(46, 80)
		g.TextColor3 = PURPLE
		g.TextStrokeColor3 = INK
		g.TextStrokeTransparency = 0
		g.Rotation = math.random(-18, 18)
		local side = if i % 2 == 0 then 0.08 else 0.82
		g.Position = UDim2.fromScale(side + math.random() * 0.08, 0.15 + (i - 1) * 0.12)
		g.Size = UDim2.fromOffset(90, 90)
		g.TextTransparency = 1
		g.Parent = holder
		table.insert(glyphs, g)
		task.delay(i * 0.09, function()
			TweenService:Create(g, TweenInfo.new(0.2), { TextTransparency = 0 }):Play()
		end)
	end
	local t0 = os.clock()
	local conn = RunService.RenderStepped:Connect(function()
		local t = os.clock() - t0
		for i, g in glyphs do
			g.Rotation = math.sin(t * 9 + i) * 10
		end
	end)
	task.delay(duration or 3, function()
		conn:Disconnect()
		TweenService:Create(vignette, TweenInfo.new(0.5), { BackgroundTransparency = 1 }):Play()
		for _, g in glyphs do
			TweenService:Create(g, TweenInfo.new(0.5), { TextTransparency = 1 }):Play()
		end
		task.wait(0.6)
		holder:Destroy()
	end)
end
-- outros scripts podem chamar: workspace:SetAttribute? não — usa BindableEvent
local menacingBind = Instance.new("BindableEvent")
menacingBind.Name = "Menacing"
menacingBind.Parent = player:WaitForChild("PlayerScripts")
menacingBind.Event:Connect(menacing)

------------------------------------------------------------------ paper / read
local function showRead(part: BasePart)
	local title = (part:GetAttribute("Title") :: string?) or ""
	local text = (part:GetAttribute("Text") :: string?) or "..."
	local f = Instance.new("Frame")
	f.AnchorPoint = Vector2.new(0.5, 0.5)
	f.Position = UDim2.fromScale(0.5, 0.5)
	f.Size = UDim2.fromOffset(440, 320)
	f.BackgroundColor3 = Color3.fromRGB(246, 236, 210)
	corner(f, 6)
	stroke(f, 3)
	local t = label(f, title, 22)
	t.Size = UDim2.new(1, -30, 0, 36)
	t.Position = UDim2.fromOffset(15, 12)
	local body = label(f, text, 17, Color3.fromRGB(60, 50, 60), Enum.Font.Gotham)
	body.TextXAlignment = Enum.TextXAlignment.Left
	body.TextYAlignment = Enum.TextYAlignment.Top
	body.Size = UDim2.new(1, -36, 1, -100)
	body.Position = UDim2.fromOffset(18, 54)
	local close = Instance.new("TextButton")
	close.Text = "Fechar"
	close.Font = Enum.Font.GothamBold
	close.TextSize = 16
	close.TextColor3 = CREAM
	close.BackgroundColor3 = INK
	close.AnchorPoint = Vector2.new(0.5, 1)
	close.Position = UDim2.new(0.5, 0, 1, -12)
	close.Size = UDim2.fromOffset(120, 34)
	corner(close, 8)
	close.Parent = f
	f.Parent = gui
	close.Activated:Connect(function()
		f:Destroy()
	end)
	if part:GetAttribute("Menacing") then
		menacing(3)
	end
end

------------------------------------------------------------------ binocular
local viewing = false
local function binocular(part: BasePart)
	if viewing then
		return
	end
	viewing = true
	local cam = workspace.CurrentCamera
	local oldType, oldFov = cam.CameraType, cam.FieldOfView
	cam.CameraType = Enum.CameraType.Scriptable
	local base = part.CFrame
	local yaw, pitch = 0, 0
	local mask = Instance.new("Frame")
	mask.Size = UDim2.fromScale(1, 1)
	mask.BackgroundColor3 = Color3.new(0, 0, 0)
	mask.BackgroundTransparency = 1
	local g = Instance.new("UIGradient")
	g.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0),
		NumberSequenceKeypoint.new(0.18, 0),
		NumberSequenceKeypoint.new(0.3, 1),
		NumberSequenceKeypoint.new(0.7, 1),
		NumberSequenceKeypoint.new(0.82, 0),
		NumberSequenceKeypoint.new(1, 0),
	})
	g.Parent = mask
	mask.Parent = gui
	TweenService:Create(mask, TweenInfo.new(0.3), { BackgroundTransparency = 0 }):Play()
	local hint = label(mask, "Arraste para olhar • toque/Espaço para sair", 16, CREAM)
	hint.AnchorPoint = Vector2.new(0.5, 1)
	hint.Position = UDim2.new(0.5, 0, 1, -20)
	hint.Size = UDim2.fromOffset(420, 24)
	local done = false
	local conns = {}
	table.insert(conns, UserInputService.InputChanged:Connect(function(input)
		if input.UserInputType == Enum.UserInputType.MouseMovement or input.UserInputType == Enum.UserInputType.Touch then
			yaw = math.clamp(yaw - input.Delta.X * 0.15, -70, 70)
			pitch = math.clamp(pitch - input.Delta.Y * 0.12, -25, 20)
		end
	end))
	table.insert(conns, UserInputService.InputBegan:Connect(function(input, gp)
		if gp then
			return
		end
		if input.KeyCode == Enum.KeyCode.Space or input.KeyCode == Enum.KeyCode.Escape
			or input.UserInputType == Enum.UserInputType.MouseButton1 then
			done = true
		end
	end))
	local t0 = os.clock()
	table.insert(conns, RunService.RenderStepped:Connect(function()
		cam.FieldOfView = 18
		cam.CFrame = CFrame.new(base.Position + base.LookVector * 0.8)
			* (base - base.Position)
			* CFrame.Angles(0, math.rad(yaw), 0)
			* CFrame.Angles(math.rad(pitch), 0, 0)
	end))
	while not done and os.clock() - t0 < 25 do
		task.wait()
	end
	for _, c in conns do
		c:Disconnect()
	end
	cam.FieldOfView = oldFov
	cam.CameraType = oldType
	mask:Destroy()
	viewing = false
end

------------------------------------------------------------------ arcade "RUSH!"
local playing = false
local function arcade(part: BasePart)
	if playing then
		return
	end
	playing = true
	local f = Instance.new("Frame")
	f.AnchorPoint = Vector2.new(0.5, 0.5)
	f.Position = UDim2.fromScale(0.5, 0.5)
	f.Size = UDim2.fromOffset(460, 340)
	f.BackgroundColor3 = Color3.fromRGB(20, 14, 40)
	corner(f, 12)
	stroke(f, 4, PURPLE)
	f.Parent = gui
	local title = label(f, "RUSH! — aperte o mais rápido que puder", 18, CREAM)
	title.Size = UDim2.new(1, -20, 0, 30)
	title.Position = UDim2.fromOffset(10, 10)
	local hs = label(f, ("Recorde: %d (%s)"):format((part:GetAttribute("HighScore") :: number?) or 0, (part:GetAttribute("HighName") :: string?) or "---"), 14, Color3.fromRGB(200, 180, 255), Enum.Font.GothamMedium)
	hs.Size = UDim2.new(1, -20, 0, 20)
	hs.Position = UDim2.fromOffset(10, 40)
	local big = label(f, "3", 64, Color3.fromRGB(255, 220, 80), Enum.Font.GothamBlack)
	big.Size = UDim2.new(1, 0, 0, 120)
	big.Position = UDim2.fromOffset(0, 80)
	big.TextStrokeTransparency = 0
	big.TextStrokeColor3 = INK
	local btn = Instance.new("TextButton")
	btn.Text = "ORA!"
	btn.Font = Enum.Font.GothamBlack
	btn.TextSize = 34
	btn.TextColor3 = INK
	btn.BackgroundColor3 = Color3.fromRGB(255, 220, 80)
	btn.AnchorPoint = Vector2.new(0.5, 1)
	btn.Position = UDim2.new(0.5, 0, 1, -20)
	btn.Size = UDim2.fromOffset(220, 70)
	corner(btn, 14)
	stroke(btn, 3)
	btn.Parent = f
	for i = 3, 1, -1 do
		big.Text = tostring(i)
		task.wait(0.6)
	end
	local count = 0
	local running = true
	local function hit()
		if not running then
			return
		end
		count += 1
		big.Text = ("ORA x%d"):format(count)
		big.Rotation = math.random(-8, 8)
		big.TextSize = math.min(64 + count, 90)
	end
	local c1 = btn.Activated:Connect(hit)
	local c2 = UserInputService.InputBegan:Connect(function(input, gp)
		if not gp and (input.KeyCode == Enum.KeyCode.E or input.KeyCode == Enum.KeyCode.F or input.KeyCode == Enum.KeyCode.Space) then
			hit()
		end
	end)
	task.wait(6)
	running = false
	c1:Disconnect()
	c2:Disconnect()
	big.Rotation = 0
	big.Text = ("%d golpes!"):format(count)
	btn.Text = "Fechar"
	arcadeScore:FireServer(count)
	if count >= 60 then
		menacing(2.5)
	end
	btn.Activated:Wait()
	f:Destroy()
	playing = false
end

openUi.OnClientEvent:Connect(function(kind: string, part: BasePart)
	if kind == "Read" then
		showRead(part)
	elseif kind == "Binocular" then
		binocular(part)
	elseif kind == "Arcade" then
		arcade(part)
	elseif kind == "Menacing" then
		menacing(3.5)
	end
end)

------------------------------------------------------------------ collectibles
local counter = Instance.new("TextLabel")
counter.AnchorPoint = Vector2.new(1, 0)
counter.Position = UDim2.new(1, -12, 0, 70)
counter.Size = UDim2.fromOffset(220, 34)
counter.BackgroundColor3 = CREAM
counter.Font = Enum.Font.GothamBold
counter.TextSize = 15
counter.TextColor3 = INK
counter.Visible = false
corner(counter, 8)
stroke(counter, 2)
counter.Parent = gui
local foundIds: { [string]: boolean } = {}

local function hideFound(inst: Instance)
	local id = inst:GetAttribute("Id")
	if typeof(id) == "string" and foundIds[id] then
		for _, d in (if inst:IsA("BasePart") then { inst } else inst:GetDescendants()) :: { Instance } do
			if d:IsA("BasePart") then
				d.LocalTransparencyModifier = 1
			elseif d:IsA("ProximityPrompt") then
				d.Enabled = false
			end
		end
		if inst:IsA("BasePart") then
			local pp = inst:FindFirstChildWhichIsA("ProximityPrompt")
			if pp then
				pp.Enabled = false
			end
		end
	end
end
collectedEv.OnClientEvent:Connect(function(id: string, n: number, total: number)
	foundIds[id] = true
	counter.Visible = true
	counter.Text = ("🏹 Fragmentos da Flecha: %d/%d"):format(n, total)
	for _, inst in CollectionService:GetTagged("IxCollect") do
		hideFound(inst)
	end
	if n >= total then
		toast("✨ Você juntou todos os fragmentos!", "Algo despertou em você…")
		menacing(4)
	else
		toast("🏹 Fragmento encontrado!", ("%d de %d"):format(n, total))
	end
end)
CollectionService:GetInstanceAddedSignal("IxCollect"):Connect(hideFound)
