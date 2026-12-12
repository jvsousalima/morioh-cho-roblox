--!strict
-- Cemitério da Colina: fantasmas só à noite, lanternas/névoa noturnas, túmulos trancados até zerar o jogo
-- e a cripta secreta. A liberação usa o atributo de jogador "ZerouJogo" (true quando o jogo for zerado).
--   NightGhost   Model: aparece à noite (prompt "Ouvir" via IxToast).
--   NightLight   PointLight ligada à noite.   NightMist   ParticleEmitter ligado à noite.
--   LockedTomb   tampa do túmulo: abre para quem zerou; dispara ServerStorage.CemeteryEvents.TombOpened.
--   CryptDoor    porta da cripta: valida e manda o cliente abrir a passagem só para ele.
local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")
local Players = game:GetService("Players")
local Lighting = game:GetService("Lighting")
local TweenService = game:GetService("TweenService")

local remotes = Instance.new("Folder")
remotes.Name = "CemeteryRemotes"
local openCrypt = Instance.new("RemoteEvent")
openCrypt.Name = "OpenCrypt"
openCrypt.Parent = remotes
remotes.Parent = ReplicatedStorage

-- gancho de recompensa (traje + stand): outros sistemas escutam TombOpened(player, tombId, reward)
local events = ServerStorage:FindFirstChild("CemeteryEvents") or Instance.new("Folder")
events.Name = "CemeteryEvents"
events.Parent = ServerStorage
local tombOpened = events:FindFirstChild("TombOpened") :: BindableEvent? or Instance.new("BindableEvent")
tombOpened.Name = "TombOpened"
tombOpened.Parent = events

local function finished(plr: Player): boolean
	return plr:GetAttribute("ZerouJogo") == true
end

local function near(plr: Player, part: BasePart, dist: number): boolean
	local ch = plr.Character
	local root = ch and ch:FindFirstChild("HumanoidRootPart") :: BasePart?
	return root ~= nil and (root.Position - part.Position).Magnitude <= dist
end

------------------------------------------------------------------ dia / noite
local function setGhost(g: Instance, visible: boolean)
	for _, d in g:GetDescendants() do
		if d:IsA("BasePart") then
			if d:GetAttribute("BaseT") == nil then
				d:SetAttribute("BaseT", d.Transparency)
			end
			d.Transparency = if visible then (d:GetAttribute("BaseT") :: number) else 1
			d.CanQuery = visible
		elseif d:IsA("ProximityPrompt") then
			d.Enabled = visible
		elseif d:IsA("Light") then
			d.Enabled = visible
		end
	end
end

local isNight: boolean? = nil
local function apply(night: boolean)
	for _, g in CollectionService:GetTagged("NightGhost") do
		setGhost(g, night)
	end
	for _, l in CollectionService:GetTagged("NightLight") do
		if l:IsA("Light") then
			l.Enabled = night
		end
	end
	for _, e in CollectionService:GetTagged("NightMist") do
		if e:IsA("ParticleEmitter") then
			e.Enabled = night
		end
	end
end

-- prompts dos fantasmas são criados pelo Interactables (IxToast); espera um pouco e aplica
task.spawn(function()
	task.wait(3)
	while true do
		local t = Lighting.ClockTime
		local night = t >= 18.5 or t < 5.5
		if night ~= isNight then
			isNight = night
			apply(night)
		end
		task.wait(3)
	end
end)
CollectionService:GetInstanceAddedSignal("NightGhost"):Connect(function(g)
	task.wait(1)
	setGhost(g, isNight == true)
end)

------------------------------------------------------------------ túmulos
local opening: { [BasePart]: boolean } = {}
local function hookLid(lid: Instance)
	if not lid:IsA("BasePart") then
		return
	end
	local pp = lid:FindFirstChildWhichIsA("ProximityPrompt")
	if not pp then
		return
	end
	local home = lid.CFrame
	pp.Triggered:Connect(function(plr)
		if not finished(plr) or not near(plr, lid, 12) or opening[lid] then
			return
		end
		opening[lid] = true
		local id = lid:GetAttribute("TombId") :: string? or "?"
		local key = "Tomb_" .. id
		local first = plr:GetAttribute(key) ~= true
		plr:SetAttribute(key, true)
		TweenService:Create(lid, TweenInfo.new(1.6, Enum.EasingStyle.Quad), { CFrame = home * CFrame.new(0, 0.2, 2.6) }):Play()
		if first then
			tombOpened:Fire(plr, id, lid:GetAttribute("Reward"))
		end
		task.delay(25, function()
			TweenService:Create(lid, TweenInfo.new(1.6), { CFrame = home }):Play()
			task.wait(1.7)
			opening[lid] = nil
		end)
	end)
end
for _, l in CollectionService:GetTagged("LockedTomb") do
	hookLid(l)
end
CollectionService:GetInstanceAddedSignal("LockedTomb"):Connect(hookLid)

------------------------------------------------------------------ cripta
-- a cripta só abre depois de abrir TODOS os outros túmulos
local function allTombsOpen(plr: Player): boolean
	for _, lid in CollectionService:GetTagged("LockedTomb") do
		local id = lid:GetAttribute("TombId")
		if id and plr:GetAttribute("Tomb_" .. tostring(id)) ~= true then
			return false
		end
	end
	return true
end
local function hookCrypt(door: Instance)
	if not door:IsA("BasePart") then
		return
	end
	local pp = door:FindFirstChildWhichIsA("ProximityPrompt")
	if not pp then
		return
	end
	pp.Triggered:Connect(function(plr)
		if finished(plr) and allTombsOpen(plr) and near(plr, door, 10) then
			openCrypt:FireClient(plr, door)
			if plr:GetAttribute("Tomb_dyo") ~= true then
				plr:SetAttribute("Tomb_dyo", true)
				tombOpened:Fire(plr, "dyo", "Segredo: o prisioneiro do morro")
			end
		end
	end)
end
for _, d in CollectionService:GetTagged("CryptDoor") do
	hookCrypt(d)
end
CollectionService:GetInstanceAddedSignal("CryptDoor"):Connect(hookCrypt)

Players.PlayerAdded:Connect(function(plr)
	-- o jogo ainda não tem final: o atributo começa falso (o painel admin pode ligar para testes)
	if plr:GetAttribute("ZerouJogo") == nil then
		plr:SetAttribute("ZerouJogo", false)
	end
end)
