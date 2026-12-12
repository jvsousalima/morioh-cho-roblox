--!strict
-- Parque Shinmori: bola de basquete (arremesso com arco), placar por cesta e lanternas que acendem à noite.
--   Basketball  bola física com prompt "Arremessar"; volta para casa se for longe.
--   HoopSensor  sensor invisível logo abaixo do aro: conta cesta.
--   NightGlow   lanternas de papel: viram Neon à noite.
local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Players = game:GetService("Players")
local Lighting = game:GetService("Lighting")

local toast: RemoteEvent? = nil
task.spawn(function()
	local r = ReplicatedStorage:WaitForChild("InteractRemotes", 30)
	toast = r and r:FindFirstChild("Toast") :: RemoteEvent?
end)

local lastShooter: { [BasePart]: Player } = {}
local lastThrow: { [Player]: number } = {}
Players.PlayerRemoving:Connect(function(p)
	lastThrow[p] = nil
end)

local function nearestSensor(pos: Vector3): BasePart?
	local best, bd = nil, math.huge
	for _, s in CollectionService:GetTagged("HoopSensor") do
		if s:IsA("BasePart") then
			local d = (s.Position - pos).Magnitude
			if d < bd then
				best, bd = s, d
			end
		end
	end
	return best
end

local function hookBall(ball: Instance)
	if not ball:IsA("BasePart") then
		return
	end
	local pp = ball:FindFirstChildWhichIsA("ProximityPrompt")
	if not pp then
		return
	end
	local home = ball:GetAttribute("Home") :: Vector3? or ball.Position
	pp.Triggered:Connect(function(plr)
		local ch = plr.Character
		local root = ch and ch:FindFirstChild("HumanoidRootPart") :: BasePart?
		if not root or (root.Position - ball.Position).Magnitude > 12 then
			return
		end
		if lastThrow[plr] and os.clock() - lastThrow[plr] < 1.5 then
			return
		end
		lastThrow[plr] = os.clock()
		local target = nearestSensor(root.Position)
		if not target or (target.Position - root.Position).Magnitude > 60 then
			return
		end
		-- solta da mão do jogador e calcula um arco com erro proporcional à distância
		local start = root.Position + root.CFrame.LookVector * 2 + Vector3.new(0, 3, 0)
		local dist = (target.Position - start).Magnitude
		local err = math.clamp(dist / 40, 0.05, 0.9)
		local aim = target.Position + Vector3.new(0, 0.8, 0)
			+ Vector3.new((math.random() - 0.5) * 2.6 * err, 0, (math.random() - 0.5) * 2.6 * err)
		local T = math.clamp(dist / 28, 0.6, 1.6) -- tempo de voo
		local g = workspace.Gravity
		local v = (aim - start) / T + Vector3.new(0, 0.5 * g * T, 0)
		ball.Anchored = false
		ball.AssemblyLinearVelocity = Vector3.zero
		ball.CFrame = CFrame.new(start)
		ball:SetNetworkOwner(nil)
		ball.AssemblyLinearVelocity = v
		lastShooter[ball] = plr
	end)
	-- volta para casa se cair longe ou ficar parada fora da quadra
	task.spawn(function()
		while ball.Parent do
			task.wait(5)
			if (ball.Position - home).Magnitude > 90 or ball.Position.Y < home.Y - 30 then
				ball.AssemblyLinearVelocity = Vector3.zero
				ball.CFrame = CFrame.new(home)
			end
		end
	end)
end

local scored: { [BasePart]: number } = {}
local function hookSensor(s: Instance)
	if not s:IsA("BasePart") then
		return
	end
	s.Touched:Connect(function(hit)
		if not CollectionService:HasTag(hit, "Basketball") then
			return
		end
		local ball = hit :: BasePart
		if ball.AssemblyLinearVelocity.Y > 0 then
			return -- só conta descendo
		end
		if scored[ball] and os.clock() - scored[ball] < 1.5 then
			return
		end
		scored[ball] = os.clock()
		local plr = lastShooter[ball]
		if plr and toast then
			local n = ((plr:GetAttribute("Cestas") :: number?) or 0) + 1
			plr:SetAttribute("Cestas", n)
			local lines = { "CESTA! +2", "Swish! Nem encostou no aro!", "Cesta! Até o Mestre do café aplaudiria." }
			toast:FireClient(plr, lines[math.random(#lines)] .. "  (" .. n .. " cestas)", "Quadra do parque")
		end
	end)
end

for _, b in CollectionService:GetTagged("Basketball") do
	hookBall(b)
end
CollectionService:GetInstanceAddedSignal("Basketball"):Connect(hookBall)
for _, s in CollectionService:GetTagged("HoopSensor") do
	hookSensor(s)
end
CollectionService:GetInstanceAddedSignal("HoopSensor"):Connect(hookSensor)

-- lanternas: Neon à noite
task.spawn(function()
	local night: boolean? = nil
	while true do
		local t = Lighting.ClockTime
		local isNight = t >= 18 or t < 6
		if isNight ~= night then
			night = isNight
			for _, l in CollectionService:GetTagged("NightGlow") do
				if l:IsA("BasePart") then
					l.Material = if isNight then Enum.Material.Neon else Enum.Material.SmoothPlastic
				end
			end
		end
		task.wait(5)
	end
end)
