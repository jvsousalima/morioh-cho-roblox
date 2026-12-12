--!strict
-- Café Luna (kissaten): pedidos com o Mestre e a vitrola.
--   CafeMaster    torso do garçom com prompt "Pedir" → cliente abre cardápio → servidor entrega um Tool.
--   RecordPlayer  armário da vitrola com prompt "Tocar disco" (Sound "Music"); troca de disco a cada toque.
local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Players = game:GetService("Players")
local Debris = game:GetService("Debris")

local remotes = Instance.new("Folder")
remotes.Name = "CafeRemotes"
local openMenu = Instance.new("RemoteEvent")
openMenu.Name = "OpenMenu"
openMenu.Parent = remotes
local order = Instance.new("RemoteEvent")
order.Name = "Order" -- cliente → servidor (itemId)
order.Parent = remotes
local say = Instance.new("RemoteEvent")
say.Name = "Say" -- servidor → cliente (text, who)
say.Parent = remotes
remotes.Parent = ReplicatedStorage

local MAX_DIST = 16
local lastOrder: { [Player]: number } = {}
Players.PlayerRemoving:Connect(function(p)
	lastOrder[p] = nil
end)

type Item = { name: string, color: Color3, liquid: Color3?, kind: string, sips: number, line: string }
local MENU: { [string]: Item } = {
	coffee = { name = "Café blend", color = Color3.fromHex("F4F4F0"), liquid = Color3.fromHex("3A2214"), kind = "cup", sips = 4, line = "Amargo na medida. Dá pra sentir a coragem subindo." },
	tea = { name = "Chá preto", color = Color3.fromHex("F4F4F0"), liquid = Color3.fromHex("9A4A1E"), kind = "cup", sips = 4, line = "Chá inglês de verdade. Um cavalheiro aprovaria." },
	soda = { name = "Cream soda", color = Color3.fromHex("BFE8D0"), liquid = Color3.fromHex("5FD08A"), kind = "glass", sips = 5, line = "Verde-melão com sorvete por cima. Nostalgia pura!" },
	pudding = { name = "Pudim", color = Color3.fromHex("F4F4F0"), liquid = Color3.fromHex("F2C14E"), kind = "plate", sips = 3, line = "Treme igual gelatina. Caramelo perfeito." },
	napolitan = { name = "Napolitan", color = Color3.fromHex("F4F4F0"), liquid = Color3.fromHex("D9542E"), kind = "plate", sips = 5, line = "Espaguete com ketchup e salsicha. Clássico de kissaten." },
}

local function near(plr: Player, part: BasePart, dist: number?): boolean
	local ch = plr.Character
	local root = ch and ch:FindFirstChild("HumanoidRootPart") :: BasePart?
	return root ~= nil and (root.Position - part.Position).Magnitude <= (dist or MAX_DIST)
end

local function makeTool(id: string, it: Item): Tool
	local tool = Instance.new("Tool")
	tool.Name = it.name
	tool.CanBeDropped = false
	tool.RequiresHandle = true
	tool:SetAttribute("CafeItem", id)
	local h = Instance.new("Part")
	h.Name = "Handle"
	h.CanCollide = false
	h.Massless = true
	h.Color = it.color
	h.Material = if it.kind == "glass" then Enum.Material.Glass else Enum.Material.SmoothPlastic
	local fill = Instance.new("Part")
	fill.Name = "Fill"
	fill.CanCollide = false
	fill.Massless = true
	fill.Color = it.liquid or it.color
	if it.kind == "plate" then
		h.Shape = Enum.PartType.Cylinder
		h.Size = Vector3.new(0.12, 1.4, 1.4)
		fill.Size = Vector3.new(0.9, 0.35, 0.9)
		fill.Shape = Enum.PartType.Ball
		tool.GripPos = Vector3.new(0, 0, 0)
		tool.GripRight = Vector3.new(0, 1, 0)
		tool.GripUp = Vector3.new(1, 0, 0)
	else
		h.Shape = Enum.PartType.Cylinder
		h.Size = if it.kind == "glass" then Vector3.new(1.3, 0.6, 0.6) else Vector3.new(0.6, 0.7, 0.7)
		fill.Shape = Enum.PartType.Cylinder
		fill.Size = Vector3.new(0.05, h.Size.Y - 0.08, h.Size.Z - 0.08)
		fill.Transparency = 0
		tool.GripRight = Vector3.new(0, 1, 0)
		tool.GripUp = Vector3.new(1, 0, 0)
	end
	h.Parent = tool
	-- posiciona o recheio por cima e solda
	local topOffset = if it.kind == "plate" then CFrame.new(0.12, 0, 0) else CFrame.new(h.Size.X / 2 - 0.04, 0, 0)
	fill.CFrame = h.CFrame * topOffset
	local weld = Instance.new("WeldConstraint")
	weld.Part0 = h
	weld.Part1 = fill
	weld.Parent = fill
	fill.Parent = tool

	local left = it.sips
	local busy = false
	tool.Activated:Connect(function()
		if busy then
			return
		end
		busy = true
		local ch = tool.Parent
		local plr = ch and Players:GetPlayerFromCharacter(ch)
		left -= 1
		if plr then
			say:FireClient(plr, if left <= 0 then "Acabou! Gochisousama deshita~" else it.line, it.name)
		end
		if left <= 0 then
			task.delay(0.6, function()
				tool:Destroy()
			end)
		end
		task.wait(1.2)
		busy = false
	end)
	return tool
end

-- pedidos
local function hookMaster(inst: Instance)
	if not inst:IsA("BasePart") then
		return
	end
	local pp = inst:FindFirstChildWhichIsA("ProximityPrompt")
	if not pp then
		return
	end
	pp.Triggered:Connect(function(plr)
		if near(plr, inst) then
			openMenu:FireClient(plr, inst)
		end
	end)
end
for _, m in CollectionService:GetTagged("CafeMaster") do
	hookMaster(m)
end
CollectionService:GetInstanceAddedSignal("CafeMaster"):Connect(hookMaster)

order.OnServerEvent:Connect(function(plr: Player, master: unknown, id: unknown)
	if typeof(master) ~= "Instance" or typeof(id) ~= "string" then
		return
	end
	local m = master :: Instance
	if not m:IsA("BasePart") or not CollectionService:HasTag(m, "CafeMaster") or not near(plr, m) then
		return
	end
	local it = MENU[id :: string]
	if not it then
		return
	end
	local now = os.clock()
	if lastOrder[plr] and now - lastOrder[plr] < 3 then
		return
	end
	lastOrder[plr] = now
	-- um pedido por vez: remove pedidos antigos
	local bp = plr:FindFirstChildOfClass("Backpack")
	local ch = plr.Character
	for _, c in { bp, ch } do
		if c then
			for _, t in c:GetChildren() do
				if t:IsA("Tool") and t:GetAttribute("CafeItem") then
					t:Destroy()
				end
			end
		end
	end
	if not bp then
		return
	end
	local tool = makeTool(id :: string, it)
	tool.Parent = bp
	local hum = ch and ch:FindFirstChildOfClass("Humanoid")
	if hum then
		hum:EquipTool(tool)
	end
	say:FireClient(plr, "Hai, " .. it.name .. ". Douzo, aproveite.", "Mestre")
end)

-- vitrola
local DISCS = {
	"rbxassetid://140331368291861", -- jazz de café
	"rbxassetid://136687089974030", -- piano de dia chuvoso
}
local function hookRecord(inst: Instance)
	if not inst:IsA("BasePart") then
		return
	end
	local pp = inst:FindFirstChildWhichIsA("ProximityPrompt")
	local snd = inst:FindFirstChild("Music") :: Sound?
	if not pp or not snd then
		return
	end
	local idx = 0
	local last = 0
	pp.Triggered:Connect(function(plr)
		if not near(plr, inst, 12) or os.clock() - last < 1 then
			return
		end
		last = os.clock()
		idx += 1
		if idx > #DISCS then
			idx = 0
			snd:Stop()
			inst:SetAttribute("Playing", false)
			pp.ActionText = "Tocar disco"
			return
		end
		snd.SoundId = DISCS[idx]
		snd:Play()
		inst:SetAttribute("Playing", true)
		pp.ActionText = if idx < #DISCS then "Trocar disco" else "Parar"
	end)
end
for _, r in CollectionService:GetTagged("RecordPlayer") do
	hookRecord(r)
end
CollectionService:GetInstanceAddedSignal("RecordPlayer"):Connect(hookRecord)

-- só para evitar "unused" do Debris em análises
local _ = Debris
