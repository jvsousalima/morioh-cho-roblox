--!strict
-- Destruição de casas (variantes V1–V5), em 2 níveis de bloco:
-- • Casa intacta = malhas originais. No 1º golpe ela troca pelos blocos MÉDIOS pré-quebrados
--   (ServerStorage.DestructTemplates.<Variant>.Medium, feitos por blender/fracture_house.py).
-- • Cada médio é feito de ~10–27 MINI blocos (~1,5 studs, tamanho de cabeça; pasta Fine).
--   Quando um golpe pega um médio, só ele vira mini blocos (o resto da casa continua leve).
-- • Cada golpe quebra os N mini blocos mais perto do ponto do golpe (soco ORA = 4–5).
--   N e o alcance vêm do stand/ataque.
-- • Gravidade: o que perder todo caminho de mini blocos até o chão desaba.
-- • O servidor só guarda o estado; os destroços com física rodam em cada cliente
--   (DestructionClient).
-- • Depois de REGEN_AFTER s sem golpes e sem ninguém dentro, a casa se reconstrói
--   (efeito "rebobinar" no cliente) e volta para as malhas originais.
-- Gancho para os stands:
--   ServerStorage.DestructionEvents.Hit:Invoke(pos, count, reach, player?) -> blocos quebrados
--   count = quantos mini blocos quebra; reach = distância máxima (studs) do ponto do golpe.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")
local PhysicsService = game:GetService("PhysicsService")
local CollectionService = game:GetService("CollectionService")

local REGEN_AFTER = 75
local CELL = 80 -- grade espacial para achar casas perto do golpe
local MAX_ACTIVE = 10 -- casas em estado "quebrado" ao mesmo tempo (as mais antigas regeneram antes)
local GAP = 0.25 -- folga (studs do modelo) para dois mini blocos contarem como vizinhos

local templates = ServerStorage:WaitForChild("DestructTemplates")
local housesFolder = workspace:WaitForChild("MoriohCho"):WaitForChild("Houses")

-- remotes
local remotes = Instance.new("Folder")
remotes.Name = "DestructionRemotes"
local evCollapse = Instance.new("RemoteEvent")
evCollapse.Name = "Collapse"
evCollapse.Parent = remotes
local evHitFx = Instance.new("RemoteEvent")
evHitFx.Name = "HitFx"
evHitFx.Parent = remotes
local evRestore = Instance.new("RemoteEvent")
evRestore.Name = "Restore"
evRestore.Parent = remotes
local evPunch = Instance.new("RemoteEvent")
evPunch.Name = "Punch"
evPunch.Parent = remotes
remotes.Parent = ReplicatedStorage

-- cópia só dos blocos MÉDIOS para o cliente pré-carregar (os mini são milhares: carregam na hora)
local preload = Instance.new("Folder")
preload.Name = "DestructPreload"
for _, tpl in templates:GetChildren() do
	local med = tpl:FindFirstChild("Medium")
	if med then
		local c = med:Clone()
		c.Name = tpl.Name
		c.Parent = preload
	end
end
preload.Parent = ReplicatedStorage

local events = Instance.new("Folder")
events.Name = "DestructionEvents"
local bfHit = Instance.new("BindableFunction")
bfHit.Name = "Hit"
bfHit.Parent = events
events.Parent = ServerStorage

pcall(function()
	PhysicsService:RegisterCollisionGroup("Debris")
end)
pcall(function()
	PhysicsService:RegisterCollisionGroup("Players")
end)
PhysicsService:CollisionGroupSetCollidable("Debris", "Players", false)
-- entulho parado no chão: o jogador pisa e chuta (grupo trocado no cliente quando o entulho assenta)
pcall(function()
	PhysicsService:RegisterCollisionGroup("Rubble")
end)
PhysicsService:CollisionGroupSetCollidable("Rubble", "Players", true)
pcall(function()
	PhysicsService:CollisionGroupSetCollidable("Rubble", "NPC", false)
end)
pcall(function()
	PhysicsService:CollisionGroupSetCollidable("Debris", "NPC", false)
end)

------------------------------------------------------------------ dados do modelo (uma vez por variante)
type TplData = {
	model: Model,
	fine: { MeshPart }, -- índice -> peça do modelo
	pos: { Vector3 },
	half: { Vector3 },
	ground: { boolean },
	medOf: { string }, -- índice -> nome do médio
	nbs: { { number } },
	kids: { [string]: { number } }, -- médio -> índices dos mini blocos
	medium: { [string]: MeshPart },
	bmin: Vector3, -- caixa de todos os mini blocos (teste rápido antes de olhar um por um)
	bmax: Vector3,
	vert: { { boolean } }, -- vert[i][k] = vizinho nbs[i][k] está em cima/embaixo (apoio vertical)
	groundRatio: number, -- fração de mini blocos no chão com a casa inteira
	maxSpan: number, -- maior vão horizontal (em blocos) que a casa inteira já tem
}
local tplCache: { [Model]: TplData } = {}
local spanCost: (TplData, { boolean }) -> { [number]: number }

-- Custo de apoio (estilo "estabilidade"): sobe pelos pilares de graça, cada passo na
-- horizontal custa 1. Bloco longe demais de qualquer pilar que chega no chão não se sustenta.
-- (0-1 BFS: deque com custo 0 na frente e custo 1 atrás)
spanCost = function(d: TplData, alive: { boolean }): { [number]: number }
	local cost: { [number]: number } = {}
	local dq: { [number]: number } = {}
	local head, tail = 0, -1 -- dq[head..tail]
	for i = 1, #d.fine do
		if alive[i] and d.ground[i] then
			cost[i] = 0
			tail += 1
			dq[tail] = i
		end
	end
	while head <= tail do
		local cur = dq[head]
		dq[head] = nil
		head += 1
		local c = cost[cur]
		local nb, vt = d.nbs[cur], d.vert[cur]
		for k = 1, #nb do
			local j = nb[k]
			if alive[j] then
				local w = if vt[k] then 0 else 1
				local nc = c + w
				local old = cost[j]
				if old == nil or nc < old then
					cost[j] = nc
					if w == 0 then
						head -= 1
						dq[head] = j
					else
						tail += 1
						dq[tail] = j
					end
				end
			end
		end
	end
	return cost
end

local function tplData(tpl: Model): TplData
	local d = tplCache[tpl]
	if d then
		return d
	end
	local nd: TplData = {
		model = tpl, fine = {}, pos = {}, half = {}, ground = {}, medOf = {}, nbs = {}, kids = {}, medium = {},
		bmin = Vector3.one * 1e9, bmax = -Vector3.one * 1e9, vert = {}, groundRatio = 0, maxSpan = 0,
	}
	for _, p in (tpl:FindFirstChild("Medium") :: Instance):GetChildren() do
		if p:IsA("MeshPart") then
			nd.medium[p.Name] = p
		end
	end
	-- grade espacial para achar vizinhos rápido
	local G = 3
	local hash: { [number]: { number } } = {}
	local function hk(x: number, y: number, z: number): number
		return ((x + 512) * 1024 + (y + 512)) * 1024 + (z + 512)
	end
	for _, p in (tpl:FindFirstChild("Fine") :: Instance):GetChildren() do
		if p:IsA("MeshPart") then
			local med = p:GetAttribute("Medium")
			if typeof(med) ~= "string" or not nd.medium[med] then
				continue
			end
			table.insert(nd.fine, p)
			local i = #nd.fine
			nd.pos[i] = p.Position
			nd.half[i] = p.Size / 2
			nd.bmin = nd.bmin:Min(p.Position - p.Size / 2)
			nd.bmax = nd.bmax:Max(p.Position + p.Size / 2)
			nd.ground[i] = p:GetAttribute("Ground") == true
			nd.medOf[i] = med
			nd.nbs[i] = {}
			nd.vert[i] = {}
			local list = nd.kids[med]
			if not list then
				list = {}
				nd.kids[med] = list
			end
			table.insert(list, i)
			local q = p.Position
			local key = hk(math.floor(q.X / G), math.floor(q.Y / G), math.floor(q.Z / G))
			local b = hash[key]
			if not b then
				b = {}
				hash[key] = b
			end
			table.insert(b, i)
		end
	end
	for i = 1, #nd.fine do
		local a0, a1 = nd.pos[i] - nd.half[i], nd.pos[i] + nd.half[i]
		local q = nd.pos[i]
		local cx, cy, cz = math.floor(q.X / G), math.floor(q.Y / G), math.floor(q.Z / G)
		for dx = -1, 1 do
			for dy = -1, 1 do
				for dz = -1, 1 do
					local b = hash[hk(cx + dx, cy + dy, cz + dz)]
					if b then
						for _, j in b do
							if j > i then
								local b0, b1 = nd.pos[j] - nd.half[j], nd.pos[j] + nd.half[j]
								if a0.X - GAP <= b1.X and b0.X - GAP <= a1.X and a0.Y - GAP <= b1.Y and b0.Y - GAP <= a1.Y
									and a0.Z - GAP <= b1.Z and b0.Z - GAP <= a1.Z then
									table.insert(nd.nbs[i], j)
									table.insert(nd.nbs[j], i)
									-- vertical = as caixas se sobrepõem bem em X e Z (um em cima do outro)
									local e = 0.3
									local v = a0.X + e < b1.X and b0.X + e < a1.X and a0.Z + e < b1.Z and b0.Z + e < a1.Z
									table.insert(nd.vert[i], v)
									table.insert(nd.vert[j], v)
								end
							end
						end
					end
				end
			end
		end
	end
	-- números da casa inteira, para saber o que é "normal" nela
	local g = 0
	for i = 1, #nd.fine do
		if nd.ground[i] then
			g += 1
		end
	end
	nd.groundRatio = g / math.max(#nd.fine, 1)
	local all = table.create(#nd.fine, true)
	local cost = spanCost(nd, all)
	local mx = 0
	for i = 1, #nd.fine do
		local c = cost[i]
		if c and c > mx then
			mx = c
		end
	end
	nd.maxSpan = mx
	tplCache[tpl] = nd
	return nd
end

------------------------------------------------------------------ índice de casas
type MedState = {
	part: MeshPart,
	mode: string, -- "intact" | "split" | "dead"
	fine: { [number]: MeshPart }, -- só existe depois de "split"
}
type HouseState = {
	model: Model,
	tpl: Model,
	data: TplData,
	scale: number,
	pivot: CFrame,
	chunkModel: Model?,
	alive: { boolean },
	meds: { [string]: MedState },
	lastHit: number,
	activatedAt: number,
	restoring: boolean,
	hidden: { [BasePart]: { any } },
}

local grid: { [number]: { Model } } = {}
local info: { [Model]: { tpl: Model, scale: number } } = {}
local states: { [Model]: HouseState } = {}

-- chave numérica (userdata como Vector2int16 não serve de chave por valor)
local function cellKey(cx: number, cz: number): number
	return (cx + 1000) * 4096 + (cz + 1000)
end
local function key(p: Vector3): number
	return cellKey(math.floor(p.X / CELL), math.floor(p.Z / CELL))
end

local function indexHouse(m: Instance)
	if not m:IsA("Model") then
		return
	end
	local variant = m:GetAttribute("Variant") or string.match(m.Name, "House_(V%d)")
	local tpl = variant and templates:FindFirstChild(variant)
	if not tpl or not tpl:IsA("Model") or not tpl:FindFirstChild("Fine") then
		return
	end
	local ref = m:FindFirstChild(tpl:GetAttribute("RefPart") :: string)
	if not ref or not ref:IsA("BasePart") then
		return
	end
	info[m] = { tpl = tpl, scale = ref.Size.X / (tpl:GetAttribute("RefSize") :: number) }
	local k = key(m:GetPivot().Position)
	local list = grid[k]
	if not list then
		list = {}
		grid[k] = list
	end
	table.insert(list, m)
end

-- prédios especiais (cafés...) com atributo Variant = nome do modelo em DestructTemplates
task.spawn(function()
	local world = workspace:WaitForChild("MoriohCho")
	for _, folderName in { "Landmarks", "Icons" } do
		local f = world:FindFirstChild(folderName)
		if f then
			for _, m in f:GetChildren() do
				if m:GetAttribute("Variant") then
					indexHouse(m)
				end
			end
		end
	end
end)
for _, m in housesFolder:GetChildren() do
	indexHouse(m)
end
housesFolder.ChildAdded:Connect(indexHouse)

local function housesNear(pos: Vector3, r: number): { Model }
	local out = {}
	local cx, cz = math.floor(pos.X / CELL), math.floor(pos.Z / CELL)
	local span = math.ceil((r + 40) / CELL)
	for dx = -span, span do
		for dz = -span, span do
			local list = grid[cellKey(cx + dx, cz + dz)]
			if list then
				for _, m in list do
					table.insert(out, m)
				end
			end
		end
	end
	return out
end

------------------------------------------------------------------ ativação / restauração
local function placed(st: HouseState, tp: BasePart): MeshPart
	local c = tp:Clone() :: MeshPart
	c.Size = tp.Size * st.scale
	c.CFrame = st.pivot * CFrame.new(tp.Position * st.scale) * tp.CFrame.Rotation
	return c
end

local function hideOriginal(st: HouseState)
	for _, d in st.model:GetDescendants() do
		-- só a casca em malha (prédios têm interior de peças, que fica: são móveis destrutíveis à parte)
		if d:IsA("MeshPart") and not d:FindFirstAncestor("Interior") then
			-- a transparência fica com o cliente: ele só esconde a casa original quando os
			-- blocos já carregaram (senão a casa aparece branca/vazia no primeiro golpe)
			st.hidden[d] = { d.Transparency, d.CanCollide, d.CanQuery }
			d.CanCollide = false
			d.CanQuery = false
		end
	end
end

local function showOriginal(st: HouseState)
	for p, v in st.hidden do
		if p.Parent then
			p.Transparency = v[1]
			p.CanCollide = v[2]
			p.CanQuery = v[3]
		end
	end
	table.clear(st.hidden)
end

local restoreHouse: (HouseState) -> ()
local scheduleSettle: (HouseState, Vector3, number, Player?) -> ()
local hurtPlayersUnder: ({ BasePart }, Player?) -> ()

local function activate(m: Model): HouseState
	local st = states[m]
	if st then
		return st
	end
	-- limite de casas quebradas ao mesmo tempo
	local n, oldest = 0, nil :: HouseState?
	for _, s in states do
		n += 1
		if not s.restoring and (not oldest or s.activatedAt < oldest.activatedAt) then
			oldest = s
		end
	end
	if n >= MAX_ACTIVE and oldest then
		task.spawn(restoreHouse, oldest)
	end

	local inf = info[m]
	local data = tplData(inf.tpl)
	local newSt: HouseState = {
		model = m,
		tpl = inf.tpl,
		data = data,
		scale = inf.scale,
		pivot = m:GetPivot(),
		chunkModel = nil,
		alive = table.create(#data.fine, true),
		meds = {},
		lastHit = os.clock(),
		activatedAt = os.clock(),
		restoring = false,
		hidden = {},
	}
	local cm = Instance.new("Model")
	cm.Name = "Chunks"
	for name, tp in data.medium do
		local c = placed(newSt, tp)
		c:SetAttribute("IsMedium", true)
		c.Parent = cm
		newSt.meds[name] = { part = c, mode = "intact", fine = {} }
	end
	cm:SetAttribute("Variant", inf.tpl.Name)
	CollectionService:AddTag(cm, "DestructChunks")
	hideOriginal(newSt) -- antes de pôr os blocos dentro da casa
	cm.Parent = m
	newSt.chunkModel = cm
	states[m] = newSt
	return newSt
end

local function hidePart(p: BasePart)
	p.Transparency = 1
	p.CanCollide = false
	p.CanQuery = false
	p.CastShadow = false
end

-- troca um bloco médio pelos mini blocos dele (o cliente esconde o médio quando os mini carregarem)
local function split(st: HouseState, name: string)
	local ms = st.meds[name]
	if ms.mode ~= "intact" then
		return
	end
	ms.mode = "split"
	for _, i in st.data.kids[name] or {} do
		local c = placed(st, st.data.fine[i])
		c.Parent = st.chunkModel
		ms.fine[i] = c
	end
	ms.part.CanCollide = false
	ms.part.CanQuery = false
	ms.part:SetAttribute("Split", true)
end

-- mata um conjunto de mini blocos. Médio intacto que perde TODOS os mini de uma vez sai inteiro
-- (menos peças); senão ele vira mini blocos e só os atingidos somem.
local function killSet(st: HouseState, set: { number }, out: { BasePart }, outIdx: { BasePart })
	local byMed: { [string]: { number } } = {}
	for _, i in set do
		if st.alive[i] then
			st.alive[i] = false
			local mn = st.data.medOf[i]
			local l = byMed[mn]
			if not l then
				l = {}
				byMed[mn] = l
			end
			table.insert(l, i)
		end
	end
	for mn, list in byMed do
		local ms = st.meds[mn]
		if ms.mode == "intact" and #list == #(st.data.kids[mn] or {}) then
			ms.mode = "dead"
			hidePart(ms.part)
			table.insert(out, ms.part)
		else
			split(st, mn)
			for _, i in list do
				local p = ms.fine[i]
				if p then
					hidePart(p)
					table.insert(out, p)
				end
			end
			-- médio já sem nenhum mini vivo
			local any = false
			for _, i in st.data.kids[mn] do
				if st.alive[i] then
					any = true
					break
				end
			end
			if not any then
				ms.mode = "dead"
			end
		end
	end
	for _, p in out do
		table.insert(outIdx, p)
	end
end

-- Regra de apoio (gravidade), em 2 testes:
-- 1) Cada pedaço conectado precisa de chão suficiente para o próprio peso: se sobrou pouco
--    bloco no chão comparado ao tamanho dele (ex.: térreo destruído), ele desaba inteiro.
-- 2) Vão horizontal: bloco mais longe de um pilar do que o maior vão da casa inteira (+ folga)
--    não se sustenta (pedaço de laje pendurado, varanda sem parede embaixo).
local LOAD_FACTOR = 0.3 -- precisa de pelo menos 30% da proporção de chão da casa inteira
local SPAN_SLACK = 2
local function settle(st: HouseState): { number }
	local d = st.data
	local alive = table.clone(st.alive)
	local fallen = {}
	-- 1) peso x chão por pedaço conectado
	local seen: { [number]: boolean } = {}
	for s0 = 1, #d.fine do
		if alive[s0] and not seen[s0] then
			local comp, g = { s0 }, 0
			seen[s0] = true
			local qi = 1
			while qi <= #comp do
				local cur = comp[qi]
				qi += 1
				if d.ground[cur] then
					g += 1
				end
				for _, j in d.nbs[cur] do
					if alive[j] and not seen[j] then
						seen[j] = true
						table.insert(comp, j)
					end
				end
			end
			if g == 0 or g < #comp * d.groundRatio * LOAD_FACTOR then
				for _, i in comp do
					-- o toco que encosta no chão fica (vira escombro em pé); o resto cai
					if g == 0 or not d.ground[i] then
						alive[i] = false
						table.insert(fallen, i)
					end
				end
			end
		end
	end
	-- 2) vão horizontal
	local cost = spanCost(d, alive)
	local limit = d.maxSpan + SPAN_SLACK
	for i = 1, #d.fine do
		if alive[i] then
			local c = cost[i]
			if c == nil or c > limit then
				table.insert(fallen, i)
			end
		end
	end
	return fallen
end

-- Dano de desabamento: soma o VOLUME do que cai em cima de cada jogador. Bloco pequeno sozinho
-- não machuca; um pedaço de parede machuca; um andar inteiro quase mata. O dano chega na hora
-- em que o entulho bateria no jogador (tempo de queda livre), e só se ele ainda estiver embaixo.
local CRUSH_MIN_VOL = 40 -- studs³ (um mini bloco tem ~3,4; um bloco médio ~90)
local CRUSH_PER_VOL = 0.22
local CRUSH_MAX = 85
hurtPlayersUnder = function(fallen: { BasePart }, attacker: Player?)
	if #fallen == 0 then
		return
	end
	for _, plr in Players:GetPlayers() do
		local ch = plr.Character
		local root = ch and ch:FindFirstChild("HumanoidRootPart") :: BasePart?
		local hum = ch and ch:FindFirstChildOfClass("Humanoid")
		if not (root and hum and hum.Health > 0) then
			continue
		end
		local rp = root.Position
		local vol, minDrop = 0, math.huge
		for _, p in fallen do
			local h = p.Size / 2
			local off = p.Position - rp
			-- cobre o jogador (com folga de 1,5) e está acima da cabeça, até 45 studs
			if math.abs(off.X) < h.X + 1.5 and math.abs(off.Z) < h.Z + 1.5 and off.Y > 0 and off.Y < 45 then
				vol += p.Size.X * p.Size.Y * p.Size.Z
				minDrop = math.min(minDrop, math.max(off.Y - h.Y - 2.5, 0))
			end
		end
		if vol >= CRUSH_MIN_VOL then
			local dmg = math.min((vol - CRUSH_MIN_VOL) * CRUSH_PER_VOL + 8, CRUSH_MAX)
			local t = math.sqrt(2 * minDrop / workspace.Gravity) + 0.1
			task.delay(t, function()
				if hum.Health <= 0 or not root.Parent then
					return
				end
				-- ainda embaixo? (se correu, escapou)
				if (Vector3.new(root.Position.X, 0, root.Position.Z) - Vector3.new(rp.X, 0, rp.Z)).Magnitude > 6 then
					return
				end
				hum:TakeDamage(dmg)
				if attacker then
					hum:SetAttribute("LastHitBy", attacker.UserId)
				end
				-- empurrão para baixo/para o lado (cai no chão)
				root:ApplyImpulse(Vector3.new(math.random() - 0.5, -0.3, math.random() - 0.5).Unit * root.AssemblyMass * math.min(dmg, 40))
			end)
		end
	end
end

-- A gravidade roda um instante depois do golpe (no máx. 1x a cada 0,2 s por casa): junta vários
-- socos seguidos numa conta só e dá aquele segundo de "a casa vai cair..." antes de desabar.
local settlePending: { [HouseState]: boolean } = {}
scheduleSettle = function(s: HouseState, pos: Vector3, power: number, attacker: Player?)
	if settlePending[s] then
		return
	end
	settlePending[s] = true
	task.delay(0.2, function()
		settlePending[s] = nil
		if s.restoring or states[s.model] ~= s then
			return
		end
		local fallIdx = settle(s)
		if #fallIdx == 0 then
			return
		end
		local fallen, all = {}, {}
		killSet(s, fallIdx, fallen, all)
		if #fallen > 0 then
			evCollapse:FireAllClients(s.model, {}, fallen, pos, power)
			hurtPlayersUnder(fallen, attacker)
		end
	end)
end

-- golpe: quebra os `count` mini blocos mais perto de `pos` (até `reach` studs)
local function hit(pos: Vector3, count: number, reach: number, attacker: Player?): number
	local destroyed = 0
	local power = math.clamp(count / 6, 1, 6) -- só para a força com que o entulho voa
	for _, m in housesNear(pos, reach) do
		if not m.Parent or not info[m] then
			continue
		end
		local st = states[m]
		if st and st.restoring then
			continue
		end
		local inf = info[m]
		local data = tplData(inf.tpl)
		local pivot = if st then st.pivot else m:GetPivot()
		local lp = pivot:PointToObjectSpace(pos) / inf.scale
		local r = reach / inf.scale
		if lp.X < data.bmin.X - r or lp.Y < data.bmin.Y - r or lp.Z < data.bmin.Z - r
			or lp.X > data.bmax.X + r or lp.Y > data.bmax.Y + r or lp.Z > data.bmax.Z + r then
			continue
		end
		-- candidatos: distância do ponto até a caixa de cada mini bloco vivo
		local cand: { { any } } = {}
		for i = 1, #data.fine do
			if not st or st.alive[i] then
				local c, h = data.pos[i], data.half[i]
				local q = Vector3.new(math.clamp(lp.X, c.X - h.X, c.X + h.X), math.clamp(lp.Y, c.Y - h.Y, c.Y + h.Y), math.clamp(lp.Z, c.Z - h.Z, c.Z + h.Z))
				local dist = (lp - q).Magnitude
				if dist <= r then
					table.insert(cand, { dist + (lp - c).Magnitude * 0.05, i })
				end
			end
		end
		if #cand == 0 then
			continue
		end
		table.sort(cand, function(a, b)
			return a[1] < b[1]
		end)
		local set = {}
		for k = 1, math.min(count, #cand) do
			table.insert(set, cand[k][2])
		end
		st = activate(m)
		local s = st :: HouseState
		s.lastHit = os.clock()
		local blasted, all = {}, {}
		killSet(s, set, blasted, all)
		destroyed += #blasted
		if #all > 0 then
			evCollapse:FireAllClients(m, blasted, {}, pos, power)
		end
		scheduleSettle(s, pos, power, attacker)
	end
	return destroyed
end

bfHit.OnInvoke = function(pos: any, count: any, reach: any, attacker: any): number
	if typeof(pos) ~= "Vector3" then
		return 0
	end
	local c = math.clamp(math.floor(tonumber(count) or 5), 1, 400)
	local r = math.clamp(tonumber(reach) or 4, 0.5, 60)
	local n = hit(pos, c, r, if typeof(attacker) == "Instance" and attacker:IsA("Player") then attacker else nil)
	-- móveis e objetos dos prédios (Props.server)
	local ph = events:FindFirstChild("PropHit") :: BindableFunction?
	if ph then
		local ok, m = pcall(ph.Invoke, ph, pos, c, r)
		if ok and type(m) == "number" then
			n += m
		end
	end
	return n
end

restoreHouse = function(st: HouseState)
	if st.restoring or states[st.model] ~= st then
		return
	end
	st.restoring = true
	local dead = {}
	for _, ms in st.meds do
		if ms.mode == "dead" and next(ms.fine) == nil then
			table.insert(dead, ms.part)
		else
			for i, p in ms.fine do
				if not st.alive[i] then
					table.insert(dead, p)
				end
			end
		end
	end
	evRestore:FireAllClients(st.model, dead)
	task.wait(2.9)
	showOriginal(st)
	if st.chunkModel then
		st.chunkModel:Destroy()
	end
	states[st.model] = nil
end

local function anyoneInside(st: HouseState): boolean
	local cf, size = st.model:GetBoundingBox()
	local half = size / 2 + Vector3.new(4, 4, 4)
	for _, plr in Players:GetPlayers() do
		local root = plr.Character and plr.Character:FindFirstChild("HumanoidRootPart") :: BasePart?
		if root then
			local lp = cf:PointToObjectSpace(root.Position)
			if math.abs(lp.X) < half.X and math.abs(lp.Y) < half.Y and math.abs(lp.Z) < half.Z then
				return true
			end
		end
	end
	return false
end

local bfRegen = Instance.new("BindableFunction")
bfRegen.Name = "RegenAll"
bfRegen.OnInvoke = function()
	for _, st in states do
		task.spawn(restoreHouse, st)
	end
	return true
end
bfRegen.Parent = events

-- stand de consertar: reconstrói na hora as casas quebradas perto de `pos`
local bfRestoreNear = Instance.new("BindableFunction")
bfRestoreNear.Name = "RestoreNear"
bfRestoreNear.OnInvoke = function(pos: any, radius: any): number
	if typeof(pos) ~= "Vector3" then
		return 0
	end
	local r = math.clamp(tonumber(radius) or 30, 1, 200)
	local n = 0
	for _, st in states do
		local cf, size = st.model:GetBoundingBox()
		if (cf.Position - pos).Magnitude < r + size.Magnitude / 2 then
			n += 1
			task.spawn(restoreHouse, st)
		end
	end
	return n
end
bfRestoreNear.Parent = events

task.spawn(function()
	while true do
		task.wait(2)
		local now = os.clock()
		for _, st in states do
			local regen = st.model:GetAttribute("RegenTime")
			local wait = if type(regen) == "number" then regen else REGEN_AFTER
			if not st.restoring and now - st.lastHit > wait and (wait < 30 or not anyoneInside(st)) then
				task.spawn(restoreHouse, st)
			end
		end
	end
end)

-- prepara os vizinhos de cada variante logo no início (evita travadinha no 1º golpe)
task.defer(function()
	for _, tpl in templates:GetChildren() do
		if tpl:IsA("Model") and tpl:FindFirstChild("Fine") then
			tplData(tpl)
			task.wait()
		end
	end
end)

------------------------------------------------------------------ soco de teste (ferramenta do painel admin)
-- Enquanto não existem stands, a ferramenta "Soco do Stand (teste)" manda o ponto mirado.
local lastPunch: { [Player]: number } = {}
-- count = mini blocos quebrados por golpe; reach = alcance (studs) em volta do ponto
local ATTACKS = {
	ora = { count = { 4, 5 }, reach = 3, cd = 0.11, range = 22 },
	heavy = { count = { 12, 16 }, reach = 6, cd = 1.0, range = 24 },
	area = { count = { 55, 70 }, reach = 14, cd = 3.0, range = 34 },
}
evPunch.OnServerEvent:Connect(function(plr: Player, target: any, kind: any)
	if typeof(target) ~= "Vector3" then
		return
	end
	local ch = plr.Character
	local tool = ch and ch:FindFirstChild("StandPunchTest")
	local root = ch and ch:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not tool or not root then
		return
	end
	local atk = ATTACKS[if typeof(kind) == "string" then kind else "ora"]
	if not atk then
		return
	end
	local now = os.clock()
	if now - (lastPunch[plr] or 0) < atk.cd then
		return
	end
	lastPunch[plr] = now
	if (target - root.Position).Magnitude > atk.range then
		return
	end
	bfHit:Invoke(target, math.random(atk.count[1], atk.count[2]), atk.reach, plr)
end)
Players.PlayerRemoving:Connect(function(plr)
	lastPunch[plr] = nil
end)
