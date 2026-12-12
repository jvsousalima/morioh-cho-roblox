--!strict
-- Bueiros: ProximityPrompt em peças com a tag SewerEntrance (desce) e SewerExit (sobe).
-- O destino fica no atributo "Target" (Vector3) da peça. O servidor valida a distância.
local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")

local COOLDOWN = 1.5
local lastUse: { [Player]: number } = {}

local function hook(part: Instance)
	if not part:IsA("BasePart") then
		return
	end
	local prompt = part:FindFirstChildWhichIsA("ProximityPrompt")
	if not prompt then
		return
	end
	prompt.Triggered:Connect(function(player: Player)
		local now = os.clock()
		if (lastUse[player] or 0) + COOLDOWN > now then
			return
		end
		local target = part:GetAttribute("Target")
		local char = player.Character
		local root = char and char:FindFirstChild("HumanoidRootPart")
		if typeof(target) ~= "Vector3" or not root or not root:IsA("BasePart") then
			return
		end
		if (root.Position - part.Position).Magnitude > prompt.MaxActivationDistance + 6 then
			return
		end
		lastUse[player] = now
		char:PivotTo(CFrame.new(target + Vector3.new(0, 3, 0)))
	end)
end

for _, tag in { "SewerEntrance", "SewerExit" } do
	for _, p in CollectionService:GetTagged(tag) do
		hook(p)
	end
	CollectionService:GetInstanceAddedSignal(tag):Connect(hook)
end

Players.PlayerRemoving:Connect(function(p)
	lastUse[p] = nil
end)
