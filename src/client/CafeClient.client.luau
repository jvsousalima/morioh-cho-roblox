--!strict
-- Café Luna: cardápio do Mestre, falas e disco girando na vitrola.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local CollectionService = game:GetService("CollectionService")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")

local remotes = ReplicatedStorage:WaitForChild("CafeRemotes")
local openMenu = remotes:WaitForChild("OpenMenu") :: RemoteEvent
local order = remotes:WaitForChild("Order") :: RemoteEvent
local say = remotes:WaitForChild("Say") :: RemoteEvent
local player = Players.LocalPlayer

local ITEMS = {
	{ id = "coffee", jp = "ブレンド", pt = "Café blend", price = "¥350", col = "6B4A3A" },
	{ id = "tea", jp = "紅茶", pt = "Chá preto", price = "¥300", col = "9A4A1E" },
	{ id = "soda", jp = "クリームソーダ", pt = "Cream soda", price = "¥400", col = "3FA86A" },
	{ id = "pudding", jp = "プリン", pt = "Pudim", price = "¥380", col = "D9A23A" },
	{ id = "napolitan", jp = "ナポリタン", pt = "Napolitan", price = "¥650", col = "C9452A" },
}

local menuGui: ScreenGui? = nil
local function closeMenu()
	if menuGui then
		menuGui:Destroy()
		menuGui = nil
	end
end

openMenu.OnClientEvent:Connect(function(master: BasePart)
	closeMenu()
	local sg = Instance.new("ScreenGui")
	sg.Name = "CafeMenu"
	sg.ResetOnSpawn = false
	local card = Instance.new("Frame")
	card.AnchorPoint = Vector2.new(0.5, 0.5)
	card.Position = UDim2.fromScale(0.5, 0.5)
	card.Size = UDim2.fromOffset(340, 400)
	card.BackgroundColor3 = Color3.fromHex("F4E8C8")
	card.Parent = sg
	Instance.new("UICorner").Parent = card
	local st = Instance.new("UIStroke")
	st.Thickness = 5
	st.Color = Color3.fromHex("3B2A24")
	st.Parent = card
	local sc = Instance.new("UIScale")
	sc.Parent = card
	local cam = workspace.CurrentCamera
	if cam and cam.ViewportSize.Y < 520 then
		sc.Scale = cam.ViewportSize.Y / 520
	end

	local title = Instance.new("TextLabel")
	title.BackgroundTransparency = 1
	title.Size = UDim2.new(1, -20, 0, 48)
	title.Position = UDim2.fromOffset(10, 8)
	title.Font = Enum.Font.Fondamento
	title.TextScaled = true
	title.TextColor3 = Color3.fromHex("3B2A24")
	title.Text = "喫茶ルナ · Cardápio"
	title.Parent = card

	local list = Instance.new("Frame")
	list.BackgroundTransparency = 1
	list.Position = UDim2.fromOffset(14, 62)
	list.Size = UDim2.new(1, -28, 1, -120)
	list.Parent = card
	local lay = Instance.new("UIListLayout")
	lay.Padding = UDim.new(0, 8)
	lay.Parent = list
	for _, it in ITEMS do
		local b = Instance.new("TextButton")
		b.Size = UDim2.new(1, 0, 0, 46)
		b.BackgroundColor3 = Color3.fromHex(it.col)
		b.AutoButtonColor = true
		b.Font = Enum.Font.GothamBold
		b.TextSize = 18
		b.TextColor3 = Color3.new(1, 1, 1)
		b.Text = it.jp .. "  ·  " .. it.pt .. "   " .. it.price
		Instance.new("UICorner").Parent = b
		b.Parent = list
		b.Activated:Connect(function()
			order:FireServer(master, it.id)
			closeMenu()
		end)
	end
	local close = Instance.new("TextButton")
	close.Size = UDim2.new(1, -28, 0, 40)
	close.Position = UDim2.new(0, 14, 1, -52)
	close.BackgroundColor3 = Color3.fromHex("5C6670")
	close.Font = Enum.Font.GothamBold
	close.TextSize = 18
	close.TextColor3 = Color3.new(1, 1, 1)
	close.Text = "Agora não"
	Instance.new("UICorner").Parent = close
	close.Parent = card
	close.Activated:Connect(closeMenu)

	sg.Parent = player:WaitForChild("PlayerGui")
	menuGui = sg
end)

-- balão de fala simples (canto inferior)
local bubble: ScreenGui? = nil
say.OnClientEvent:Connect(function(text: string, who: string)
	if bubble then
		bubble:Destroy()
	end
	local sg = Instance.new("ScreenGui")
	sg.Name = "CafeSay"
	sg.ResetOnSpawn = false
	local f = Instance.new("TextLabel")
	f.AnchorPoint = Vector2.new(0.5, 1)
	f.Position = UDim2.new(0.5, 0, 1, -120)
	f.Size = UDim2.fromOffset(520, 64)
	f.BackgroundColor3 = Color3.fromHex("F4E8C8")
	f.TextColor3 = Color3.fromHex("3B2A24")
	f.Font = Enum.Font.GothamMedium
	f.TextWrapped = true
	f.TextSize = 18
	f.Text = who .. ": " .. text
	f.Parent = sg
	local lim = Instance.new("UISizeConstraint")
	lim.MaxSize = Vector2.new(520, 80)
	lim.Parent = f
	f.Size = UDim2.new(0.8, 0, 0, 64)
	Instance.new("UICorner").Parent = f
	local s = Instance.new("UIStroke")
	s.Thickness = 3
	s.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	s.Color = Color3.fromHex("3B2A24")
	s.Parent = f
	sg.Parent = player:WaitForChild("PlayerGui")
	bubble = sg
	task.delay(3.5, function()
		if bubble == sg then
			TweenService:Create(f, TweenInfo.new(0.4), { BackgroundTransparency = 1, TextTransparency = 1 }):Play()
			task.wait(0.45)
			sg:Destroy()
			if bubble == sg then
				bubble = nil
			end
		end
	end)
end)

-- discos girando (só quando a vitrola toca e está perto)
local spinning: { [BasePart]: CFrame } = {}
RunService.RenderStepped:Connect(function(dt)
	local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not root then
		return
	end
	for _, disc in CollectionService:GetTagged("SpinRecord") do
		if disc:IsA("BasePart") then
			local model = disc.Parent
			local cab = model and model:FindFirstChild("Cabinet")
			local playing = cab and cab:GetAttribute("Playing") == true
			if playing and (root.Position - disc.Position).Magnitude < 80 then
				disc.CFrame = disc.CFrame * CFrame.Angles(dt * math.pi * 1.1, 0, 0)
				local lbl = model and model:FindFirstChild("DiscLabel") :: BasePart?
				if lbl then
					lbl.CFrame = lbl.CFrame * CFrame.Angles(dt * math.pi * 1.1, 0, 0)
				end
			end
		end
	end
	local _ = spinning
end)
