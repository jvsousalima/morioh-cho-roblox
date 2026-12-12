--!strict
-- Qualidade gráfica: Normal / Leve (celular entra no Leve sozinho; botão troca).
-- Tag "NearOnly": peças e fios (Beam) que só aparecem perto do jogador.
-- Tag "Outline": contornos; no modo Leve somem de longe.
local Players = game:GetService("Players")
local CollectionService = game:GetService("CollectionService")
local UserInputService = game:GetService("UserInputService")
local Lighting = game:GetService("Lighting")
local player = Players.LocalPlayer
local NEAR_ONLY_RADIUS = 240
local OUTLINE_RADIUS_LIGHT = 260
local TICK = 0.5
local isMobile = UserInputService.TouchEnabled and not UserInputService.KeyboardEnabled
local light = isMobile
player:SetAttribute("GfxLight", light)

type Entry = { inst: Instance, radius: () -> number?, hidden: boolean }
local entries: { [Instance]: Entry } = {}

local function outlineRadius(): number?
	return if light then OUTLINE_RADIUS_LIGHT else nil
end
local function nearRadius(): number?
	return if light then NEAR_ONLY_RADIUS * 0.65 else NEAR_ONLY_RADIUS
end

local function posOf(inst: Instance): Vector3?
	if inst:IsA("BasePart") then
		return inst.Position
	elseif inst:IsA("Beam") then
		local a = inst.Attachment0
		return if a then a.WorldPosition else nil
	end
	return nil
end

local function apply(e: Entry, hidden: boolean)
	if e.hidden == hidden then
		return
	end
	e.hidden = hidden
	local inst = e.inst
	if inst:IsA("BasePart") then
		inst.LocalTransparencyModifier = if hidden then 1 else 0
	elseif inst:IsA("Beam") then
		inst.Enabled = not hidden
	end
end

local function track(tag: string, radius: () -> number?)
	local function add(inst: Instance)
		if inst:IsA("BasePart") or inst:IsA("Beam") then
			local e: Entry = { inst = inst, radius = radius, hidden = false }
			entries[inst] = e
			if inst:IsA("Beam") then
				-- fios começam escondidos até o laço medir a distância
				e.hidden = false
				apply(e, true)
			end
		end
	end
	for _, inst in CollectionService:GetTagged(tag) do
		add(inst)
	end
	CollectionService:GetInstanceAddedSignal(tag):Connect(add)
	CollectionService:GetInstanceRemovedSignal(tag):Connect(function(inst)
		entries[inst] = nil
	end)
end
track("NearOnly", nearRadius)
track("Outline", outlineRadius)

local function applyLighting()
	Lighting.GlobalShadows = not light
end

local gui = Instance.new("ScreenGui")
gui.Name = "QualityGui"
gui.ResetOnSpawn = false
local btn = Instance.new("TextButton")
btn.AnchorPoint = Vector2.new(0, 1)
btn.Position = UDim2.new(0, 12, 1, -12)
btn.Size = UDim2.fromOffset(150, 34)
btn.BackgroundColor3 = Color3.fromRGB(30, 26, 36)
btn.BackgroundTransparency = 0.25
btn.TextColor3 = Color3.new(1, 1, 1)
btn.Font = Enum.Font.GothamBold
btn.TextSize = 14
local corner = Instance.new("UICorner")
corner.CornerRadius = UDim.new(0, 8)
corner.Parent = btn
btn.Parent = gui
gui.Parent = player:WaitForChild("PlayerGui")

local function refreshButton()
	btn.Text = if light then "Gráfico: Leve" else "Gráfico: Normal"
end
btn.Activated:Connect(function()
	light = not light
	player:SetAttribute("GfxLight", light)
	refreshButton()
	applyLighting()
end)
refreshButton()
applyLighting()

-- Tag "AreaLabel" (BillboardGui com nome do lugar): só entre LABEL_MIN e LABEL_MAX studs.
-- Perto demais some, para não cobrir a tela nem brigar com as placas.
local LABEL_MIN, LABEL_MAX = 80, 450
local labels: { [BillboardGui]: true } = {}
local function addLabel(inst: Instance)
	if inst:IsA("BillboardGui") then
		labels[inst] = true
		inst.Enabled = false
	end
end
for _, inst in CollectionService:GetTagged("AreaLabel") do
	addLabel(inst)
end
CollectionService:GetInstanceAddedSignal("AreaLabel"):Connect(addLabel)
CollectionService:GetInstanceRemovedSignal("AreaLabel"):Connect(function(inst)
	labels[inst :: BillboardGui] = nil
end)

task.spawn(function()
	while true do
		local cam = workspace.CurrentCamera
		if cam then
			local p = cam.CFrame.Position
			for gui in labels do
				local adornee = gui.Adornee or gui.Parent
				if gui.Parent == nil then
					labels[gui] = nil
				elseif adornee and adornee:IsA("BasePart") then
					local d = (adornee.Position - p).Magnitude
					gui.Enabled = d >= LABEL_MIN and d <= LABEL_MAX
				end
			end
		end
		task.wait(TICK)
	end
end)

task.spawn(function()
	while true do
		local cam = workspace.CurrentCamera
		if cam then
			local p = cam.CFrame.Position
			local n = 0
			for inst, e in entries do
				if inst.Parent == nil then
					entries[inst] = nil
				else
					local r = e.radius()
					local pos = posOf(inst)
					if r == nil or pos == nil then
						apply(e, false)
					else
						apply(e, (pos - p).Magnitude > r)
					end
				end
				n += 1
				if n % 1500 == 0 then
					task.wait()
				end
			end
		end
		task.wait(TICK)
	end
end)

-- modo Leve: desliga partículas decorativas (pétalas, névoa do cemitério, incenso).
-- O servidor liga a névoa à noite; este laço reaplica o corte localmente (lista em cache, sem varrer o mapa).
local decor: { ParticleEmitter } = {}
local function isDecor(d: Instance): boolean
	return d:IsA("ParticleEmitter") and (d.Name == "Petals" or d.Name == "Mist" or (d.Parent ~= nil and d.Parent.Name == "IncenseTip"))
end
task.spawn(function()
	task.wait(8)
	for _, d in workspace:GetDescendants() do
		if isDecor(d) then
			table.insert(decor, d :: ParticleEmitter)
		end
	end
	workspace.DescendantAdded:Connect(function(d)
		if isDecor(d) then
			table.insert(decor, d :: ParticleEmitter)
		end
	end)
	while true do
		for _, e in decor do
			if light then
				if e.Enabled then
					e:SetAttribute("LightOff", true)
					e.Enabled = false
				end
			elseif e:GetAttribute("LightOff") then
				e:SetAttribute("LightOff", nil)
				e.Enabled = e.Name ~= "Mist" or (Lighting.ClockTime >= 18.5 or Lighting.ClockTime < 5.5)
			end
		end
		task.wait(2)
	end
end)
