--!strict
-- Sistemas do mapa Morioh-Cho: portas automáticas, easter eggs, teleportes (esgoto)
local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local remotes = ReplicatedStorage:FindFirstChild("MoriohRemotes") or Instance.new("Folder")
remotes.Name = "MoriohRemotes"
remotes.Parent = ReplicatedStorage
local toast = remotes:FindFirstChild("Toast") :: RemoteEvent? or Instance.new("RemoteEvent")
;(toast :: RemoteEvent).Name = "Toast"
;(toast :: RemoteEvent).Parent = remotes
local Toast = toast :: RemoteEvent

local TOTAL_EGGS = #CollectionService:GetTagged("EasterEgg")
local found: { [Player]: { [string]: boolean } } = {}

local function getRoot(player: Player): BasePart?
	local char = player.Character
	return if char then char:FindFirstChild("HumanoidRootPart") :: BasePart? else nil
end

-- ===== easter eggs =====
local function bindEgg(pp: Instance)
	if not pp:IsA("ProximityPrompt") then return end
	pp.Triggered:Connect(function(player: Player)
		local id = pp:GetAttribute("EggId") :: string? or "?"
		local list = found[player]
		if not list then return end
		local isNew = not list[id]
		list[id] = true
		local n = 0
		for _ in list do n += 1 end
		player:SetAttribute("EggsFound", n)
		Toast:FireClient(player, pp:GetAttribute("EggTitle"), pp:GetAttribute("EggText"), isNew, n, TOTAL_EGGS)
	end)
end

-- ===== teleportes (bueiros / escadas do esgoto / entradas) =====
local cooldown: { [Player]: number } = {}
local function bindTeleport(pp: Instance)
	if not pp:IsA("ProximityPrompt") then return end
	pp.Triggered:Connect(function(player: Player)
		local now = os.clock()
		if (cooldown[player] or 0) > now then return end
		cooldown[player] = now + 1
		local target = pp:GetAttribute("Target")
		local root = getRoot(player)
		if typeof(target) == "Vector3" and root then
			root.AssemblyLinearVelocity = Vector3.zero
			root.CFrame = CFrame.new(target + Vector3.new(0, 3, 0)) * root.CFrame.Rotation
		end
	end)
end

-- ===== portas automáticas =====
type DoorState = { panels: { BasePart }, open: boolean, center: Vector3 }
local doors: { DoorState } = {}
local function bindDoor(m: Instance)
	local panels = {}
	for _, p in m:GetChildren() do
		if p:IsA("BasePart") and p:GetAttribute("ClosedCF") then table.insert(panels, p) end
	end
	if #panels == 0 then return end
	local c = Vector3.zero
	for _, p in panels do c += p.Position end
	table.insert(doors, { panels = panels, open = false, center = c / #panels })
end
local tweenInfo = TweenInfo.new(0.35, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)
local function setDoor(d: DoorState, open: boolean)
	if d.open == open then return end
	d.open = open
	for _, p in d.panels do
		local closed = p:GetAttribute("ClosedCF") :: CFrame
		local slide = p:GetAttribute("SlideX") :: number
		local goal = if open then closed * CFrame.new(slide * 0.95, 0, 0) else closed
		p.CanCollide = not open
		TweenService:Create(p, tweenInfo, { CFrame = goal }):Play()
	end
end

for _, pp in CollectionService:GetTagged("EasterEgg") do bindEgg(pp) end
for _, pp in CollectionService:GetTagged("Teleport") do bindTeleport(pp) end
for _, m in CollectionService:GetTagged("AutoDoor") do bindDoor(m) end
CollectionService:GetInstanceAddedSignal("EasterEgg"):Connect(bindEgg)
CollectionService:GetInstanceAddedSignal("Teleport"):Connect(bindTeleport)
CollectionService:GetInstanceAddedSignal("AutoDoor"):Connect(bindDoor)

Players.PlayerAdded:Connect(function(p) found[p] = {} p:SetAttribute("EggsFound", 0) end)
for _, p in Players:GetPlayers() do found[p] = {} end
Players.PlayerRemoving:Connect(function(p) found[p] = nil cooldown[p] = nil end)

-- loop das portas: abre se algum jogador estiver a menos de 11 studs
while true do
	local roots = {}
	for _, p in Players:GetPlayers() do
		local r = getRoot(p)
		if r then table.insert(roots, r.Position) end
	end
	for _, d in doors do
		local near = false
		for _, pos in roots do
			if (pos - d.center).Magnitude < 11 then near = true break end
		end
		setDoor(d, near)
	end
	task.wait(0.2)
end
