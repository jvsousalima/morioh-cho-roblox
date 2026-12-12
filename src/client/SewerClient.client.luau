--!strict
-- Iluminação do esgoto (abaixo de Y = -24): um pouco escura, com neblina esverdeada leve.
-- Com Atmosphere presente, Lighting.Fog* é ignorado; a neblina vem da Atmosphere.
local Players = game:GetService("Players")
local Lighting = game:GetService("Lighting")
local TweenService = game:GetService("TweenService")

local SEWER_Y = -24
local TWEEN = TweenInfo.new(0.8)
local player = Players.LocalPlayer
local inside = false
local saved: { [string]: any } = {}
local savedAtmo: { [string]: any } = {}

local SEWER_LIGHT = {
	Ambient = Color3.fromRGB(46, 54, 46),
	OutdoorAmbient = Color3.fromRGB(38, 46, 38),
	Brightness = 0.4,
	ExposureCompensation = -0.1,
}

local SEWER_ATMO = {
	Density = 0.42,
	Offset = 0,
	Color = Color3.fromRGB(96, 124, 92),
	Decay = Color3.fromRGB(52, 74, 50),
	Glare = 0,
	Haze = 1.2,
}

local function setInside(v: boolean)
	if v == inside then
		return
	end
	inside = v
	local atmo = Lighting:FindFirstChildWhichIsA("Atmosphere")
	if v then
		for k in SEWER_LIGHT do
			saved[k] = (Lighting :: any)[k]
		end
		if atmo then
			for k in SEWER_ATMO do
				savedAtmo[k] = (atmo :: any)[k]
			end
		end
	end
	TweenService:Create(Lighting, TWEEN, if v then SEWER_LIGHT else saved):Play()
	if atmo then
		TweenService:Create(atmo, TWEEN, if v then SEWER_ATMO else savedAtmo):Play()
	end
end

while true do
	task.wait(0.3)
	local char = player.Character
	local root = char and char:FindFirstChild("HumanoidRootPart")
	if root and root:IsA("BasePart") then
		setInside(root.Position.Y < SEWER_Y)
	end
end
