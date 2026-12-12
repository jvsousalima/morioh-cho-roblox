--!strict
-- Script Principal do Cliente (StarterPlayer > StarterPlayerScripts > Client)

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local GameConfig = require(ReplicatedStorage:WaitForChild("Common"):WaitForChild("GameConfig"))

print(string.format("[%s] Cliente carregado com sucesso! (v%s)", GameConfig.GameName, GameConfig.Version))
