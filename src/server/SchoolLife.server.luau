--!strict
-- Vida do colégio Shinmori: quadros-negros (texto filtrado), sentar nas carteiras e o sinal da escola.
--   WritableBoard  Part com ProximityPrompt "Escrever" e SurfaceGui.Text → cliente abre caixa de texto.
--   SitPrompt      Seat: ganha um prompt "Sentar".
--   SchoolSpeaker  alto-falante: toca o sinal nos horários de aula (ClockTime 8, 12.5, 16).
local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Players = game:GetService("Players")
local TextService = game:GetService("TextService")
local Lighting = game:GetService("Lighting")

local remotes = Instance.new("Folder")
remotes.Name = "SchoolRemotes"
local openBoard = Instance.new("RemoteEvent")
openBoard.Name = "OpenBoard" -- servidor → cliente (board)
openBoard.Parent = remotes
local writeBoard = Instance.new("RemoteEvent")
writeBoard.Name = "WriteBoard" -- cliente → servidor (board, text)
writeBoard.Parent = remotes
remotes.Parent = ReplicatedStorage

local MAX_DIST = 14
local MAX_LEN = 80
local COOLDOWN = 4
local lastWrite: { [Player]: number } = {}
Players.PlayerRemoving:Connect(function(p)
	lastWrite[p] = nil
end)

local function near(plr: Player, part: BasePart): boolean
	local ch = plr.Character
	local root = ch and ch:FindFirstChild("HumanoidRootPart") :: BasePart?
	return root ~= nil and (root.Position - part.Position).Magnitude <= MAX_DIST
end

------------------------------------------------------------------ quadros
local function hookBoard(b: Instance)
	if not b:IsA("BasePart") then
		return
	end
	local pp = b:FindFirstChildWhichIsA("ProximityPrompt")
	if not pp then
		return
	end
	pp.Triggered:Connect(function(plr)
		if near(plr, b) then
			openBoard:FireClient(plr, b)
		end
	end)
end
for _, b in CollectionService:GetTagged("WritableBoard") do
	hookBoard(b)
end
CollectionService:GetInstanceAddedSignal("WritableBoard"):Connect(hookBoard)

writeBoard.OnServerEvent:Connect(function(plr: Player, b: unknown, text: unknown)
	if typeof(b) ~= "Instance" or typeof(text) ~= "string" then
		return
	end
	local board = b :: Instance
	if not board:IsA("BasePart") or not CollectionService:HasTag(board, "WritableBoard") then
		return
	end
	if not near(plr, board) then
		return
	end
	local now = os.clock()
	if lastWrite[plr] and now - lastWrite[plr] < COOLDOWN then
		return
	end
	lastWrite[plr] = now
	local raw = string.sub(text :: string, 1, MAX_LEN)
	local ok, filtered = pcall(function()
		local res = TextService:FilterStringAsync(raw, plr.UserId, Enum.TextFilterContext.PublicChat)
		return res:GetNonChatStringForBroadcastAsync()
	end)
	if not ok then
		return -- sem filtro, nada aparece
	end
	local sg = board:FindFirstChildWhichIsA("SurfaceGui")
	local lbl = sg and sg:FindFirstChild("Text")
	if lbl and lbl:IsA("TextLabel") then
		lbl.Text = filtered :: string
	end
end)

------------------------------------------------------------------ sentar
local function hookSeat(s: Instance)
	if not s:IsA("Seat") or s:FindFirstChild("SitPP") then
		return
	end
	local pp = Instance.new("ProximityPrompt")
	pp.Name = "SitPP"
	pp.ActionText = "Sentar"
	pp.ObjectText = ""
	pp.MaxActivationDistance = 5
	pp.RequiresLineOfSight = false
	pp.Style = Enum.ProximityPromptStyle.Default
	pp.Parent = s
	pp.Triggered:Connect(function(plr)
		local ch = plr.Character
		local hum = ch and ch:FindFirstChildOfClass("Humanoid")
		if hum and hum.Health > 0 and not s.Occupant and near(plr, s) then
			s:Sit(hum)
		end
	end)
	s:GetPropertyChangedSignal("Occupant"):Connect(function()
		pp.Enabled = s.Occupant == nil
	end)
end
for _, s in CollectionService:GetTagged("SitPrompt") do
	hookSeat(s)
end
CollectionService:GetInstanceAddedSignal("SitPrompt"):Connect(hookSeat)

------------------------------------------------------------------ sinal
local BELL_ID = "rbxassetid://71475144167688"
local BELL_TIMES = { 8, 12.5, 16 }

local function ringBell()
	for _, spk in CollectionService:GetTagged("SchoolSpeaker") do
		if spk:IsA("BasePart") then
			local snd = spk:FindFirstChild("Bell") :: Sound?
			if not snd then
				local n = Instance.new("Sound")
				n.Name = "Bell"
				n.SoundId = BELL_ID
				n.Volume = 0.6
				n.RollOffMode = Enum.RollOffMode.InverseTapered
				n.RollOffMinDistance = 12
				n.RollOffMaxDistance = 140
				n.Parent = spk
				snd = n
			end
			(snd :: Sound):Play()
		end
	end
end

task.spawn(function()
	local last = Lighting.ClockTime
	while true do
		task.wait(1)
		local now = Lighting.ClockTime
		for _, t in BELL_TIMES do
			local crossed = if now >= last then (last < t and now >= t) else (last < t or now >= t)
			if crossed then
				ringBell()
				break
			end
		end
		last = now
	end
end)
