--!strict
-- Script Principal do Servidor (ServerScriptService > Server)

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local GameConfig = require(ReplicatedStorage:WaitForChild("Common"):WaitForChild("GameConfig"))

print(string.format("[%s] Servidor iniciado com sucesso! (v%s)", GameConfig.GameName, GameConfig.Version))
