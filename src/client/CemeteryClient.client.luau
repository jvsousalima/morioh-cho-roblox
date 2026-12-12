--!strict
-- Cemitério (cliente): fantasmas flutuando, névoa ao entrar à noite, corvos que grasnam e fogem,
-- prompts de túmulo só para quem zerou o jogo e abertura local da cripta.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local CollectionService = game:GetService("CollectionService")
local RunService = game:GetService("RunService")
local Lighting = game:GetService("Lighting")
local TweenService = game:GetService("TweenService")

local player = Players.LocalPlayer
local CAW = "rbxassetid://5829815715"

-- túmulos: prompt habilitado só para quem zerou
local function refreshPrompts()
	local ok = player:GetAttribute("ZerouJogo") == true
	local all = ok
	for _, p in CollectionService:GetTagged("LockedTomb") do
		local pp = p:FindFirstChildWhichIsA("ProximityPrompt")
		if pp then
			pp.Enabled = ok
		end
		local id = p:GetAttribute("TombId")
		if id and player:GetAttribute("Tomb_" .. tostring(id)) ~= true then
			all = false
		end
	end
	for _, p in CollectionService:GetTagged("CryptDoor") do
		local pp = p:FindFirstChildWhichIsA("ProximityPrompt")
		if pp then
			pp.Enabled = all
		end
	end
end
player:GetAttributeChangedSignal("ZerouJogo"):Connect(refreshPrompts)
player.AttributeChanged:Connect(function(name)
	if string.sub(name, 1, 5) == "Tomb_" then
		refreshPrompts()
	end
end)
CollectionService:GetInstanceAddedSignal("LockedTomb"):Connect(function()
	task.defer(refreshPrompts)
end)
CollectionService:GetInstanceAddedSignal("CryptDoor"):Connect(function()
	task.defer(refreshPrompts)
end)
task.delay(4, refreshPrompts)

-- cripta: abre a passagem só para este jogador
task.spawn(function()
	local remotes = ReplicatedStorage:WaitForChild("CemeteryRemotes", 30)
	if not remotes then
		return
	end
	local ev = remotes:WaitForChild("OpenCrypt") :: RemoteEvent
	ev.OnClientEvent:Connect(function(door: BasePart)
		local model = door.Parent
		if not model then
			return
		end
		for _, d in model:GetChildren() do
			if d:IsA("BasePart") and (d.Name == "IronDoor" or d.Name == "Chain" or d.Name == "Padlock" or d.Name == "CryptBarrier") then
				d.CanCollide = false
				TweenService:Create(d, TweenInfo.new(0.8), { Transparency = 1 }):Play()
			end
		end
	end)
end)

-- névoa ao entrar no cemitério à noite (só para este jogador)
local atm = Lighting:FindFirstChildOfClass("Atmosphere")
local base = if atm then { Density = atm.Density, Haze = atm.Haze, Color = atm.Color } else nil
local inFog = false
local function inside(pos: Vector3): boolean
	for _, z in CollectionService:GetTagged("CemeteryZone") do
		if z:IsA("BasePart") then
			local lp = z.CFrame:PointToObjectSpace(pos)
			local h = z.Size / 2
			if math.abs(lp.X) <= h.X and math.abs(lp.Y) <= h.Y and math.abs(lp.Z) <= h.Z then
				return true
			end
		end
	end
	return false
end
task.spawn(function()
	while true do
		task.wait(1)
		local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart") :: BasePart?
		local t = Lighting.ClockTime
		local want = root ~= nil and (t >= 18.5 or t < 5.5) and inside(root.Position)
		if atm and base and want ~= inFog then
			inFog = want
			local goal = if want then { Density = 0.52, Haze = 2.6, Color = Color3.fromHex("A8B4C8") } else base
			TweenService:Create(atm, TweenInfo.new(3), goal :: any):Play()
		end
	end
end)

-- fantasmas balançando (só perto)
RunService.RenderStepped:Connect(function()
	local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not root then
		return
	end
	local now = os.clock()
	for i, g in CollectionService:GetTagged("NightGhost") do
		if g:IsA("Model") and g.PrimaryPart and g.PrimaryPart.Transparency < 1 then
			local bcf = g:GetAttribute("BaseCF") :: CFrame?
			if bcf and (bcf.Position - root.Position).Magnitude < 120 then
				g:PivotTo(bcf * CFrame.new(0, math.sin(now * 1.4 + i) * 0.5, 0) * CFrame.Angles(0, math.sin(now * 0.7 + i) * 0.25, 0))
			end
		end
	end
end)

-- corvos: grasnam de vez em quando e fogem se você chega perto
local fled: { [BasePart]: number } = {}
task.spawn(function()
	while true do
		task.wait(2)
		local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart") :: BasePart?
		if root then
			for _, body in CollectionService:GetTagged("Crow") do
				if body:IsA("BasePart") then
					local model = body.Parent :: Model
					local d = (body.Position - root.Position).Magnitude
					if d < 14 and not fled[body] then
						fled[body] = os.clock()
						local s = Instance.new("Sound")
						s.SoundId = CAW
						s.Volume = 0.6
						s.Parent = body
						s:Play()
						local home = model:GetPivot()
						local away = home * CFrame.new(math.random(-20, 20), 30, math.random(-20, 20))
						local val = Instance.new("CFrameValue")
						val.Value = home
						val.Changed:Connect(function(v)
							model:PivotTo(v)
						end)
						TweenService:Create(val, TweenInfo.new(2.5, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { Value = away }):Play()
						task.delay(25, function()
							model:PivotTo(home)
							val:Destroy()
							s:Destroy()
							fled[body] = nil
						end)
					elseif d < 90 and math.random() < 0.04 then
						local s = Instance.new("Sound")
						s.SoundId = CAW
						s.Volume = 0.35
						s.RollOffMaxDistance = 90
						s.Parent = body
						s:Play()
						task.delay(4, function()
							s:Destroy()
						end)
					end
				end
			end
		end
	end
end)
