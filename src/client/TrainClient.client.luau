--!strict
-- Trem local (cliente): 3 carros que percorrem a ferrovia inteira, param na estação Shinmori,
-- abrem as portas, tocam o sino e o anúncio, e partem. Todos os jogadores veem o mesmo horário
-- porque a posição sai de workspace:GetServerTimeNow().
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local cfg = ReplicatedStorage:WaitForChild("TrainPath", 30)
if not cfg then
	return
end
local player = Players.LocalPlayer

------------------------------------------------------------------ caminho
local N = cfg:GetAttribute("N") :: number
local pts: { Vector3 } = {}
for i = 1, N do
	pts[i] = cfg:GetAttribute("P" .. i) :: Vector3
end
local cum: { number } = { 0 }
for i = 2, N do
	cum[i] = cum[i - 1] + (pts[i] - pts[i - 1]).Magnitude
end
local TOTAL = cum[N]
local station = cfg:GetAttribute("Station") :: Vector3

local function posAt(s: number): Vector3
	if s <= 0 then
		local d = (pts[2] - pts[1]).Unit
		return pts[1] + d * s
	elseif s >= TOTAL then
		local d = (pts[N] - pts[N - 1]).Unit
		return pts[N] + d * (s - TOTAL)
	end
	local lo, hi = 1, N
	while hi - lo > 1 do
		local m = (lo + hi) // 2
		if cum[m] <= s then
			lo = m
		else
			hi = m
		end
	end
	local f = (s - cum[lo]) / (cum[hi] - cum[lo])
	return pts[lo]:Lerp(pts[hi], f)
end

-- arco do ponto mais próximo da estação
local sStation = 0
do
	local best = math.huge
	for i = 1, N - 1 do
		local a, b = pts[i], pts[i + 1]
		local ab = b - a
		local t = math.clamp((station - a):Dot(ab) / ab:Dot(ab), 0, 1)
		local d = (a + ab * t - station).Magnitude
		if d < best then
			best = d
			sStation = cum[i] + ab.Magnitude * t
		end
	end
end

------------------------------------------------------------------ horário
local CAR_L = 62
local GAP = 2
local CARS = 3
local TRAIN_L = CARS * CAR_L + (CARS - 1) * GAP
local V = 70 -- studs/s
local A = 8 -- studs/s²
local BRAKE_D = V * V / (2 * A)
local BRAKE_T = V / A
local DWELL = 24
local START_U = -TRAIN_L - 60
local END_U = TOTAL + TRAIN_L + 60

-- u = distância percorrida pela frente do trem no sentido do trajeto
local function uStopFor(dir: number): number
	local s = if dir == 1 then sStation else TOTAL - sStation
	return s + TRAIN_L / 2
end
local function runTimes(dir: number)
	local uStop = uStopFor(dir)
	local d1 = uStop - START_U
	local t1 = (d1 - BRAKE_D) / V + BRAKE_T
	local d3 = END_U - uStop
	local t3 = BRAKE_T + (d3 - BRAKE_D) / V
	return uStop, t1, t3
end
local _, t1a, t3a = runTimes(1)
local _, t1b, t3b = runTimes(-1)
local PERIOD = math.ceil(math.max(t1a + t3a, t1b + t3b) + DWELL + 30)

-- devolve: s da frente, direção, fase ("run"/"brake"/"stop"/"accel"/"off"), tempo na parada
local function state(now: number)
	local cycle = math.floor(now / PERIOD)
	local t = now - cycle * PERIOD
	local dir = if cycle % 2 == 0 then 1 else -1
	local uStop, t1, t3 = runTimes(dir)
	local u: number
	local phase: string
	local tStop = -1
	if t < t1 - BRAKE_T then
		u = START_U + V * t
		phase = "run"
	elseif t < t1 then
		local tb = t - (t1 - BRAKE_T)
		u = uStop - BRAKE_D + V * tb - 0.5 * A * tb * tb
		phase = "brake"
	elseif t < t1 + DWELL then
		u = uStop
		phase = "stop"
		tStop = t - t1
	elseif t < t1 + DWELL + t3 then
		local ta = t - t1 - DWELL
		if ta < BRAKE_T then
			u = uStop + 0.5 * A * ta * ta
			phase = "accel"
		else
			u = uStop + BRAKE_D + V * (ta - BRAKE_T)
			phase = "run"
		end
	else
		u = END_U
		phase = "off"
	end
	local s = if dir == 1 then u else TOTAL - u
	return s, dir, phase, tStop, cycle
end

------------------------------------------------------------------ modelo
local COL = {
	body = Color3.fromRGB(242, 238, 226),
	skirt = Color3.fromRGB(70, 74, 82),
	win = Color3.fromRGB(40, 58, 85),
	green = Color3.fromRGB(63, 163, 107),
	orange = Color3.fromRGB(240, 140, 50),
	roof = Color3.fromRGB(150, 156, 164),
	door = Color3.fromRGB(205, 210, 216),
	dark = Color3.fromRGB(35, 38, 44),
}

type PartDef = { part: BasePart, off: CFrame, door: number?, doorZ: number? }
type Car = { model: Model, parts: { PartDef } }

local trainFolder = Instance.new("Folder")
trainFolder.Name = "LocalTrain"

local function mk(car: Car, name: string, color: Color3, size: Vector3, off: CFrame, mat: Enum.Material?, extra: { [string]: any }?): BasePart
	local p = Instance.new("Part")
	p.Name = name
	p.Anchored = true
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	p.CastShadow = false
	p.Size = size
	p.Color = color
	p.Material = mat or Enum.Material.SmoothPlastic
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	p.Parent = car.model
	local def: PartDef = { part = p, off = off }
	if extra then
		def.door = extra.door
		def.doorZ = extra.doorZ
	end
	table.insert(car.parts, def)
	return p
end

local function cabSign(p: BasePart, text: string)
	local sg = Instance.new("SurfaceGui")
	sg.Face = Enum.NormalId.Front
	sg.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	sg.PixelsPerStud = 25
	sg.LightInfluence = 0
	local t = Instance.new("TextLabel")
	t.Size = UDim2.fromScale(1, 1)
	t.BackgroundTransparency = 1
	t.TextScaled = true
	t.Font = Enum.Font.Code
	t.TextColor3 = Color3.fromRGB(255, 170, 60)
	t.Text = text
	t.Parent = sg
	sg.Parent = p
end

local function buildCar(index: number): Car
	local m = Instance.new("Model")
	m.Name = "Car" .. index
	local car: Car = { model = m, parts = {} }
	local L = CAR_L
	mk(car, "Body", COL.body, Vector3.new(9.6, 9.0, L), CFrame.new(0, 7.3, 0))
	mk(car, "Skirt", COL.skirt, Vector3.new(9.0, 1.6, L - 8), CFrame.new(0, 2.4, 0))
	mk(car, "Windows", COL.win, Vector3.new(9.75, 3.0, L - 6), CFrame.new(0, 8.8, 0), Enum.Material.Glass, nil).Reflectance = 0.25
	mk(car, "StripeG", COL.green, Vector3.new(9.8, 0.7, L), CFrame.new(0, 5.4, 0))
	mk(car, "StripeO", COL.orange, Vector3.new(9.8, 0.35, L), CFrame.new(0, 6.1, 0))
	mk(car, "Roof", COL.roof, Vector3.new(9.0, 0.9, L - 1), CFrame.new(0, 12.2, 0))
	mk(car, "RoofTop", COL.roof, Vector3.new(7.0, 0.5, L - 4), CFrame.new(0, 12.8, 0))
	for _, z in { -L / 4, L / 4 } do
		mk(car, "AC", COL.door, Vector3.new(4, 1.2, 6), CFrame.new(0, 13.4, z))
	end
	for _, z in { -(L / 2 - 10), L / 2 - 10 } do
		mk(car, "Bogie", COL.dark, Vector3.new(7.4, 1.8, 10), CFrame.new(0, 1.1, z))
	end
	-- portas (3 por lado, folha dupla deslizante)
	for _, side in { -1, 1 } do
		for _, zc in { -L / 3, 0, L / 3 } do
			for _, half in { -1, 1 } do
				local z = zc + half * 1.15
				local d = mk(car, "Door", COL.door, Vector3.new(0.3, 6.6, 2.25), CFrame.new(side * 4.86, 6.2, z), nil, { door = side, doorZ = half })
				d.Material = Enum.Material.Metal
				mk(car, "DoorWin", COL.win, Vector3.new(0.32, 2.4, 1.4), CFrame.new(side * 4.87, 7.8, z), Enum.Material.Glass, { door = side, doorZ = half })
			end
		end
	end
	-- cabines nas duas pontas externas
	local ends = {}
	if index == 1 then
		table.insert(ends, -1)
	end
	if index == CARS then
		table.insert(ends, 1)
	end
	for _, e in ends do
		local zf = e * (L / 2 + 0.15)
		local face = CFrame.new(0, 0, zf) * (if e == -1 then CFrame.identity else CFrame.Angles(0, math.pi, 0))
		mk(car, "Nose", COL.body, Vector3.new(9.6, 9.0, 0.3), face * CFrame.new(0, 7.3, 0))
		mk(car, "Windshield", COL.dark, Vector3.new(8.0, 3.2, 0.35), face * CFrame.new(0, 9.2, -0.05), Enum.Material.Glass, nil).Reflectance = 0.3
		local dest = mk(car, "Dest", Color3.fromRGB(20, 20, 20), Vector3.new(5.0, 1.0, 0.38), face * CFrame.new(0, 11.4, -0.06))
		cabSign(dest, "普通 SHINMORI")
		for _, sx in { -1, 1 } do
			local hl = mk(car, "Headlight", Color3.fromRGB(255, 250, 220), Vector3.new(1.0, 0.6, 0.4), face * CFrame.new(sx * 3.3, 4.6, -0.08), Enum.Material.Neon)
			hl.Shape = Enum.PartType.Block
		end
		mk(car, "NoseStripe", COL.green, Vector3.new(9.6, 0.7, 0.36), face * CFrame.new(0, 5.4, -0.04))
	end
	if index == 2 then
		mk(car, "PantoBase", COL.dark, Vector3.new(3, 0.3, 3), CFrame.new(0, 13.2, 0))
		mk(car, "PantoArm", COL.dark, Vector3.new(0.2, 0.2, 5), CFrame.new(0, 14.6, 0) * CFrame.Angles(math.rad(35), 0, 0))
		mk(car, "PantoTop", COL.dark, Vector3.new(5, 0.2, 0.4), CFrame.new(0, 15.9, 1.4))
	end
	m.Parent = trainFolder
	return car
end

local cars: { Car } = {}
for i = 1, CARS do
	cars[i] = buildCar(i)
end
local allParts: { BasePart } = {}
for _, c in cars do
	for _, d in c.parts do
		table.insert(allParts, d.part)
	end
end

-- som do trem andando (no 1º carro)
local rumble = Instance.new("Sound")
rumble.SoundId = "rbxassetid://5699865884"
rumble.Looped = true
rumble.Volume = 0
rumble.RollOffMode = Enum.RollOffMode.Linear
rumble.RollOffMinDistance = 30
rumble.RollOffMaxDistance = 380
rumble.Parent = cars[1].model:FindFirstChild("Body")

-- sons da estação (presos à plataforma)
local stnPart = Instance.new("Part")
stnPart.Name = "StationSpeaker"
stnPart.Anchored = true
stnPart.CanCollide = false
stnPart.CanQuery = false
stnPart.CanTouch = false
stnPart.Transparency = 1
stnPart.Size = Vector3.new(1, 1, 1)
stnPart.Position = station + Vector3.new(0, 18, 0)
stnPart.Parent = workspace
local function snd(id: string, vol: number, maxD: number): Sound
	local s = Instance.new("Sound")
	s.SoundId = id
	s.Volume = vol
	s.RollOffMode = Enum.RollOffMode.Linear
	s.RollOffMinDistance = 40
	s.RollOffMaxDistance = maxD
	s.Parent = stnPart
	return s
end
local arrive = snd("rbxassetid://9116330693", 0.55, 420)
local chime = snd("rbxassetid://84108988867664", 0.9, 360)

-- legenda do anúncio
local gui = Instance.new("ScreenGui")
gui.Name = "StationAnnounce"
gui.ResetOnSpawn = false
gui.IgnoreGuiInset = true
local lbl = Instance.new("TextLabel")
lbl.AnchorPoint = Vector2.new(0.5, 0)
lbl.Position = UDim2.new(0.5, 0, 0, 70)
lbl.Size = UDim2.new(0.6, 0, 0, 44)
lbl.BackgroundColor3 = Color3.fromRGB(20, 26, 40)
lbl.BackgroundTransparency = 0.25
lbl.TextColor3 = Color3.fromRGB(255, 225, 150)
lbl.Font = Enum.Font.GothamBold
lbl.TextScaled = true
lbl.Visible = false
local corner = Instance.new("UICorner")
corner.CornerRadius = UDim.new(0, 10)
corner.Parent = lbl
local pad = Instance.new("UIPadding")
pad.PaddingLeft = UDim.new(0, 12)
pad.PaddingRight = UDim.new(0, 12)
pad.PaddingTop = UDim.new(0, 6)
pad.PaddingBottom = UDim.new(0, 6)
pad.Parent = lbl
lbl.Parent = gui
gui.Parent = player:WaitForChild("PlayerGui")

local DESTS = { "Porto Shinmori", "Monte das Uvas", "Cabo Estrela", "Estação Central (S-City)" }
local function nearStation(): boolean
	local ch = player.Character
	local r = ch and ch:FindFirstChild("HumanoidRootPart")
	return r ~= nil and r:IsA("BasePart") and (r.Position - station).Magnitude < 260
end
local function announce(text: string, secs: number)
	if not nearStation() then
		return
	end
	lbl.Text = text
	lbl.Visible = true
	task.delay(secs, function()
		if lbl.Text == text then
			lbl.Visible = false
		end
	end)
end

------------------------------------------------------------------ laço
local visible = false
local lastCycle, saidApproach, saidDoors, saidDepart = -1, false, false, false
local cframes: { CFrame } = table.create(#allParts)
local DOOR_OPEN = 2.2

RunService.Heartbeat:Connect(function()
	local now = workspace:GetServerTimeNow()
	local s, dir, phase, tStop, cycle = state(now)
	if cycle ~= lastCycle then
		lastCycle = cycle
		saidApproach, saidDoors, saidDepart = false, false, false
	end
	local dest = DESTS[cycle % #DESTS + 1]
	-- eventos da estação
	if phase == "run" or phase == "brake" then
		local _, t1 = runTimes(dir)
		local tCycle = now - cycle * PERIOD
		if not saidApproach and t1 - tCycle < 14 then
			saidApproach = true
			arrive.TimePosition = 0
			arrive:Play()
			announce("まもなく 1番線に 電車が まいります — O trem para " .. dest .. " está chegando. Afaste-se da faixa amarela.", 8)
		end
	end
	if phase == "stop" and tStop > 2 and not saidDoors then
		saidDoors = true
		chime:Play()
		announce("新森 Shinmori · 新森 Shinmori — Portas abrindo. Bem-vindo à cidade tranquila.", 6)
	end
	if phase == "stop" and tStop > DWELL - 4 and not saidDepart then
		saidDepart = true
		chime:Play()
		announce("ドアが しまります — Portas fechando. Próxima parada: " .. dest .. ".", 4)
	end

	-- só desenha se o jogador estiver perto do trem
	local cam = workspace.CurrentCamera
	local mid = posAt(s - dir * TRAIN_L / 2)
	local show = phase ~= "off" and cam ~= nil and (cam.CFrame.Position - mid).Magnitude < 1400
	if show ~= visible then
		visible = show
		trainFolder.Parent = if show then workspace else nil
		if show then
			rumble:Play()
		else
			rumble:Stop()
		end
	end
	if not show then
		return
	end
	local speed = if phase == "stop" then 0 elseif phase == "run" then V else 30
	rumble.Volume = math.clamp(speed / V, 0, 1) * 0.6

	-- abertura das portas (lado da plataforma)
	local openAmt = 0
	if phase == "stop" then
		openAmt = math.clamp(math.min(tStop - 2, DWELL - 3 - tStop) / 1.2, 0, 1)
	end

	local idx = 0
	for ci, car in cars do
		local front = s - dir * ((ci - 1) * (CAR_L + GAP))
		local fPos = posAt(front - dir * 10)
		local rPos = posAt(front - dir * (CAR_L - 10))
		local center = (fPos + rPos) / 2
		local look = (fPos - rPos)
		if look.Magnitude < 0.01 then
			look = Vector3.new(0, 0, -1)
		end
		local carCF = CFrame.lookAt(center, center + look.Unit)
		local sideToStation = if (station - center):Dot(carCF.RightVector) > 0 then 1 else -1
		for _, d in car.parts do
			idx += 1
			local off = d.off
			if d.door and d.door == sideToStation and openAmt > 0 then
				off = CFrame.new(0, 0, (d.doorZ :: number) * DOOR_OPEN * openAmt) * off
			end
			cframes[idx] = carCF * off
		end
	end
	workspace:BulkMoveTo(allParts, cframes, Enum.BulkMoveMode.FireCFrameChanged)
end)
