--!strict
-- Dados dos stands e do combate (compartilhado: servidor valida, cliente mostra o HUD).
--
-- TUDO AQUI É PROVISÓRIO: nomes, dano, recarga e custo de energia vão ser decididos depois.
-- Nomes visíveis seguem a regra de trocar 1 letra do nome original.
--
-- Campos de cada habilidade:
--   key       tecla no PC (o botão do celular usa a mesma ordem)
--   kind      "barrage" (segurar), "melee" (golpe na frente), "area" (em volta), "special"
--   damage    dano por acerto em jogador (barrage = por tique)
--   cd        recarga em segundos
--   energy    custo de energia (barrage = por segundo)
--   range     alcance do golpe (studs, a partir do jogador)
--   radius    raio da caixa de acerto
--   blocks    {min, max} mini blocos de casa quebrados por acerto
--   reach     alcance da quebra de blocos em volta do ponto
--   stun      segundos que o alvo fica atordoado
--   knock     força do empurrão
--   guardBreak true = quebra a defesa de quem está segurando F (fica desnorteado)

export type Ability = {
	id: string,
	name: string,
	key: string,
	kind: string,
	damage: number,
	cd: number,
	energy: number,
	range: number,
	radius: number,
	blocks: { number },
	reach: number,
	stun: number,
	knock: number,
	tick: number?,
	duration: number?,
	guardBreak: boolean?, -- quebra a defesa (F) e deixa desnorteado
}

export type Stand = {
	id: string,
	name: string,
	desc: string,
	color: Color3, -- cor do boneco de teste
	weight: number, -- chance na flecha (peso relativo)
	skins: { { id: string, name: string, color: Color3, weight: number } },
	abilities: { Ability },
}

local function ab(t: { [string]: any }): Ability
	t.blocks = t.blocks or { 4, 5 }
	t.reach = t.reach or 3
	t.stun = t.stun or 0
	t.knock = t.knock or 0
	t.radius = t.radius or 4
	t.range = t.range or 8
	return (t :: any) :: Ability
end

local M = {}

M.Combat = {
	MaxEnergy = 100,
	EnergyRegen = 14, -- por segundo, fora de bloqueio
	BlockReduction = 0.9, -- defendendo recebe só 10% do dano
	DazeTime = 2.2, -- defesa quebrada por golpe de quebrar defesa = desnorteado
	BlockEnergyPerHit = 6, -- energia gasta por golpe defendido
	BlockWalkSpeed = 8,
	GuardBreakStun = 1.6, -- energia zerada bloqueando = defesa quebra
	DashEnergy = 18,
	DashCooldown = 1.6,
	DashSpeed = 70,
	DashIFrames = 0.25,
	CombatTag = 15, -- segundos "em combate" depois de bater ou apanhar
	SummonCooldown = 1,
	ArrowSpawnCount = 12, -- flechas espalhadas no mapa ao mesmo tempo
	ArrowRespawn = 90, -- segundos para uma flecha pegada reaparecer em outro lugar
	SkinChance = 0.12, -- chance de vir com skin ao tirar um stand
	FruitSpawnCount = 6, -- frutas Rokakaca no mapa (tiram o stand)
	FruitRespawn = 120,
}

-- Level / XP / status (estilo GPO). Cada level dá pontos para distribuir.
M.Progress = {
	MaxLevel = 300,
	PointsPerLevel = 3,
	XpPerDamage = 2, -- XP por ponto de dano em jogador
	XpPerKill = 150,
	XpPerBlock = 0.4, -- XP por mini bloco de casa quebrado
	XpBlockCapPerMin = 120, -- teto de XP por minuto vindo de casas (evita farm parado)
}
function M.xpToNext(level: number): number
	return 100 + level * 40
end

-- status: nome visível, descrição e efeito por ponto
M.Stats = {
	{ id = "forca", name = "Força", desc = "+2% de dano dos golpes", per = 0.02 },
	{ id = "estamina", name = "Estamina", desc = "+3 de energia e recarga", per = 3 },
	{ id = "vida", name = "Vida", desc = "+4 de vida máxima", per = 4 },
	{ id = "defesa", name = "Defesa", desc = "-0,5% de dano (máx. 40%)", per = 0.005 },
}
M.MaxDefense = 0.4

-- teclas gerais (a da esquiva ainda vai ser decidida pelo usuário)
M.Keys = {
	Summon = "Q",
	Block = "F",
	Dash = "R", -- provisório (E é o botão de pegar coisas)
	Barrage = "MouseButton1",
}

M.Stands = {
	{
		id = "wold",
		name = "The Wold",
		desc = "Força bruta e rapidez. Pode parar o tempo por alguns segundos.",
		color = Color3.fromHex("f2c84b"),
		weight = 10,
		skins = {
			{ id = "wold_shadow", name = "Sombra", color = Color3.fromHex("3a3550"), weight = 3 },
			{ id = "wold_gold", name = "Ouro Puro", color = Color3.fromHex("ffd96b"), weight = 1 },
		},
		abilities = {
			ab({ id = "barrage", name = "Rajada MUDA", key = "MouseButton1", kind = "barrage", damage = 2.2, cd = 0, energy = 10, range = 7, radius = 4, tick = 0.11, blocks = { 4, 5 }, reach = 3, knock = 2 }),
			ab({ id = "strong", name = "Soco Forte", key = "Z", kind = "melee", guardBreak = true, damage = 14, cd = 4, energy = 15, range = 8, radius = 4.5, blocks = { 12, 16 }, reach = 6, stun = 0.5, knock = 55 }),
			ab({ id = "knives", name = "Chuva de Facas", key = "X", kind = "area", damage = 10, cd = 8, energy = 25, range = 22, radius = 7, blocks = { 20, 28 }, reach = 7, stun = 0.3, knock = 20 }),
			ab({ id = "timestop", name = "Parar o Tempo", key = "C", kind = "special", damage = 0, cd = 45, energy = 60, range = 60, radius = 60, duration = 4, blocks = { 0, 0 } }),
			ab({ id = "roller", name = "Rolo Compressor", key = "V", kind = "area", damage = 24, cd = 20, energy = 40, range = 18, radius = 10, blocks = { 55, 70 }, reach = 14, stun = 1, knock = 80 }),
		},
	},
	{
		id = "diamord",
		name = "Crazy Diamord",
		desc = "Soco poderoso. Conserta casas e cura quem estiver perto.",
		color = Color3.fromHex("ff8fcf"),
		weight = 10,
		skins = {
			{ id = "diamord_blue", name = "Diamante Azul", color = Color3.fromHex("7fc8ff"), weight = 3 },
			{ id = "diamord_crystal", name = "Cristal", color = Color3.fromHex("e9f7ff"), weight = 1 },
		},
		abilities = {
			ab({ id = "barrage", name = "Rajada DORA", key = "MouseButton1", kind = "barrage", damage = 2.4, cd = 0, energy = 10, range = 7, radius = 4, tick = 0.12, blocks = { 4, 5 }, reach = 3, knock = 2 }),
			ab({ id = "strong", name = "Soco Destruidor", key = "Z", kind = "melee", guardBreak = true, damage = 16, cd = 5, energy = 18, range = 8, radius = 4.5, blocks = { 14, 18 }, reach = 6, stun = 0.6, knock = 60 }),
			ab({ id = "repair", name = "Consertar", key = "X", kind = "special", damage = 0, cd = 15, energy = 30, range = 30, radius = 30, blocks = { 0, 0 } }),
			ab({ id = "heal", name = "Curar", key = "C", kind = "special", damage = -30, cd = 20, energy = 35, range = 12, radius = 12, blocks = { 0, 0 } }),
			ab({ id = "quake", name = "Golpe no Chão", key = "V", kind = "area", damage = 20, cd = 18, energy = 40, range = 0, radius = 12, blocks = { 55, 70 }, reach = 14, stun = 1, knock = 70 }),
		},
	},
	{
		id = "stand3",
		name = "Stand 3 (a definir)",
		desc = "Provisório: golpes rápidos de longe.",
		color = Color3.fromHex("6be0a8"),
		weight = 30,
		skins = { { id = "stand3_dark", name = "Noite", color = Color3.fromHex("2c5a4a"), weight = 1 } },
		abilities = {
			ab({ id = "barrage", name = "Rajada", key = "MouseButton1", kind = "barrage", damage = 1.8, cd = 0, energy = 9, range = 7, radius = 4, tick = 0.11 }),
			ab({ id = "shot", name = "Disparo", key = "Z", kind = "melee", damage = 12, cd = 3, energy = 12, range = 24, radius = 3, blocks = { 8, 10 }, reach = 4, stun = 0.3, knock = 30 }),
			ab({ id = "spin", name = "Giro", key = "X", kind = "area", guardBreak = true, damage = 12, cd = 9, energy = 25, range = 0, radius = 9, blocks = { 20, 28 }, reach = 8, stun = 0.4, knock = 40 }),
		},
	},
	{
		id = "stand4",
		name = "Stand 4 (a definir)",
		desc = "Provisório: lento e muito forte.",
		color = Color3.fromHex("9b7bff"),
		weight = 30,
		skins = { { id = "stand4_red", name = "Rubi", color = Color3.fromHex("d1435b"), weight = 1 } },
		abilities = {
			ab({ id = "barrage", name = "Rajada", key = "MouseButton1", kind = "barrage", damage = 2.6, cd = 0, energy = 11, range = 7, radius = 4.5, tick = 0.14 }),
			ab({ id = "smash", name = "Esmagar", key = "Z", kind = "melee", guardBreak = true, damage = 20, cd = 6, energy = 20, range = 9, radius = 5, blocks = { 18, 24 }, reach = 7, stun = 0.8, knock = 70 }),
			ab({ id = "slam", name = "Terremoto", key = "X", kind = "area", damage = 22, cd = 16, energy = 40, range = 0, radius = 13, blocks = { 55, 70 }, reach = 14, stun = 1, knock = 80 }),
		},
	},
} :: { Stand }

M.ById = {} :: { [string]: Stand }
for _, s in M.Stands do
	M.ById[s.id] = s
end

function M.ability(standId: string, abilityId: string): Ability?
	local s = M.ById[standId]
	if not s then
		return nil
	end
	for _, a in s.abilities do
		if a.id == abilityId then
			return a
		end
	end
	return nil
end

-- sorteio ponderado (servidor)
function M.roll(rng: Random): (string, string?)
	local total = 0
	for _, s in M.Stands do
		total += s.weight
	end
	local r = rng:NextNumber() * total
	local pick = M.Stands[#M.Stands]
	for _, s in M.Stands do
		r -= s.weight
		if r <= 0 then
			pick = s
			break
		end
	end
	local skin: string? = nil
	if #pick.skins > 0 and rng:NextNumber() < M.Combat.SkinChance then
		local tw = 0
		for _, k in pick.skins do
			tw += k.weight
		end
		local q = rng:NextNumber() * tw
		for _, k in pick.skins do
			q -= k.weight
			if q <= 0 then
				skin = k.id
				break
			end
		end
	end
	return pick.id, skin
end

function M.skinColor(standId: string, skinId: string?): Color3
	local s = M.ById[standId]
	if not s then
		return Color3.new(1, 1, 1)
	end
	if skinId then
		for _, k in s.skins do
			if k.id == skinId then
				return k.color
			end
		end
	end
	return s.color
end

return M
