# Shinmori-Cho — Backlog

Lista de pendências do mapa, compartilhada entre os agentes (Claude Code e Antigravity/Gemini).
Atualizado em 2026-12-07. Place salvo até a **v17**.

## Regras para quem for mexer

- **Um agente por vez no Studio.** Dois editando o place ao mesmo tempo apagam o trabalho um do outro. Antes de mexer, confirme com o usuário quem está no Studio.
- **Nomes visíveis sempre inventados** (Shinmori, StarMart, Café Boulevard, Maruta, Ristorante Sole...). Nunca usar os nomes originais da obra em placas, billboards ou textos que o jogador vê.
- Placas: japonês + legenda em português.
- Ao terminar um item, marque `[x]` aqui e anote a versão do place.

## Convenções do projeto

- Rojo: `default.project.json`. Os sistemas ficam em `src/` (MoriohWorld, MoriohClient, MoriohKit).
- Mapa: `Workspace.MoriohCho`. O norte é -Z, o chão do terreno fica em Y=2 e o layout das ruas está em `ServerStorage.MoriohLayout`.
- Modelos: scripts Python do Blender em `blender/`, com o kit em `morioh_kit.py`. Saem como GLB, sobem pelo Open Cloud e são importados no Studio.
  - Escala: 1 m = 3.5714 studs.
  - As cores são reaplicadas pelo `colors.json`.
  - O contorno vira Neon na cor 1E1A24.
- Pegadinhas:
  - Fazer `PrimaryPart = nil` antes de setar o `WorldPivot`.
  - MeshParts ficam com CanCollide false. A colisão fica em Parts invisíveis chamadas "Collider".
  - Depois de espalhar construções, checar sobreposição (SAT) e se estão de frente pra rua.

## Pendências (fazer só quando o usuário pedir)

### Mapa / tamanho
- [x] **"Cadê o resto do mapa":** a cidade ocupa só um pedacinho no meio da ilha vazia. Seguir a vista aérea do mangá (`refs/`):
  - a cidade enche quase todo o vale;
  - arrozais em grade a oeste;
  - rio com ponte;
  - porto com tanques e píeres;
  - estádio com pista;
  - bairros nas encostas e ruas irradiando.

  Decidir com o usuário entre encher o terreno todo ou encolher a ilha.
- [x] **Sobreposições e passagem:** ainda há casas e estabelecimentos dentro de outros e cantos onde não dá para andar. Refazer a checagem SAT com TODOS os grupos (casas, Downtown, ícones, greybox restante) e testar andando com o personagem.
- [x] **Construções para missões:** ambientes pensados para missões e entretenimento (interiores jogáveis, arenas, esconderijos, telhados acessíveis).

### Chão
- [x] **Grama na rua:** a grama decorativa do Terrain atravessa ruas e calçadas, que são Parts finas por cima do terreno. Pintar o terreno embaixo de toda rua e calçada com material sem decoração (Asphalt/Concrete/Pavement).
- [x] **Grama feia:** rever a cor, o comprimento e a variação. Misturar com terra e flores, no estilo anime.
- [x] **Ruas detalhadas no mapa todo:**
  - faixas pintadas e faixa de pedestre;
  - meio-fio, bueiros e tampas;
  - rachaduras e textura de asfalto;
  - calçada com juntas e placas de rua.

### Casas / modelos
- [x] **Bug numa variante de casa:** é a de 2 andares com puxadinho lateral, telhado verde-água e varanda com grade, confirmado: é a **V1** em `blender/house_variants.py` (2026-12-07). Vista de cima, o telhado do puxadinho é uma placa que passa da parede para a esquerda, e na lateral esquerda há dois beirais empilhados. Revisar os encaixes de telhado. As outras variantes estão ok.
- [x] **Vidros:** hoje são azul opaco. Trocar por vidro que deixa ver por dentro, com um interior simples ou falso atrás (cômodo, cortina, luz).
- [x] **Tudo mais detalhado** em geral, especialmente as ruas.
- [x] **Paredes com textura no estilo anime** (pedido em 2026-12-07; o usuário quer o máximo do estilo da animação). Nada de textura realista: usar textura pintada à mão, com a mesma textura reaproveitada em todas as casas para ficar leve.
  - degradê suave (mais claro em cima, mais escuro perto do chão);
  - manchas de chuva escorrendo embaixo das janelas e beirais;
  - linhas de revestimento e juntas.
- [x] **Casas menos quadradas:** quebrar a silhueta com detalhes típicos de casa japonesa de anime:
  - calhas e canos de descida;
  - ar-condicionado externo;
  - varal na sacada;
  - beirais mais fundos;
  - molduras de janela com profundidade;
  - grades nas janelas do térreo;
  - telhado de telha com cumeeira.
- [x] **Postes de luz e fiação nas ruas:** é o detalhe mais "rua de anime japonês" que falta.

### Esgoto
- [x] Mais detalhado e escuro, com texturas boas e "cara de esgoto de jogo" (canos, grades, água suja, luz fraca).
- [x] Áreas abertas para PVP e espaço para spawnar NPCs. Os NPCs ficam para conversar depois.
- [x] Lugares para missões lá embaixo também.

### Placas / UI
- [x] **Placa duplicada:** o billboard "新杜港 / Porto de Shinmori" aparece duas vezes (laranja + azul), perto da mansão e longe do porto.
- [x] **Billboards de longe:** vistos de cima, os nomes das áreas se empilham. Usar MaxDistance/fade.

### Desempenho (PC + celular)
- [x] StreamingEnabled: ajustar o raio e usar ModelStreamingMode Atomic/Persistent nos ícones.
- [x] LOD com RenderFidelity Automatic, opção de qualidade baixa para celular e carregar só o que está perto ou visível.
- [x] Reaproveitar malhas, juntar peças soltas com contorno em malhas únicas, cortar triângulos e deixar sombras e luzes só perto do jogador.
- [x] Medir antes e depois.

### Ícones que ainda faltam modelar
Farmácia Sakura, loja de soba, Loja de Departamentos Maruta, Ristorante Sole + cemitério, Colégio Monte das Uvas, Grand Hotel, porto, Pedra com Rosto, SunMart, Café Menphis, túnel, usina e estádio.

## Já feito (até v17)
- 2330 casas em 5 variantes arredondadas, sem sobreposição entre elas e todas de frente pra rua.
- Estação, praça com chafariz e Café Boulevard.
- Centro com 203 prédios de 6 tipos.
- Casa da família, mansão abandonada e casa do mangaká.

## Decisões do usuário para a rodada grande (2026-12-07)
1. Mapa: encher a ilha toda (~4500×4000), seguindo a vista aérea do mangá.
2. Ordem: DESEMPENHO PRIMEIRO, depois casas → sobreposições → ruas → mapa → esgoto → placas.
3. Janelas: interior falso, mas com detalhes de casa (móveis, cortina, quadro, luz) para não ficar seco.
4. Textura das paredes: sutil, estilo cenário de anime.
5. Esgoto: rede de túneis embaixo das ruas principais, com 4–6 salões abertos para PVP e entradas por bueiros/escadas.
6. Telhados: caminhos para subir andando (escadas de incêndio, caixas, muros) e colisão boa para quem pula com poder.
7. Qualidade: detecta celular e entra no modo leve automaticamente, mas tem botão no menu para trocar.
8. Postes em todas as ruas; os fios só aparecem perto do jogador.
9. Interiores: lugares famosos, lojinhas de esquina e esconderijos de missão.
10. Claude pode apagar e realocar o que não couber; relata no fim. Pode usar o modo Play do Studio à vontade.

## Feito na rodada grande
- v21 — desempenho:
  - colisão simplificada (Hull/Box), sem toque nem sombra nos detalhes;
  - modelos Atomic + StreamingMesh (versão leve de longe);
  - raio de carregamento 192/768;
  - botão "Gráfico: Normal/Leve" (`src/client/QualityClient.client.luau`), automático no celular;
  - tags "Outline" (contornos somem de longe no Leve) e "NearOnly" (fios só perto).
- v25 — casas (HouseVariants3, asset 120852613583190):
  - V1 arrumada;
  - janelas fundas com cômodo falso e vidro transparente;
  - textura de parede 140576209383694 e de telha 76460493449077, via SurfaceAppearance (ColorMap + Color + RoughnessMap 132643056397088);
  - calha, cano, grade e beiral fundo.

### v30 — Chão e ruas (etapa 3)
- Terreno sob ruas/calçadas pintado de Asphalt/Pavement; ruas, meio-fios e bueiros erguidos 0,9 para a grama não atravessar.
- Texturas: asfalto v3 (114216557613178), marcações (86452867915341), zebra (137076399142275), calçada (81208604964193), bueiro (107727933915684).
- 1558 meio-fios, 746 bueiros, 3175 postes + 1605 fios (Beam, só perto), 160 faixas de pedestre, 136 placas de rua JP/PT.
- Grama: cor anime (118,186,82), terra (Ground) em ~metade dos quintais, ~1500 tufos de flor (NearOnly).
- v27: sobreposições — 640 casas movidas, 157 encolhidas, 78 apagadas; 60/60 quintais alcançáveis (pathfinding).

### v34 — Esgoto, placas, telhados
- Esgoto (Workspace.MoriohCho.Sewer, y -53..-28, abaixo da crosta do terreno que vai de -24 a ~+4): 4 braços de ~1550 studs saindo da estação (-450,-800) sob as avenidas, 5 salões PVP 140x140 (hub + 4), pilares, piscina de água suja, passarela elevada com rampas, caixas/barris de cobertura, canos, luz fraca.
  - Tags: PVPZone (1 por salão, atributo HallName), NPCSpawn (salões + túneis a cada 250 studs), MissionSpot (esconderijo em cada salão, atributo Kind="Esconderijo").
  - 20 bueiros de entrada (tag SewerEntrance, ProximityPrompt "Descer", anel amarelo) + escadas de mão embaixo (tag SewerExit, "Subir"). Script: src/server/SewerAccess.server.luau.
  - Escurece ao descer: src/client/SewerClient.client.luau (Y < -24).
  - Layout salvo em ServerStorage.SewerLayout / SewerHalls. Testado andando: os 4 braços levam aos salões.
- Placas: billboard duplicado do porto (farol) removido; todos os 19 billboards com MaxDistance 450.
- Telhados: 101 escadas de incêndio (Street.FireEscapes) nos prédios do centro, lances lado a lado; testado: o personagem sobe até o telhado (3/3).

### v40 — Mapa completo (lugares famosos) + desempenho
- 3 subagentes modelaram no Blender (blender/landmarks_A.py, _B.py, _C.py → LandmarksA/B/C.glb; assets 119388439279627 / 89572221536422 / 121585054877120).
- No mapa (Workspace.MoriohCho.Landmarks), substituindo os blocos cinza: Soba do Rio, Farmácia Sakura, Casa da Garota, Café Luna, Ristorante Sole, Loja Maruta, Sunday Mart (movido ~280 studs para caber), Grand Hotel (heliponto), Colégio Monte das Uvas + Ginásio + Piscina, Estádio (escala 0,6), Usina, Túnel da Floresta (encaixado na serra, estrada aberta por dentro), Cemitério da Colina (4 módulos), Parque Shinmori, Pedra com Rosto, Porto (3 armazéns, 4 tanques, 2 guindastes, 3 píeres, farol, pátio com 34 contêineres coloridos).
- Placas JP+PT em SurfaceGui sobre a peça _Sign de cada um (ServerStorage.LMPlacer = função de posicionamento reutilizável).
- Interiores testados andando: Soba, Sakura, Sole, Luna, Maruta, SunMart, Hotel (saguão), Colégio (hall), Ginásio, Armazém — todos entram.
- Colisão: paredes/pisos com PreciseConvexDecomposition; enfeites sem colisão; Maruta/SunMart com laje invisível (WalkSlab) no térreo.
- Removidos para caber: casas/props sob os novos prédios (~160 itens) e 4 lojas do centro (3 sob a Maruta, 1 na frente do Café Luna).
- Desempenho: peças carregadas no spawn 20479 → 17675 (sem degraus finos nas escadas de incêndio, menos flores); landmarks Atomic + StreamingMesh, contornos com tag Outline, sombras só em peças grandes. Render GPU ~3,7 ms no Studio.
- Pendente: subir telhados do Hotel/SunMart/Maruta pelas escadas de incêndio (modeladas, não testadas andando); trilhos/campo do colégio ainda são greybox; terra marrom em alguns lotes.

### v42 — Correção "casas no céu"
- Causa: LevelOfDetail = StreamingMesh (modelo simplificado de longe) desenhava os proxies das casas pretos e flutuando no céu. Desligado (Disabled) em todos os 2478 modelos. NÃO religar.
- Praça da estação: removidos 34 postes e 93 fios que formavam uma "floresta de postes".

## Rodada de correções (fotos do usuário 1–7) — respostas às 10 perguntas
1. Casa sobreposta/na rua/fora do lote: mover para lugar livre perto; se não couber, apagar.
2. Recuo casa→calçada: 2–3 studs.
3. Escadas de incêndio → trocar por escadas de mão (verticais na parede) só em ALGUNS prédios/casas, não em todos.
4. Postes: metade, um lado da rua só (~60 studs), tirar os que estão no asfalto/dentro de prédios.
5. Passarela da estação (lado norte): pracinha pavimentada ligada à rua, com bicicletas e máquina de bebidas.
6. Esgoto: um pouco mais claro (mais lâmpadas, névoa esverdeada fraca).
7. Balões de nome dos landmarks: só de média distância (~80–450 studs).
8. Dormentes dos trilhos: trocar as 1396 peças por textura.
9. Antigravity desligado hoje — só Claude no Studio.
10. Fotos + versão salva a cada etapa.

### Feito nessa rodada (v53 → v57)
- Sobreposições: Downtown 81 movidos / 7 apagados; casas 1394 movidas / 199 apagadas (recuo 2.5). Re-checagem: 0 conflitos.
- Escadas: escadas de incêndio removidas; RoofLadders em 62 prédios do centro + 50 casas. Subida testada no Play (chega ao telhado).
- Postes: 3020 → 699 (um lado só, ≥52 studs, fora do asfalto/prédios/terreno); 423 fios refeitos, com raycast para não atravessar prédios.
- Pracinha da passarela (Street.OverpassPlaza): piso, 5 bicicletas no bicicletário, 2 máquinas de bebidas, bancos, postes de luz, canteiros.
- Dormentes: 1396 peças → textura `sleepers.png` (rbxassetid://76169387848629) no Ballast (16×4 studs). Script: blender/make_sleeper_texture.py.
- Esgoto: pilares/esconderijos/caixas que bloqueavam corredores movidos/removidos; Sewer.Seal (tampa + paredes externas); terreno/água que invadia o esgoto removido; +85 lâmpadas; SewerClient com luz mais clara + Atmosphere esverdeada.
- Placas: texto afastado da superfície (0.35–0.5) + ZOffset 1 + MaxDistance 420 (fim do pisca-pisca). Balões (tag AreaLabel) só entre 80 e 450 studs (QualityClient).
- Grama atravessando o piso da StarMart e lojas: terreno sob o interior trocado por Pavement.

### Pendências observadas
- Pequenos vazamentos ainda possíveis na junção túnel↔hall (ver de perto no Play).
- [x] Lago/rio perto do Salão 5: fundo fechado em y -22 (verificado, v72); leito trocado de grama para Mud no mapa todo.
- [x] Texto da StationSign: placa nova 36×6 (moldura StationSignFrame; malha Stn_Sign escondida), v72.

## Rodada "interiores + vida + efeitos" (v66 → v72)
- Interiores da estação (módulo `ServerStorage.StationInterior` = `src/build/StationInterior.luau`, rodar `require(...:Clone()).build()`):
  - hall térreo de estação japonesa;
  - 2º andar com sala de espera, sala do chefe e sala de controle;
  - torre com sala misteriosa e passagem secreta (quadro ↔ estante da loja de mangá);
  - ala de lojas: fliperama, padaria + lámen, mangá, souvenir + floricultura e loja de itens "em breve".
  - Colisão por paredes invisíveis (Interiors.Colliders); Stn_Wall sem colisão.
- Interações novas (Interactables): IxToast, IxAnnounce, IxPose, IxPortal, IxSecret.
- `src/server/StationLife.server.luau`:
  - dia/noite de 20 min (atributo `Lighting.ClockOverride` fixa a hora para testes; deixar vazio no place);
  - caminho do trem;
  - 8 NPCs andando pela estação.
- `src/client/TrainClient.client.luau`: trem de 3 vagões que para na estação, com portas, sons e legenda de anúncio.
- `src/client/AmbienceClient.client.luau`:
  - janelas e postes acesos à noite;
  - pétalas e folhas;
  - pássaros e gaivotas;
  - vapor e fumaça;
  - ゴゴゴ nos lugares misteriosos (ligado por distância);
  - linhas de velocidade e sons por zona.
  - Esconde a casca de contorno (`*_Outline`) quando a câmera está dentro dela, porque vista por dentro ela deixava a plataforma preta.
- MoriohClient: CanvasGroups de distrito/chefe agora ficam com Visible=false quando escondidos (o "ゴ ゴ ゴ ゴ" aparecia fixo na tela).
- v72:
  - campo + pista de atletismo do colégio (Landmarks.SchoolGround) no lugar do greybox;
  - 8 luminárias na plataforma (PlatformLamps, acendem à noite);
  - escadas de mão até o telhado do Hotel, SunMart e Maruta, testadas no Play: chegam ao telhado;
  - colisor de telhado na SunMart (RoofCollider).
- "Terra marrom nos lotes": verificado, as manchas são os arrozais (Mud) e quintais com terra de propósito; nada a corrigir.

## Rodada 3 — respostas do usuário (2026-12-08)
- Céu da parte 4 (amarelo-mostarda, nuvens menta, montanhas roxas): SEMPRE.
- Bueiros: só alguns viram entrada, escondidos e iguais aos outros (sem anel dourado).
- Contorno: mesma espessura, só corrigir bugs (sumir de perto, blocos pretos).
- Fotos só no final da rodada.
- Colégio:
  - interior no térreo + 2º andar;
  - salas de aula, biblioteca + clube de mangá, cantina + banheiros + ligação com o ginásio;
  - easter egg do espadachim perdido de cabelo verde e 3 espadas (homenagem, nome trocado);
  - dá para sentar nas carteiras, escrever na lousa, abrir armários com segredos; tem sinal e alto-falante;
  - portão de tijolo com ciprestes.
- Parque 1,5x maior: cerejeiras + piquenique, playground + quadra, barracas + coreto.
- Café Luna: kissaten retrô.
  - Dá para sentar e pedir; tem vitrola, garçom NPC e segredo JoJo.
  - Easter egg do Dio da parte 7.
  - O velho Joseph (pt3) tomando café com o Jotaro (pt3), com quem dá para conversar.
  - Nomes sempre alterados.
- Cemitério:
  - túmulos de TODOS os personagens mortos das partes 1–3 (heróis + vilões), destacados, cada um com referência ao personagem;
  - fantasmas só à noite;
  - lanternas + névoa, corvos + árvores.
  - Túmulos abrem com uma task liberada só após zerar o jogo (sem dica; flag ZerouJogo); recompensa = outfit + stand do personagem (gancho, sistema ainda não existe).
  - Túmulo maior secreto: abre após todos os outros; o Dio está vivo e preso lá.
- Casa tradicional: aplainar o terreno, alinhar com a estrada, quintal.
- Farol: quebra-mar de pedras até o fundo.
- Manchas marrons nos morros: trocar por rocha nas partes íngremes.
- Texturas: "nos mínimos detalhes de TUDO", replicar fielmente o anime (pesquisar fotos).
- Desempenho: misto — detalhe perto, leve de longe; modo Leve corta partículas/névoa.
- Apps: Blender + geração do Roblox + Figma/Weave, como fizer sentido.
- Ordem: bugs primeiro, depois lugares novos, depois texturas.

## Rodada 3 — feito (2026-12-08, place versão 98)
- Contorno da estação refeito (casco com normais corretas, asset 111935951716089); pavilhão da entrada refeito com Parts.
- Esgoto: sem anéis dourados; entradas discretas em bueiros comuns; cantos dos túneis corrigidos.
- Farol assentado + quebra-mar de rocha até o fundo (fundo do mar em Basalt).
- SunMart: letreiro em JP no painel e em PT na marquise.
- Casa tradicional girada/alinhada à Kira_Rd, terreno aplainado, quintal.
- Céu JoJo dia/noite (skyboxes geradas), morros com rocha nas encostas, variante AnimeGrass.
- Colégio: térreo + 1º andar (School_v2, asset 124368623830042; backup em ServerStorage.School_v1_backup e blender/landmarks_B_pre_school_interior.py).
  - Interior em src/build/SchoolInterior.luau; scripts SchoolLife (lousa filtrada, sentar, sinal 8h/12h30/16h) + SchoolClient.
  - Malhas do colégio/Luna com RenderFidelity Precise (o Automatic sumia com pisos grandes).
- Café Luna: src/build/CafeInterior.luau (lambri + reboco, cortinas, luzes, booths/banquetas com assento, Mestre, Joseff + Jotaru, vitrola com 2 discos, cerejas "rero rero", pôster Steel Bowl Run + dinossaurinho).
  - CafeLife (pedido → item na mão, 5 itens) + CafeClient (cardápio, falas, disco girando).
- Parque: src/build/ParkExpansion.luau (bosque de cerejeiras + hanami ao norte, quadra de basquete a oeste, 4 barracas + coreto ao sul), ParkLife (arremesso, cestas, lanternas à noite).
- Cemitério: src/build/CemeteryBuild.luau (terraços de rocha, escadarias, Ala dos Heróis com 14 túmulos partes 1–3, fantasmas à noite, tōrō, ciprestes, corvos, névoa, cripta secreta do Dyo).
  - CemeteryLife/CemeteryClient. Túmulos: só com ZerouJogo; cripta: só depois de abrir todos. Gancho: ServerStorage.CemeteryEvents.TombOpened(player, id, reward).
  - Painel admin (/adm ou F2) → Mundo → "Zerou o jogo" para testar.
- Texturas pintadas de terreno: AnimeRock (129475511803984), AnimeDirt/AnimeMud (113877300859082), AnimeSand (129191198539919), AnimeLeafy (grama). Script: blender/make_terrain_paint.py.
- Modo Leve corta pétalas, névoa e incenso.

### Pendências da rodada 3
- Recompensas reais (traje + stand) ainda não existem: só o evento TombOpened.
- Teto do colégio aparece arroxeado pela luz ambiente (dá para clarear com luz interna se incomodar).
- Texturas "fiéis ao anime" foram feitas no terreno; fachadas/prédios ainda usam cores chapadas (próxima rodada: texturas por prédio).
- Asset 203785492 dá erro de tipo no console (antigo, não é desta rodada).

## Destruição de casas — V1–V5, mini blocos (2026-12-08)
- Cada casa é quebrada no Blender em 2 níveis que se encaixam (blender/fracture_house.py → fracture_variant):
  - blocos MÉDIOS (~4,5 studs, grade de 1,35 m): ~240–270 por casa;
  - MINI blocos (~1,5 studs, tamanho de cabeça), 3×3×3 dentro de cada médio: ~4.300–5.100 por casa.
  - A casa quebrada usa só os médios. O médio que leva golpe vira mini blocos (só ele), então a casa continua leve.
  - Saída em blender/destruct/: <V>_medium.glb, <V>_fine.glb (+ _fine2.glb se passar de 20 MB), <V>_destruct.json.
  - O json tem as cores de cada bloco e o médio "pai" de cada mini; vai também para
    src/build/DestructColors/<V>.json (Rojo → ServerStorage.DestructColors).
  - Montagem: src/build/DestructionPrep.luau → ServerStorage.DestructTemplates.<V> (pastas Medium e Fine).
- Assets (modelos):
  - V1: médio 78286016000084, mini 80785299724257.
  - V2: médio 75584341470259, mini 78818953625633.
  - V3: médio 73059394151025, mini 107599843823376 + 82029824949335.
  - V4: médio 84678388579301, mini 76829485110537.
  - V5: médio 133337660682926, mini 78341813290625 + 109198863134375.
- Paletas (imagens): V1 128438413616042, V2 127475579206912, V3 107863293680712, V4 105537470850464, V5 139894297947350.
- Encaixe (offset, com k = 1/0,28): alinha a caixa dos blocos com a da casa original. RefSize = largura de <V>_Wall × k
  (V1 35, V2 26,429, V3 27,857, V4 25,714, V5 20,714).
- Servidor: src/server/Destruction.server.luau.
  - Cada golpe quebra os N mini blocos mais perto do ponto do golpe.
  - Soco ORA: 4–5 blocos, alcance 3. Golpe forte: 12–16, alcance 6. Área: 55–70, alcance 14.
  - Gancho para stands: ServerStorage.DestructionEvents.Hit:Invoke(pos, count, reach, player?) → nº de blocos quebrados.
  - Gravidade: o mini bloco sem caminho de vizinhos vivos até o chão desaba. Um médio que cai inteiro sai como uma peça só.
  - Reconstrói após 75 s sem golpes e sem ninguém dentro. No máximo 10 casas quebradas ao mesmo tempo.
- Cliente: src/client/DestructionClient.client.luau.
  - O médio só some depois que os mini blocos dele carregaram (não pisca buraco).
  - O mini bloco atingido voa inteiro. O médio que cai esfarela em entulho ao bater no chão.
  - Física só local. Reconstrução "rebobinar" limitada a 220 pedaços voando (50 no modo Leve).
- Teste: painel admin → Mundo → "Pegar Soco do Stand" (clique/segurar = ORA, F = forte, G = área) e "Reconstruir casas agora".

### Pendências da destruição
- V3: a faixa de janela do 2º andar deixa uns triângulos pretos no corte (vidro escuro). Dá para clarear o tom "_in" do vidro.
- Golpe de área num PC fraco: chega a ~600 peças soltas; ver FPS e, se precisar, baixar o limite.
- Sem sons (impacto, desabamento, rebobinar).
- Testar no celular de verdade (limite de 150 peças no modo Leve).
- Prédios especiais (colégio, café, cripta, estação) continuam indestrutíveis.

### Casas brancas ao quebrar — corrigido (2026-12-08, versão 109)
- Causa: a textura de cor (SurfaceAppearance.ColorMap) dos blocos não era baixada sozinha; só a malha.
- Correção: o cliente pré-carrega os ids das texturas (tabela TEXTURES no DestructionClient) ao entrar,
  e a casa original só some localmente (LocalTransparencyModifier) depois que os blocos carregam (máx. 2,5 s).
- Se trocar a paleta de alguma variante no DestructionPrep, atualizar TEXTURES no cliente também.

## Destruição realista + Stands/PvP (2026-12-08, versão 114)
Feito:
- Entulho com física fica no chão até a casa reconstruir; "dorme" parado (Anchored, grupo Rubble) e acorda/leva chute quando o jogador passa correndo. Limite 900 peças PC / 220 Leve.
- Estrutura: casa sem chão suficiente (térreo destruído) desaba inteira; pedaço longe de pilar (vão maior que o da casa inteira) cai. A conta roda 0,2 s depois do golpe.
- Dano de desabamento pelo volume que cai em cima (bloco pequeno não machuca; andar inteiro tira até 85), na hora em que o entulho chega.
- Stands: src/shared/StandData.luau (4 stands provisórios: The Wold, Crazy Diamord, Stand 3, Stand 4, com skins), src/server/Stands.server.luau, src/client/StandClient.client.luau.
- Flechas no mapa (12, reaparecem em 90 s), roleta ao usar, Q invoca boneco de teste, M1 rajada, Z X C V habilidades, F defesa, R esquiva (tecla provisória), energia, recarga, zona segura (estabelecimentos + spawn, só fora de combate), HUD à direita, botões móveis no celular (✎ Botões), DataStore StandProfile_v1.
Pendente:
- Ajustar HUD ao print do GPO que o usuário vai mandar; números de dano; tecla da esquiva.
- Testar PvP com 2 jogadores (Studio > Test > 2 Players) e no celular.
- DataStore só funciona no Studio com "Enable Studio Access to API Services" ligado.
- Modelos/VFX/animação dos 4 stands; sons próprios (hoje são sons livres da Creator Store).
- Móveis destrutíveis; escola/hospital/café destrutíveis com regeneração rápida (precisam passar pelo fracture do Blender).

## Sem roleta, HUD de vidro, níveis, Rokakaca, móveis e cafés destrutíveis (2026-12-08, versão 120)
Feito:
- Flecha dá o stand na hora (cartão simples, sem roleta). Rokakaca (fruta no mapa, 6, reaparece em 120 s) tira o stand.
- HUD fino e arredondado em vidro translúcido; texto sem degradê.
- Defesa (F) recebe só 10% do dano; Z do The Wold/Crazy Diamord, giro do Stand 3 e smash do Stand 4 quebram a defesa -> DESNORTEADO (2,2 s, borrão + câmera balançando). Energia zerada segurando defesa também quebra.
- Nível/XP/pontos (máx. 300, 3 pontos por nível): Força (+2% dano), Estamina (+3 energia), Vida (+4 HP), Defesa (-0,5% dano, máx. 40%). Botão Status.
- Móveis: Props.server.luau quebra ~11 mil peças (Landmarks, Icons, postes, placas, flores); peças grandes viram cubinhos de ~1,5 stud. Regenera em 45 s (18 s em Escola/Luna/Café Boulevard).
- Cafés Luna e Café Boulevard: casca inteira quebra (templates DestructTemplates.Luna 168/2083 e Cafe 269/2259), regenera em 18 s (atributo RegenTime no modelo).
  Assets: Luna_Medium 119463099307094, Luna_Fine 99282930947542, Luna paleta 87276920986878; Cafe_Medium 125633094711293, Cafe_Fine 108027278229525, Cafe paleta 105784469077071.
  Dica: o insert_asset gira o modelo importado (~36°); antes do build zerar a rotação (PivotTo(CFrame.new(pos))) e alinhar o Fine pelo canto mínimo do Medium.
- DestructColors: V1..V5 renomeados para .luau (o Rojo travava a pasta tentando ler como JSON); Luna/Cafe são .json de verdade.
Pendente:
- Casca da Escola (243x82x245 studs) grande demais para o fracture de 1,5 stud de uma vez: fazer com blocos maiores ou por alas. Móveis de dentro já quebram.
- Hospital não existe no mapa (tem o Hotel).
- Testar PvP com 2 jogadores; ligar acesso de API no Studio para salvar.
