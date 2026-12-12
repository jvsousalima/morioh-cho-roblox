--!strict
-- Vida da cidade (servidor):
--   • ciclo dia/noite (~20 min)
--   • publica o caminho da ferrovia para o trem (o trem roda nos clientes, sincronizado pelo relógio do servidor)
--   • passageiros NPC andando pela estação, plataforma e galeria
local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")
local PhysicsService = game:GetService("PhysicsService")

------------------------------------------------------------------ dia/noite
local DAY_SECONDS = 20 * 60
local START_HOUR = 9
task.spawn(function()
	local t0 = workspace:GetServerTimeNow()
	while true do
		local h = (START_HOUR + (workspace:GetServerTimeNow() - t0) / DAY_SECONDS * 24) % 24
		-- atributo ClockOverride no Lighting (número) fixa a hora: útil para testes/eventos
		local override = Lighting:GetAttribute("ClockOverride")
		Lighting.ClockTime = if typeof(override) == "number" then override else h
		task.wait(0.5)
	end
end)

workspace.GlobalWind = Vector3.new(7, 0, 3)

------------------------------------------------------------------ caminho do trem
local function publishTrainPath()
	local mc = workspace:FindFirstChild("MoriohCho")
	local gb = mc and mc:FindFirstChild("Greybox")
	local rail = gb and gb:FindFirstChild("Railway")
	if not rail then
		warn("[StationLife] Railway não encontrada; trem desativado")
		return
	end
	type Seg = { c: Vector3, a: Vector3, b: Vector3, used: boolean, top: number }
	local segs: { Seg } = {}
	for _, p in rail:GetChildren() do
		if p:IsA("BasePart") and p.Name == "Ballast" then
			local d = p.CFrame.LookVector
			local h = p.Size.Z / 2
			table.insert(segs, { c = p.Position, a = p.Position - d * h, b = p.Position + d * h, used = false, top = p.Position.Y + p.Size.Y / 2 })
		end
	end
	if #segs < 2 then
		return
	end
	-- ponta da linha: extremidade mais longe de qualquer outro segmento
	local bestSeg, bestEnd, bestD = 1, segs[1].a, -1
	for i, s in segs do
		for _, e in { s.a, s.b } do
			local m = math.huge
			for j, o in segs do
				if j ~= i then
					m = math.min(m, (o.c - e).Magnitude)
				end
			end
			if m > bestD then
				bestD, bestSeg, bestEnd = m, i, e
			end
		end
	end
	local pts: { Vector3 } = { bestEnd }
	local curSeg = segs[bestSeg]
	curSeg.used = true
	local far = if (curSeg.a - bestEnd).Magnitude < 1 then curSeg.b else curSeg.a
	table.insert(pts, curSeg.c)
	local p = far
	while true do
		local nxt, nd = nil :: Seg?, math.huge
		for _, s in segs do
			if not s.used then
				local d = math.min((s.a - p).Magnitude, (s.b - p).Magnitude)
				if d < nd then
					nd, nxt = d, s
				end
			end
		end
		if not nxt or nd > 120 then
			break
		end
		nxt.used = true
		table.insert(pts, nxt.c)
		p = if (nxt.a - p).Magnitude < (nxt.b - p).Magnitude then nxt.b else nxt.a
	end
	table.insert(pts, p)
	local top = segs[1].top + 0.6
	local cfg = Instance.new("Configuration")
	cfg.Name = "TrainPath"
	cfg:SetAttribute("N", #pts)
	cfg:SetAttribute("RailY", top)
	for i, v in pts do
		cfg:SetAttribute("P" .. i, Vector3.new(v.X, top, v.Z))
	end
	-- centro da plataforma da estação
	cfg:SetAttribute("Station", Vector3.new(-404.6, top, -916.3))
	cfg.Parent = ReplicatedStorage
end
publishTrainPath()

------------------------------------------------------------------ NPCs
pcall(function()
	PhysicsService:RegisterCollisionGroup("NPC")
	PhysicsService:RegisterCollisionGroup("Players")
end)
PhysicsService:CollisionGroupSetCollidable("NPC", "Players", false)
PhysicsService:CollisionGroupSetCollidable("NPC", "NPC", false)

local function setGroup(model: Instance, group: string)
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			d.CollisionGroup = group
		end
	end
end
Players.PlayerAdded:Connect(function(plr)
	plr.CharacterAdded:Connect(function(ch)
		task.wait()
		setGroup(ch, "Players")
		ch.DescendantAdded:Connect(function(d)
			if d:IsA("BasePart") then
				d.CollisionGroup = "Players"
			end
		end)
	end)
end)

local SI = require(ServerStorage:WaitForChild("StationInterior")) :: any
local W = SI.W :: (number, number, number) -> Vector3

local folder = Instance.new("Folder")
folder.Name = "NPCs"
folder.Parent = workspace

local rayParams = RaycastParams.new()
rayParams.FilterType = Enum.RaycastFilterType.Exclude
rayParams.FilterDescendantsInstances = { folder }
rayParams.RespectCanCollide = true

-- ponto no chão (coordenadas em metros do Blender; z = altura aproximada do piso)
local function ground(x: number, y: number, z: number): Vector3
	local top = W(x, y, z + 1.2)
	local r = workspace:Raycast(top, Vector3.new(0, -12, 0), rayParams)
	return if r then r.Position else W(x, y, z)
end

type WP = { number }
local ROUTES: { [string]: { WP } } = {
	hall = {
		{ 13, -12, 0.4 }, { 13, -7.6, 0.6, 0 }, { 13, -4.5, 1.25 }, { 7, -0.3, 1.25, 4 },
		{ 13.05, 1.0, 1.25 }, { 13.05, 4.6, 1.25 }, { 13.2, 7.6, 1.25 }, { 8, 8.5, 1.0, 8 },
		{ 13.2, 7.6, 1.25 }, { 13.05, 4.6, 1.25 }, { 13.05, 1.0, 1.25 }, { 19.6, 1.9, 1.25, 4 },
		{ 15.5, -3.5, 1.25 }, { 13, -5.2, 1.25 }, { 13, -7.6, 0.6 },
	},
	upstairs = {
		{ -3, -3, 1.25 }, { 2.5, 2.5, 1.25, 3 }, { 8.5, -3.6, 1.25 }, { 11.2, -5.5, 1.25 },
		{ 4.1, -5.5, 4.4 }, { 0.5, -3, 4.4 }, { 1.2, 4.6, 4.4, 6 }, { 0.5, -3, 4.4 }, { 4.1, -5.5, 4.4 },
		{ 11.2, -5.5, 1.25 }, { 8.5, -3.6, 1.25 },
	},
	platform = { { -5, 8.4, 1.0, 6 }, { 12, 8.3, 1.0, 3 }, { 30, 8.4, 1.0, 6 }, { 12, 8.3, 1.0, 2 } },
	gallery = {
		{ -35.5, -5.4, 0.27 }, { -24, -5.4, 0.27 }, { -24, -1, 0.3, 5 }, { -24, -5.4, 0.27 },
		{ -21.3, -5.4, 0.27 }, { -21.3, 0.5, 0.3, 6 }, { -21.3, -5.4, 0.27 }, { -29, -5.4, 0.27 },
		{ -28, -1, 0.3, 6 }, { -29, -5.4, 0.27 },
	},
	waiting = {
		{ 16.2, -5.5, 1.25 }, { 24.2, -5.5, 4.4 }, { 27, -1.5, 4.4 }, { 29.5, 4.7, 4.4, 3 },
		{ 30.5, -4.8, 4.4, 8 }, { 27, -1.5, 4.4 }, { 24.2, -5.5, 4.4 }, { 16.2, -5.5, 1.25 }, { 20, 0.5, 1.25, 3 },
	},
	plaza = { { -2, -14, 0.4 }, { 28, -14, 0.4, 3 }, { 28, -19, 0.4 }, { -2, -19, 0.4, 3 } },
}

type Look = { name: string, skin: Color3, top: Color3, legs: Color3, route: string, start: number }
local LOOKS: { Look } = {
	{ name = "Sr. Kiro (muito pontual)", skin = Color3.fromRGB(246, 220, 196), top = Color3.fromRGB(110, 70, 150), legs = Color3.fromRGB(95, 60, 130), route = "hall", start = 1 },
	{ name = "Estudante", skin = Color3.fromRGB(240, 208, 180), top = Color3.fromRGB(30, 36, 60), legs = Color3.fromRGB(30, 36, 60), route = "upstairs", start = 1 },
	{ name = "Estudante", skin = Color3.fromRGB(232, 196, 168), top = Color3.fromRGB(30, 36, 60), legs = Color3.fromRGB(30, 36, 60), route = "platform", start = 1 },
	{ name = "Turista", skin = Color3.fromRGB(250, 214, 186), top = Color3.fromRGB(240, 140, 60), legs = Color3.fromRGB(210, 200, 170), route = "gallery", start = 1 },
	{ name = "Senhora", skin = Color3.fromRGB(244, 214, 190), top = Color3.fromRGB(230, 150, 180), legs = Color3.fromRGB(120, 90, 110), route = "waiting", start = 1 },
	{ name = "Assalariado", skin = Color3.fromRGB(236, 204, 176), top = Color3.fromRGB(120, 128, 140), legs = Color3.fromRGB(60, 64, 72), route = "hall", start = 8 },
	{ name = "Pescador do porto", skin = Color3.fromRGB(214, 170, 130), top = Color3.fromRGB(245, 200, 40), legs = Color3.fromRGB(50, 70, 110), route = "plaza", start = 1 },
	{ name = "Garota da cidade", skin = Color3.fromRGB(248, 222, 200), top = Color3.fromRGB(210, 60, 70), legs = Color3.fromRGB(240, 240, 240), route = "platform", start = 3 },
}

local WALK_ANIM = "rbxassetid://507777826"
local IDLE_ANIM = "rbxassetid://507766388"

local function spawnNpc(look: Look)
	local desc = Instance.new("HumanoidDescription")
	desc.HeadColor = look.skin
	desc.LeftArmColor = look.skin
	desc.RightArmColor = look.skin
	desc.TorsoColor = look.top
	desc.LeftLegColor = look.legs
	desc.RightLegColor = look.legs
	local ok, model = pcall(function()
		return Players:CreateHumanoidModelFromDescription(desc, Enum.HumanoidRigType.R15)
	end)
	if not ok or not model then
		warn("[StationLife] NPC falhou: ", model)
		return
	end
	local npc = model :: Model
	npc.Name = "NPC_" .. look.name
	local hum = npc:FindFirstChildOfClass("Humanoid") :: Humanoid
	hum.DisplayName = look.name
	hum.WalkSpeed = 7 + math.random() * 2
	hum.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.Viewer
	hum.NameDisplayDistance = 30
	hum.HealthDisplayType = Enum.HumanoidHealthDisplayType.AlwaysOff
	hum.BreakJointsOnDeath = false
	local route = ROUTES[look.route]
	local wp = route[look.start]
	npc:PivotTo(CFrame.new(ground(wp[1], wp[2], wp[3]) + Vector3.new(0, 3, 0)))
	setGroup(npc, "NPC")
	npc.Parent = folder
	local root = npc:FindFirstChild("HumanoidRootPart") :: BasePart
	pcall(function()
		root:SetNetworkOwner(nil)
	end)
	local animator = hum:FindFirstChildOfClass("Animator") or Instance.new("Animator")
	animator.Parent = hum
	local wa = Instance.new("Animation")
	wa.AnimationId = WALK_ANIM
	local ia = Instance.new("Animation")
	ia.AnimationId = IDLE_ANIM
	local walkT = animator:LoadAnimation(wa)
	local idleT = animator:LoadAnimation(ia)
	walkT.Looped = true
	idleT.Looped = true
	idleT:Play()
	hum.Running:Connect(function(speed)
		if speed > 0.5 then
			if not walkT.IsPlaying then
				walkT:Play(0.2)
				walkT:AdjustSpeed(hum.WalkSpeed / 12)
			end
		elseif walkT.IsPlaying then
			walkT:Stop(0.3)
		end
	end)
	task.spawn(function()
		local i = look.start
		while npc.Parent do
			i = i % #route + 1
			local w = route[i]
			local target = ground(w[1], w[2], w[3])
			hum:MoveTo(target)
			local reached = false
			local conn = hum.MoveToFinished:Connect(function(r)
				reached = r
			end)
			local t = 0
			while not reached and t < 12 do
				t += task.wait(0.25)
				if (root.Position - target).Magnitude < 2.5 then
					reached = true
				end
			end
			conn:Disconnect()
			if not reached then
				-- travou: dá um pulinho e teleporta discretamente pro ponto
				npc:PivotTo(CFrame.new(target + Vector3.new(0, 3, 0)))
			end
			if w[4] and w[4] > 0 then
				task.wait(w[4] + math.random() * 2)
			end
		end
	end)
end

task.delay(2, function()
	for _, look in LOOKS do
		spawnNpc(look)
		task.wait(0.3)
	end
end)
