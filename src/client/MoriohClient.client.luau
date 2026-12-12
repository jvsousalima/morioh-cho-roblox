--!strict
-- Cliente: nome do distrito ao entrar, aviso de zona de chefe (ゴゴゴ), toasts de easter egg
local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")

local player = Players.LocalPlayer
local gui = Instance.new("ScreenGui")
gui.Name = "MoriohHUD"
gui.ResetOnSpawn = false
gui.IgnoreGuiInset = true
gui.Parent = player:WaitForChild("PlayerGui")

local INK = Color3.fromHex("1E1A24")

local function label(parent: Instance, text: string, font: Enum.Font, color: Color3, size: UDim2, pos: UDim2): TextLabel
	local t = Instance.new("TextLabel")
	t.BackgroundTransparency = 1
	t.Text = text
	t.Font = font
	t.TextScaled = true
	t.TextColor3 = color
	t.TextStrokeColor3 = INK
	t.TextStrokeTransparency = 0
	t.Size = size
	t.Position = pos
	t.Parent = parent
	return t
end

-- ===== título de distrito =====
local districtFrame = Instance.new("Frame")
districtFrame.BackgroundTransparency = 1
districtFrame.AnchorPoint = Vector2.new(0.5, 0)
districtFrame.Position = UDim2.fromScale(0.5, 0.08)
districtFrame.Size = UDim2.fromScale(0.5, 0.11)
districtFrame.Parent = gui
local dTitle = label(districtFrame, "", Enum.Font.LuckiestGuy, Color3.fromHex("FFE66D"), UDim2.fromScale(1, 0.65), UDim2.fromScale(0, 0))
local dSub = label(districtFrame, "", Enum.Font.GothamBold, Color3.new(1, 1, 1), UDim2.fromScale(1, 0.32), UDim2.fromScale(0, 0.66))
local districtGroup = Instance.new("CanvasGroup")
districtGroup.BackgroundTransparency = 1
districtGroup.Size = UDim2.fromScale(1, 1)
districtGroup.GroupTransparency = 1
districtGroup.Visible = false
districtGroup.Parent = gui
districtFrame.Parent = districtGroup

local function flashDistrict(name: string, sub: string)
	dTitle.Text = name
	dSub.Text = sub
	districtGroup.GroupTransparency = 1
	districtGroup.Visible = true
	TweenService:Create(districtGroup, TweenInfo.new(0.4), { GroupTransparency = 0 }):Play()
	task.delay(3, function()
		if dTitle.Text == name then
			local tw = TweenService:Create(districtGroup, TweenInfo.new(0.8), { GroupTransparency = 1 })
			tw.Completed:Connect(function()
				if dTitle.Text == name then
					districtGroup.Visible = false
				end
			end)
			tw:Play()
		end
	end)
end

-- ===== aviso de chefe =====
local bossGroup = Instance.new("CanvasGroup")
bossGroup.BackgroundTransparency = 1
bossGroup.Size = UDim2.fromScale(1, 1)
bossGroup.GroupTransparency = 1
bossGroup.Visible = false -- CanvasGroup com GroupTransparency 1 ainda aparece em alguns renders
bossGroup.Parent = gui
local menace = label(bossGroup, "ゴ ゴ ゴ ゴ", Enum.Font.GothamBlack, Color3.fromHex("C36BFF"), UDim2.fromScale(0.3, 0.12), UDim2.fromScale(0.03, 0.22))
menace.Rotation = -10
local bossName = label(bossGroup, "", Enum.Font.LuckiestGuy, Color3.new(1, 1, 1), UDim2.fromScale(0.45, 0.07), UDim2.fromScale(0.03, 0.34))
bossName.TextXAlignment = Enum.TextXAlignment.Left
local bossStand = label(bossGroup, "", Enum.Font.GothamBold, Color3.fromHex("FFE66D"), UDim2.fromScale(0.45, 0.045), UDim2.fromScale(0.03, 0.41))
bossStand.TextXAlignment = Enum.TextXAlignment.Left

-- ===== toast de easter egg =====
local toastFrame = Instance.new("Frame")
toastFrame.AnchorPoint = Vector2.new(0.5, 1)
toastFrame.Position = UDim2.new(0.5, 0, 1, 200)
toastFrame.Size = UDim2.new(0, 520, 0, 120)
toastFrame.BackgroundColor3 = Color3.fromHex("FFF8E6")
toastFrame.Parent = gui
local stroke = Instance.new("UIStroke")
stroke.Thickness = 4
stroke.Color = INK
stroke.Parent = toastFrame
local tTitle = label(toastFrame, "", Enum.Font.LuckiestGuy, Color3.fromHex("D65A8A"), UDim2.new(1, -24, 0, 34), UDim2.fromOffset(12, 8))
tTitle.TextXAlignment = Enum.TextXAlignment.Left
local tText = Instance.new("TextLabel")
tText.BackgroundTransparency = 1
tText.Font = Enum.Font.GothamMedium
tText.TextColor3 = INK
tText.TextWrapped = true
tText.TextSize = 17
tText.TextXAlignment = Enum.TextXAlignment.Left
tText.TextYAlignment = Enum.TextYAlignment.Top
tText.Size = UDim2.new(1, -24, 0, 70)
tText.Position = UDim2.fromOffset(12, 44)
tText.Parent = toastFrame
local tCount = label(toastFrame, "", Enum.Font.GothamBlack, Color3.fromHex("FFE66D"), UDim2.fromOffset(120, 26), UDim2.new(1, -130, 0, 10))

local toastToken = 0
local remotes = ReplicatedStorage:WaitForChild("MoriohRemotes")
;(remotes:WaitForChild("Toast") :: RemoteEvent).OnClientEvent:Connect(function(title: string, text: string, isNew: boolean, n: number, total: number)
	toastToken += 1
	local my = toastToken
	tTitle.Text = (if isNew then "★ NOVO SEGREDO: " else "") .. tostring(title)
	tText.Text = tostring(text)
	tCount.Text = string.format("%d / %d", n, total)
	TweenService:Create(toastFrame, TweenInfo.new(0.35, Enum.EasingStyle.Back), { Position = UDim2.new(0.5, 0, 1, -30) }):Play()
	task.delay(6, function()
		if my == toastToken then
			TweenService:Create(toastFrame, TweenInfo.new(0.3), { Position = UDim2.new(0.5, 0, 1, 200) }):Play()
		end
	end)
end)

-- ===== detecção de volume (distritos / arenas) =====
local function inside(part: BasePart, pos: Vector3): boolean
	local rel = part.CFrame:PointToObjectSpace(pos)
	local h = part.Size / 2
	return math.abs(rel.X) <= h.X and math.abs(rel.Y) <= h.Y and math.abs(rel.Z) <= h.Z
end

local currentDistrict: Instance? = nil
local currentArena: Instance? = nil
local acc = 0
RunService.Heartbeat:Connect(function(dt)
	acc += dt
	menace.Rotation = -10 + math.sin(os.clock() * 6) * 3
	if acc < 0.3 then return end
	acc = 0
	local char = player.Character
	local root = char and char:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not root then return end
	local pos = root.Position

	local d: Instance? = nil
	for _, p in CollectionService:GetTagged("District") do
		if p:IsA("BasePart") and inside(p, pos) then d = p break end
	end
	if d ~= currentDistrict then
		currentDistrict = d
		if d then flashDistrict(tostring(d:GetAttribute("DistrictName")), tostring(d:GetAttribute("DistrictSub"))) end
	end

	local a: Instance? = nil
	for _, p in CollectionService:GetTagged("BossArena") do
		if p:IsA("BasePart") and inside(p, pos) then a = p break end
	end
	if a ~= currentArena then
		currentArena = a
		if a then
			bossName.Text = tostring(a:GetAttribute("BossName"))
			bossStand.Text = "Stand: 「" .. tostring(a:GetAttribute("Stand")) .. "」"
			menace.TextColor3 = if a:GetAttribute("IsFinal") then Color3.fromHex("FFD23F") else Color3.fromHex("C36BFF")
			bossGroup.Visible = true
			TweenService:Create(bossGroup, TweenInfo.new(0.4), { GroupTransparency = 0 }):Play()
		else
			local tw = TweenService:Create(bossGroup, TweenInfo.new(0.6), { GroupTransparency = 1 })
			tw.Completed:Connect(function()
				if currentArena == nil then
					bossGroup.Visible = false
				end
			end)
			tw:Play()
		end
	end
end)
