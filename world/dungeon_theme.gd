class_name DungeonTheme
extends RefCounted
## O visual de uma dungeon: o atlas das casas, os enfeites e a luz.
##
## Tutorial de pedra, capítulo 1 castelo, 2 gelo, 3 ruínas com mato, 4 canil,
## 5 moinho, 6 torre no céu, 7 mina e 8 castelo final. Os enfeites são só
## desenho, nenhum tem colisão.

## A água das poças, na ordem da folha delas (tools/pixel/water.py).
enum Water { NONE = -1, CLEAR, MOSSY }

## Quantos tons há na rampa do piso e na da parede.
const RAMP := 7
const TORCH := preload("res://art/torch.res")
const CANDELABRA := preload("res://art/candelabra.res")
const DAY_SHAFT := preload("res://art/day_shaft.res")
const LANTERN := preload("res://art/mine_lantern.res")
const TORCH_FLAME := preload("res://art/flame.res")
const CANDLE_FLAME := preload("res://art/candle_flame.res")
## Onde a chama nasce, a partir do canto do enfeite.
const TORCH_WICKS: Array[Vector2] = [Vector2(8.0, 6.0)]
const CANDLE_WICKS: Array[Vector2] = [Vector2(4.0, 10.0), Vector2(14.0, 10.0), Vector2(24.0, 10.0)]
## Os outros castiçais do castelo, que se revezam com o inteiro para uma parede comprida não
## parecer um carimbo: o de uma vela mais gasta, o de uma apagada e o de duas. Depois do desenho,
## onde nasce cada chama e onde sobe a fumaça. A luz é a mesma em todos.
const WORN_CANDELABRAS: Array[Array] = [
	[
		preload("res://art/candelabra_short.res"),
		[Vector2(4.0, 14.0), Vector2(14.0, 10.0), Vector2(24.0, 10.0)],
		[],
	],
	[
		preload("res://art/candelabra_out.res"),
		[Vector2(4.0, 10.0), Vector2(14.0, 10.0)],
		[Vector2(24.0, 12.0)],
	],
	[preload("res://art/candelabra_pair.res"), [Vector2(4.0, 10.0), Vector2(24.0, 10.0)], []],
]
const SIDE_WICK := Vector2(19.0, 9.0) * ArtTexture.PIXEL
## Quanto o pavio do lampião do moinho, que fica dentro do vidro, está abaixo do da tocha.
const LAMP_DROP := 15.0 * ArtTexture.PIXEL
## As mesmas luminárias nas paredes dos lados, pela de frente: a que sai da parede do oeste, a
## que sai da do leste e onde a chama nasce na primeira.
const SIDE_LAMPS := {
	TORCH:
	[
		preload("res://art/torch_west.res"),
		preload("res://art/torch_east.res"),
		[SIDE_WICK],
	],
	CANDELABRA:
	[
		preload("res://art/candelabra_west.res"),
		preload("res://art/candelabra_east.res"),
		[Vector2(16.0, 12.0) * ArtTexture.PIXEL, Vector2(29.0, 14.0) * ArtTexture.PIXEL],
	],
	LANTERN:
	[
		preload("res://art/mine_lantern_west.res"),
		preload("res://art/mine_lantern_east.res"),
		[],
	],
}
const BONES := preload("res://art/bones_pile.res")
const LAKE := preload("res://art/ice_floor.res")
## Tema de cada capítulo. O resto é de pedra.
const BY_CHAPTER := {
	1: "castle",
	2: "ice",
	3: "moss",
	4: "kennel",
	5: "windmill",
	6: "sky",
	7: "mine",
	8: "keep",
}
## As peças dos trechos largos de piso de cada tema, em casas, na ordem da folha delas
## (tools/pixel/patches.py): primeiro as que alguém assentou ali e depois as do tempo.
const PATCHES := {
	"stone": [[Vector2i(3, 3), Vector2i(2, 2), Vector2i(3, 2)], [Vector2i(4, 2)]],
	"castle": [[Vector2i(3, 3), Vector2i(4, 2), Vector2i(3, 2)], [Vector2i(4, 2)]],
	"ice": [[Vector2i(4, 3)], [Vector2i(4, 2), Vector2i(3, 2), Vector2i(3, 3)]],
	"moss": [[Vector2i(4, 3), Vector2i(3, 2)], [Vector2i(4, 3), Vector2i(4, 2)]],
	"kennel": [[Vector2i(3, 2)], [Vector2i(2, 2), Vector2i(3, 2), Vector2i(4, 3)]],
	"windmill": [[Vector2i(3, 3), Vector2i(2, 2)], [Vector2i(4, 3), Vector2i(3, 2)]],
	"sky": [[Vector2i(3, 3), Vector2i(4, 2)], [Vector2i(4, 3), Vector2i(2, 2)]],
	"mine": [[Vector2i(4, 2)], [Vector2i(4, 3), Vector2i(3, 2), Vector2i(2, 2)]],
	"keep": [[Vector2i(4, 2), Vector2i(3, 3)], [Vector2i(3, 3), Vector2i(3, 2)]],
}
## Os temas que têm pedestais para os blocos soltos de 2x2 casas (Pedestal).
const WITH_PEDESTALS: Array[String] = ["ice", "moss", "kennel", "sky", "mine", "keep"]
## Os temas com o piso gasto de porta a porta. Os castelos têm a passadeira, e na torre o caminho é
## a própria ilha.
const WITH_TRAIL: Array[String] = ["stone", "ice", "moss", "kennel", "windmill", "mine"]
## Quantas casas tem cada faixa da folha dos trechos largos. Há uma para cada altura do piso, um tom
## mais claro que a de baixo.
const PATCH_ROW := 3
const FIRE_LIGHT := Color(0.98, 0.56, 0.20)
## A da lareira e a do forno, mais forte que a das tochas dos lados.
const HEARTH_LIGHT := Color(1.60, 0.84, 0.28)
const ICE_LIGHT := Color(0.46, 0.80, 0.96)
const MUSHROOM_LIGHT := Color(0.24, 0.66, 0.54)
const DAY_LIGHT := Color(0.34, 0.31, 0.22)
const NIGHT_LIGHT := Color(0.26, 0.22, 0.36)
## Até onde chega a luz de uma tocha e a de uma fornalha, em pixels do mundo, e onde fica o
## fogo na lareira.
const TORCH_REACH := 170.0
const FURNACE_REACH := 96.0
const HEARTH_FIRE := Vector2(27.0, 36.0)

var name := "stone"
var atlas: Texture2D
## As paredes que uma explosão abre e os pedaços delas.
var breach: SpriteSheet
## Pedaços e poeira do piso.
var rubble: SpriteSheet
## Tons do tema, do escuro ao claro: os do piso em cima e os da parede embaixo. E as mesmas
## cores numa lista, RAMP de cada, na mesma ordem.
var tones: Texture2D
var colors := PackedColorArray()
## A coluna que fica solta no meio do chão.
var pillar: Texture2D
## Os pedestais que tomam o lugar dos blocos soltos de 2x2 casas (Pedestal), ou nada, no tema
## em que esse bloco é de parede.
var pedestals: SpriteSheet
## Fundo dos buracos, as nuvens ou a névoa que correm sobre ele e quanto ele
## mesmo anda, em pixels do mundo por segundo (PitCanvas).
var pit := "res://art/pit_dark.res"
var pit_clouds := ""
var pit_drift := Vector2(2.0, 0.6)
## O andar de baixo, visto pelos buracos que levam a ele, e a orla dos que ficam soltos no
## meio de um vão (PitClearing).
var pit_below := "res://art/pit_dark.res"
var pit_clearing: SpriteSheet
## O vão é o céu aberto, e o que há em volta dele está solto no ar: sem parede de buraco nem
## sombra dos lados (RoomPainter).
var open_sky := false
## A sombra das paredes começa na diagonal na ponta delas, em vez de um corte reto (RoomPainter).
var slants_shade := false
## Luz que sobe do fundo dos buracos. Preto é nenhuma.
var pit_glow := Color.BLACK
## O atlas traz a parede do abismo, com a luz dele no pé (TileAtlas.ABYSS_FACE).
var lit_abyss := false
## Cor em que some quem cai num buraco.
var depth := Color(0.05, 0.05, 0.14)
var sconce: Texture2D
## Chama das tochas. A lanterna não tem chama à vista, só a luz.
var flame: SpriteSheet
## As luminárias que se revezam na parede do norte, todas do tamanho de sconce, com o desenho,
## os pavios acesos e os que só soltam fumaça de cada uma.
var sconces: Array[Array] = []
var brackets: Array[Texture2D] = []
var side_wicks: Array[Vector2] = []
## O que fica pendurado entre as tochas (RoomDecor), em quantos de cada cem vãos, e o que
## fica pelo chão (RoomFloor). A que vem duas vezes na lista aparece mais.
var hangings: Array[Texture2D] = []
var hanging_chance := 100
## O que se mexe entre as peças de parede e as grandes: a folha em laço, pelo
## desenho parado.
var loops := {}
## A luz que cada janela põe no piso, pelo desenho da janela, e o clarão em
## volta dela.
var window_lights := {}
var window_glow := DAY_LIGHT
## A luz que vem do teto (RoomDecor): a mancha dela no piso, os raios que descem até ali e o
## clarão. Uma vez por salão, no meio escuro dele. Nas ruínas ela procura antes a peça do
## centro da sala.
var skylight: Texture2D
var sky_shaft: Texture2D
var sky_glow := DAY_LIGHT
var lights_emblem := false
## O lampião pendurado que faz a mesma coisa onde não há céu por cima.
var ceiling_lamp: Texture2D
var floor_props: Array[Texture2D] = []
## Os montes de neve encostados no pé da parede do norte, onde há neve (RoomFloor).
var drifts: Array[Texture2D] = []
## A folha das peças dos trechos largos de piso (FloorPatches), o pedaço de cada uma nela, em
## casas, onde cada uma já saiu nesta dungeon e quantas, das primeiras, vão aos pares.
var patches: Texture2D
var patch_pieces: Array[Rect2i] = []
var patch_places: Array[Array] = []
var patch_pairs := 0
## O que se junta nos cantos da sala (RoomCorners) e a folha com os desenhos.
var corners: Array[StringName] = []
var corner_sheet: SpriteSheet
## O que liga as passagens da sala (FloorPath): os trilhos da mina ou, nos castelos, a
## passadeira.
var track: Texture2D
## O piso gasto de porta a porta (tools/pixel/trail.py), só nos temas de WITH_TRAIL.
var trail: Texture2D
## Peças grandes em pé junto das paredes, aos pares (RoomDecor): a guarda, que
## fica sempre nas colunas mais perto do meio, as que se revezam pelas demais e
## quantos pares delas cabem numa tela.
var guard: Texture2D
var furniture: Array[Texture2D] = []
var pairs := 2
## As que ficam sozinhas no meio da parede do norte, uma por sala.
var features: Array[Texture2D] = []
## A vez de cada peça pendurada, em pé ou solta no chão, de sala em sala.
var turns := PieceTurns.new()
## O fogo das peças grandes, pelo desenho: onde ele fica, a partir do canto dela, até onde
## a luz chega, em pixels do mundo, e a cor.
var embers := {}
## O que só a sala do chefe tem: a peça no meio da parede do fundo e a do chão, no
## lugar da do centro das outras salas. Com lair_hangs, a da parede fica presa nela,
## por cima do abismo.
var lair: Texture2D
var arena: Texture2D
## O que o chefe revolveu do chão, com a peça do centro no meio dele, embaixo dela e dos trilhos.
var burrows: Texture2D
var lair_hangs := false
## Chances, de 0 a 100, por casa.
var decal_chance := 14
var wall_detail_chance := 9
## O tamanho das peças do centro da sala, em casas. As salas vizinhas se revezam
## entre elas, a partir da primeira ou da segunda. Nos castelos a primeira é um
## tapete, que não reflete.
var emblems: Array[Vector2i] = [Vector2i(4, 4), Vector2i(4, 4)]
var first_emblem := 0
var rug := false
## Na torre o meio da sala quase sempre é céu, e a peça vai para o maior pedaço
## de piso.
var loose_emblems := false
## Quanto o piso polido reflete quem anda nele, de 0 a 1.
var shine := 0.0
## O gelo liso do chão, a chapa e a beirada dela (IceField): um lago ou, no moinho, as próprias
## tábuas congeladas.
var ice: Texture2D = LAKE
## A água que pinga do teto e fica em poças no chão.
var water := Water.NONE
## O chão, para as pegadas (PawPrints).
var soil := PawPrints.HARD
## Os bichinhos que moram ali (Habitat): o que anda no chão e a toca dele na parede, a
## plumagem do bando e os peixes embaixo do piso.
var critter := ""
var den: Texture2D
var flock := ""
var has_fish := false
## Cor do ambiente longe das tochas, que multiplica o que está na tela. Perto
## delas a luz passa de 1 e clareia (world/lighting/lighting.gd).
var ambient := Color(0.75, 0.76, 0.92)
var torch_light := FIRE_LIGHT
## Cor da luz que sai da sala do chefe quando o portão dela se abre (GateBurst), da paleta. Onde o
## piso é claro ela é mais escura, porque se soma a ele e estouraria no branco.
var gate_light := Color(0.97, 0.69, 0.35)
## Sombra das nuvens, nos lugares a céu aberto.
var clouds := 0.0


static func for_chapter(chapter: int) -> DungeonTheme:
	return by_name(BY_CHAPTER.get(chapter, "stone"))


static func stone() -> DungeonTheme:
	return by_name("stone")


## Os temas das salas que fogem do da dungeon, pela primeira casa de cada uma. As que pedem o
## mesmo dividem um só, e com ele a vez das peças. As de pedra debaixo do castelo usam a
## luminária dele: a tocha tem o copo do braseiro, e a sala das brasas é uma delas.
static func for_rooms(names: Dictionary, home: DungeonTheme) -> Dictionary:
	var made := {}
	var themes := {}
	for corner: Vector2i in names:
		var theme_name: String = names[corner]
		if not made.has(theme_name):
			made[theme_name] = by_name(theme_name)
			if theme_name == "stone":
				made[theme_name]._light_as(home)
		themes[corner] = made[theme_name]
	return themes


## Tema pelo nome. Nome desconhecido cai na pedra.
static func by_name(theme_name: String) -> DungeonTheme:
	var theme := DungeonTheme.new()
	theme.name = theme_name
	match theme_name:
		"castle":
			theme.corners = [&"drape", &"web", &"roses"]
			theme._light_with(CANDELABRA, CANDLE_FLAME, CANDLE_WICKS)
			# O inteiro vem duas vezes, e a vela apagada, uma.
			theme.sconces += WORN_CANDELABRAS + theme.sconces
			var window: Texture2D = load("res://art/castle_window.res")
			theme._open_window(window, load("res://art/castle_light.res"))
			theme._hang(load("res://art/banner.res"), load("res://art/banner_loop.res"))
			theme._hang(load("res://art/portrait.res"))
			theme._hang(window)
			theme._hang(
				load("res://art/fish_tapestry.res"), load("res://art/fish_tapestry_loop.res")
			)
			theme._hang(load("res://art/duchess.res"))
			theme.window_glow = Color(0.34, 0.20, 0.36)
			theme._stand(load("res://art/bookcase.res"))
			theme._stand(load("res://art/clock.res"), load("res://art/clock_loop.res"))
			theme._stand(load("res://art/armchair.res"))
			theme._stand(load("res://art/globe.res"))
			theme._stand(
				load("res://art/scratching_post.res"), load("res://art/scratching_post_loop.res")
			)
			var table: Texture2D = load("res://art/laid_table.res")
			theme._stand(table, load("res://art/laid_table_loop.res"))
			theme._kindle(table, Vector2(22.0, 11.0), FURNACE_REACH)
			var hearth: Texture2D = load("res://art/hearth_castle.res")
			theme._feature(hearth, load("res://art/hearth_castle_loop.res"))
			theme._kindle(hearth, HEARTH_FIRE, TORCH_REACH)
			theme._feature(load("res://art/organ.res"))
			theme._feature(load("res://art/aquarium.res"), load("res://art/aquarium_loop.res"))
			var king: Texture2D = load("res://art/royal_portrait.res")
			theme._feature(king, load("res://art/royal_portrait_loop.res"))
			theme._kindle(king, Vector2(27.0, 20.0), TORCH_REACH)
			theme._host_boss(
				load("res://art/lair_castle.res"),
				load("res://art/arena_castle.res"),
				null,
				load("res://art/lair_castle_light.res")
			)
			theme._lay_rug()
			theme._house("mouse_brown")
			# O poço do pátio dá na adega, que é de pedra.
			theme.pit_below = "res://art/pit_below_stone.res"
			theme.first_emblem = 1
			theme.shine = 0.24
			theme.ambient = Color(0.85, 0.79, 0.95)
			theme.gate_light = Color(0.87, 0.50, 0.22)
		"ice":
			theme.corners = [&"snow", &"seep", &"shrub"]
			theme._light_own()
			theme._hang(load("res://art/mitten_line.res"), load("res://art/mitten_line_loop.res"))
			theme._hang(load("res://art/trophy_fish.res"))
			theme._hang(load("res://art/snowshoes.res"))
			theme.drifts = [
				load("res://art/drift_west.res"),
				load("res://art/drift_small_east.res"),
				load("res://art/drift_low.res"),
				load("res://art/drift_east.res"),
				load("res://art/drift_small_west.res"),
			]
			var litter: Array[Texture2D] = [
				load("res://art/branch_dry.res"),
				load("res://art/stones_capped.res"),
				load("res://art/branch_bent.res"),
				load("res://art/stones_few.res"),
			]
			# A luva aparece menos.
			theme.floor_props = litter + litter
			theme.floor_props.append(load("res://art/mitten_lost.res"))
			theme._stand(load("res://art/snow_hound.res"))
			theme._stand(load("res://art/fish_rack.res"))
			var lantern: Texture2D = load("res://art/snow_lantern.res")
			theme._stand(lantern, load("res://art/snow_lantern_loop.res"))
			theme._kindle(lantern, Vector2(19.0, 27.0), TORCH_REACH)
			theme._stand(load("res://art/ski_rack.res"))
			theme._stand(load("res://art/snow_seal.res"))
			theme._stand(load("res://art/sled.res"))
			theme._stand(load("res://art/wood_shed.res"))
			theme._feature(load("res://art/igloo.res"))
			theme._feature(load("res://art/longship.res"))
			var camp: Texture2D = load("res://art/camp_fire.res")
			theme._feature(camp, load("res://art/camp_fire_loop.res"))
			theme._kindle(camp, Vector2(27.0, 38.0), TORCH_REACH)
			theme._host_boss(load("res://art/lair_ice.res"), load("res://art/arena_ice.res"))
			theme.has_fish = true
			theme.slants_shade = true
			theme.wall_detail_chance = 34
			theme.soil = &"frost"
			theme.ambient = Color(0.84, 0.90, 1.0)
			theme.gate_light = Color(0.35, 0.58, 0.78)
			theme.torch_light = ICE_LIGHT
		"moss":
			theme.corners = [&"roots", &"fern", &"mushrooms"]
			theme._light_own()
			theme.floor_props = [
				BONES,
				load("res://art/grass_tuft.res"),
				load("res://art/idol_shard.res"),
				load("res://art/root_loop.res"),
			]
			theme._stand(load("res://art/cat_idol.res"))
			theme._stand(load("res://art/broken_column.res"))
			theme._stand(load("res://art/seated_cat.res"))
			theme._stand(load("res://art/nested_cat.res"), load("res://art/nested_cat_loop.res"))
			var trunk: Texture2D = load("res://art/mushroom_log.res")
			theme._stand(trunk, load("res://art/mushroom_log_loop.res"))
			theme._kindle(trunk, Vector2(22.0, 15.0), FURNACE_REACH, MUSHROOM_LIGHT)
			theme._feature(load("res://art/old_roots.res"))
			theme._feature(load("res://art/stele.res"))
			theme._feature(
				load("res://art/mossy_fountain.res"), load("res://art/mossy_fountain_loop.res")
			)
			theme._feature(load("res://art/owl_tree.res"), load("res://art/owl_tree_loop.res"))
			var vines: Texture2D = load("res://art/hanging_vines.res")
			theme._hang(vines, load("res://art/hanging_vines_loop.res"))
			theme._hang(load("res://art/fossil.res"))
			theme._hang(vines)
			theme.hanging_chance = 45
			theme.pairs = 1
			theme.wall_detail_chance = 38
			theme.decal_chance = 20
			theme.water = Water.MOSSY
			theme.critter = "frog"
			theme._host_boss(load("res://art/lair_moss.res"), load("res://art/arena_moss.res"))
			theme._open_roof(load("res://art/sun_pool.res"), load("res://art/sunbeam.res"))
			theme.lights_emblem = true
			theme.first_emblem = 1
			theme.ambient = Color(0.77, 0.83, 0.81)
			theme.gate_light = Color(0.76, 0.89, 0.48)
		"kennel":
			theme.corners = [&"hay", &"leash", &"chain"]
			theme._light_own()
			theme._open_window(
				load("res://art/kennel_bars.res"), load("res://art/kennel_light.res")
			)
			theme._open_roof(load("res://art/kennel_skylight.res"), DAY_SHAFT)
			theme._hang(load("res://art/chain.res"), load("res://art/chain_loop.res"))
			theme._hang(load("res://art/collar_rack.res"))
			theme._hang(load("res://art/wanted_poster.res"))
			theme.floor_props = [
				load("res://art/dog_bowl.res"),
				BONES,
				load("res://art/newspaper.res"),
				load("res://art/slipper.res"),
			]
			theme._stand(load("res://art/dog_house_red.res"))
			theme._stand(load("res://art/kibble.res"))
			theme._stand(load("res://art/hydrant.res"))
			theme._stand(load("res://art/dog_house_teal.res"))
			theme._stand(load("res://art/toy_basket.res"))
			theme._stand(load("res://art/dog_bed.res"))
			theme._feature(load("res://art/trophy_shelf.res"))
			theme._feature(load("res://art/bath_tub.res"))
			theme._feature(load("res://art/cat_tree.res"), load("res://art/cat_tree_loop.res"))
			theme._feature(load("res://art/dog_wheel.res"), load("res://art/dog_wheel_loop.res"))
			theme._house("mouse_gray")
			theme._dig("res://art/pit_bones.res", Vector2.ZERO)
			theme._host_boss(load("res://art/lair_kennel.res"), load("res://art/arena_kennel.res"))
			theme.ambient = Color(0.79, 0.72, 0.78)
		"windmill":
			theme.corners = [&"flour", &"pulley", &"broom", &"web"]
			theme._light_own(LAMP_DROP)
			theme._open_window(load("res://art/sky_window.res"), load("res://art/mill_light.res"))
			theme._open_roof(load("res://art/mill_skylight.res"), DAY_SHAFT)
			theme._hang(load("res://art/gear.res"), load("res://art/gear_loop.res"))
			theme._hang(load("res://art/cuckoo_clock.res"), load("res://art/cuckoo_clock_loop.res"))
			theme.floor_props = [
				load("res://art/flour_sack.res"),
				load("res://art/fallen_sheaf.res"),
				load("res://art/sieve.res"),
				load("res://art/flour_shovel.res"),
			]
			theme.ice = load("res://art/ice_boards.res")
			theme._stand(load("res://art/flour_stack.res"))
			theme._stand(load("res://art/mill_cog.res"), load("res://art/mill_cog_loop.res"))
			theme._stand(load("res://art/dough_table.res"))
			theme._stand(load("res://art/wheat_sheaves.res"))
			theme._stand(load("res://art/weather_cat.res"), load("res://art/weather_cat_loop.res"))
			theme._stand(load("res://art/millstones.res"))
			var oven: Texture2D = load("res://art/bread_oven.res")
			theme._feature(oven, load("res://art/bread_oven_loop.res"))
			theme._kindle(oven, Vector2(27.0, 32.0), TORCH_REACH)
			theme._feature(load("res://art/hopper.res"), load("res://art/hopper_loop.res"))
			theme._feature(
				load("res://art/spinning_wheel.res"), load("res://art/spinning_wheel_loop.res")
			)
			theme._feature(load("res://art/loom.res"), load("res://art/loom_loop.res"))
			theme._house("mouse_white")
			theme.wall_detail_chance = 0
			theme._dig("res://art/pit_beams.res", Vector2.ZERO)
			theme._host_boss(
				load("res://art/lair_windmill.res"),
				load("res://art/arena_windmill.res"),
				load("res://art/lair_windmill_loop.res")
			)
			theme.ambient = Color(0.81, 0.75, 0.73)
		"sky":
			theme.corners = [&"cloud", &"laurel", &"garland"]
			theme._open_window(
				load("res://art/sky_arch.res"), null, load("res://art/sky_arch_loop.res")
			)
			theme._hang(load("res://art/star_banner.res"), load("res://art/star_banner_loop.res"))
			theme._hang(load("res://art/sky_dial.res"), load("res://art/sky_dial_loop.res"))
			theme._hang(load("res://art/wind_chime.res"), load("res://art/wind_chime_loop.res"))
			theme._hang(load("res://art/star_string.res"), load("res://art/star_string_loop.res"))
			theme._hang(load("res://art/laurel_wreath.res"))
			theme._hang(load("res://art/pennants.res"), load("res://art/pennants_loop.res"))
			# Não há tocha entre as peças, e a parede cheia de ponta a ponta cansava.
			theme.hanging_chance = 78
			theme.guard = load("res://art/sky_column.res")
			theme._stand(load("res://art/armillary.res"))
			theme._stand(load("res://art/dovecote.res"))
			theme._stand(load("res://art/star_chart.res"))
			theme._stand(load("res://art/carp_pole.res"), load("res://art/carp_pole_loop.res"))
			theme._stand(load("res://art/telescope.res"))
			theme._feature(load("res://art/winged_hound.res"))
			theme._feature(load("res://art/wind_harp.res"), load("res://art/wind_harp_loop.res"))
			theme._feature(load("res://art/orrery.res"), load("res://art/orrery_loop.res"))
			theme._feature(
				load("res://art/fish_airship.res"), load("res://art/fish_airship_loop.res")
			)
			theme._host_over_pit(
				load("res://art/lair_sky.res"), load("res://art/lair_sky_loop.res")
			)
			theme.flock = "dove"
			theme.shine = 0.26
			theme.decal_chance = 6
			theme.wall_detail_chance = 0
			theme.ambient = Color(1.0, 1.0, 1.0)
			theme.gate_light = Color(0.35, 0.61, 0.88)
			# Fraca, porque passa também pelo céu dos vãos, onde pareceria sombra em água.
			theme.clouds = 0.09
			theme.loose_emblems = true
			theme.open_sky = true
			theme.pit = "res://art/pit_sky.res"
			theme.pit_clouds = "res://art/pit_clouds.res"
			theme.pit_below = "res://art/pit_below_sky.res"
			theme.pit_clearing = load("res://art/pit_clearing.res")
			theme.depth = Color(0.25, 0.49, 0.80)
		"mine":
			theme.corners = [&"rocks", &"brace", &"web"]
			theme._light_with(LANTERN, null, TORCH_WICKS)
			theme._hang(load("res://art/mine_beam.res"))
			theme._hang(load("res://art/helmet_pegs.res"))
			theme._hang(load("res://art/gold_vein.res"), load("res://art/gold_vein_loop.res"))
			theme._hang(load("res://art/glow_shrooms.res"), load("res://art/glow_shrooms_loop.res"))
			theme.ceiling_lamp = load("res://art/ceiling_lamp.res")
			theme.track = load("res://art/mine_track.res")
			theme.emblems = [Vector2i(4, 4)]
			theme.floor_props = [
				load("res://art/mine_ore.res"),
				load("res://art/mine_pick.res"),
				load("res://art/scree.res"),
				load("res://art/rope_coil.res"),
			]
			theme._stand(load("res://art/tool_rack.res"))
			theme._stand(load("res://art/winch.res"))
			theme._stand(load("res://art/gold_scale.res"), load("res://art/gold_scale_loop.res"))
			theme._stand(load("res://art/canary_cage.res"), load("res://art/canary_cage_loop.res"))
			theme._stand(load("res://art/sluice.res"), load("res://art/sluice_loop.res"))
			theme._stand(load("res://art/ore_cart.res"))
			var pump: Texture2D = load("res://art/steam_pump.res")
			theme._feature(pump, load("res://art/steam_pump_loop.res"))
			theme._kindle(pump, Vector2(16.0, 36.0), FURNACE_REACH)
			var furnace: Texture2D = load("res://art/smelter.res")
			theme._feature(furnace, load("res://art/smelter_loop.res"))
			theme._kindle(furnace, Vector2(18.0, 42.0), FURNACE_REACH)
			theme._feature(load("res://art/pit_props.res"))
			theme._feature(load("res://art/drill_cart.res"), load("res://art/drill_cart_loop.res"))
			theme._host_over_pit(
				load("res://art/lair_mine.res"), load("res://art/lair_mine_loop.res")
			)
			theme.burrows = load("res://art/burrows.res")
			theme._house("beetle")
			theme.pairs = 1
			theme.water = Water.CLEAR
			theme.soil = &"mine"
			theme.wall_detail_chance = 0
			theme._dig("res://art/pit_lake.res", Vector2(3.0, 0.0))
			theme.pit_below = "res://art/pit_below_mine.res"
			theme.ambient = Color(0.73, 0.74, 0.89)
			theme.gate_light = Color(0.98, 0.83, 0.37)
		"keep":
			theme.corners = [&"spears", &"chain", &"web"]
			theme._light_own()
			var window: Texture2D = load("res://art/keep_window.res")
			theme._open_window(window, load("res://art/keep_light.res"))
			theme._open_roof(load("res://art/keep_skylight.res"), load("res://art/night_shaft.res"))
			theme.sky_glow = NIGHT_LIGHT
			theme._hang(load("res://art/keep_banner.res"), load("res://art/keep_banner_loop.res"))
			theme._hang(load("res://art/keep_shield.res"))
			theme._hang(window)
			theme._hang(load("res://art/keep_poster.res"))
			theme.window_glow = Color(0.40, 0.14, 0.18)
			theme.guard = load("res://art/keep_armor.res")
			theme._stand(load("res://art/weapon_rack.res"))
			theme._stand(load("res://art/war_table.res"))
			theme._stand(load("res://art/war_drum.res"))
			theme._stand(load("res://art/helm_rack.res"))
			theme._stand(load("res://art/iron_cage.res"))
			var hearth: Texture2D = load("res://art/hearth_keep.res")
			theme._feature(hearth, load("res://art/hearth_keep_loop.res"))
			theme._kindle(hearth, HEARTH_FIRE, TORCH_REACH)
			theme._feature(load("res://art/cat_king.res"))
			var forge: Texture2D = load("res://art/forge.res")
			theme._feature(forge, load("res://art/forge_loop.res"))
			theme._kindle(forge, Vector2(20.0, 29.0), TORCH_REACH)
			var war_map: Texture2D = load("res://art/war_map.res")
			theme._feature(war_map, load("res://art/war_map_loop.res"))
			theme._kindle(war_map, Vector2(37.0, 38.0), TORCH_REACH)
			theme._host_boss(load("res://art/lair_keep.res"), load("res://art/arena_keep.res"))
			theme._lay_rug()
			theme.flock = "raven"
			theme.shine = 0.24
			theme._dig("res://art/pit_lava.res", Vector2(1.5, 0.5))
			theme.pit_glow = Color(0.22, 0.05, 0.03)
			theme.lit_abyss = true
			theme.ambient = Color(0.85, 0.77, 0.87)
			theme.gate_light = Color(0.67, 0.51, 0.89)
		_:
			theme.name = "stone"
			theme.corners = [&"web", &"leaves", &"damp"]
			theme._light_with(TORCH, TORCH_FLAME, TORCH_WICKS)
			theme.floor_props = [
				BONES, load("res://art/rubble.res"), load("res://art/old_helm.res")
			]
			theme._stand(load("res://art/stone_hound.res"))
			theme._stand(load("res://art/fountain.res"), load("res://art/fountain_loop.res"))
			theme._stand(load("res://art/lectern.res"))
			theme._stand(load("res://art/well.res"), load("res://art/well_loop.res"))
			theme._stand(load("res://art/colossus_paw.res"))
			theme._feature(load("res://art/bone_shrine.res"))
			theme._feature(load("res://art/knight_tomb.res"))
			var altar: Texture2D = load("res://art/candle_altar.res")
			theme._feature(altar, load("res://art/candle_altar_loop.res"))
			theme._kindle(altar, Vector2(27.0, 24.0), TORCH_REACH)
			theme._hang(
				load("res://art/bone_tapestry.res"), load("res://art/bone_tapestry_loop.res")
			)
			theme._hang(load("res://art/hound_medallion.res"))
			theme.hanging_chance = 45
			theme._host_boss(
				load("res://art/lair_stone.res"),
				load("res://art/arena_stone.res"),
				load("res://art/lair_stone_loop.res")
			)
			theme._house("mouse_gray")
			theme.pairs = 1
			theme.water = Water.CLEAR
	theme.atlas = load("res://art/tiles_%s.res" % theme.name)
	theme.breach = load("res://art/breach_%s.res" % theme.name)
	theme.rubble = load("res://art/rubble_%s.res" % theme.name)
	theme.corner_sheet = load("res://art/corners_%s.res" % theme.name)
	theme.tones = load("res://art/tones_%s.res" % theme.name)
	theme._list_colors()
	theme.pillar = load("res://art/pillar_%s.res" % theme.name)
	if theme.name in WITH_PEDESTALS:
		theme.pedestals = load("res://art/pedestal_%s.res" % theme.name)
	if theme.name in WITH_TRAIL:
		theme.trail = load("res://art/trail_%s.res" % theme.name)
	theme._cut_patches()
	return theme


## O arco dos portões trancados, na pedra do tema. Só carrega onde há portão.
func doorway() -> SpriteSheet:
	return load("res://art/doorway_%s.res" % name)


## A tira traz cada tom num bloco de 3 pixels.
func _list_colors() -> void:
	var strip := tones.get_image()
	for row: int in 2:
		for step: int in RAMP:
			colors.append(strip.get_pixel(step * 3, row * 3))


func _cut_patches() -> void:
	patches = load("res://art/patches_%s.res" % name)
	patch_pairs = PATCHES[name][0].size()
	var left := 0
	for size: Vector2i in PATCHES[name][0] + PATCHES[name][1]:
		patch_pieces.append(Rect2i(Vector2i(left, 0), size))
		patch_places.append([])
		left += size.x


func _light_with(fixture: Texture2D, sheet: SpriteSheet, points: Array[Vector2]) -> void:
	sconce = fixture
	flame = sheet
	sconces = [[fixture, points, []]]
	var sides: Array = SIDE_LAMPS[fixture]
	brackets.assign(sides.slice(0, 2))
	side_wicks.assign(sides[2])


## A luminária que só este tema tem (tools/pixel/sprites/sconces.py), nas três vistas, e a
## chama dela. A caixa é a da tocha, e o pavio fica no mesmo ponto ou, no lampião do moinho,
## drop abaixo dele.
func _light_own(drop := 0.0) -> void:
	sconce = load("res://art/sconce_%s.res" % name)
	brackets = [
		load("res://art/sconce_%s_west.res" % name), load("res://art/sconce_%s_east.res" % name)
	]
	flame = load("res://art/sconce_%s_flame.res" % name)
	sconces = [[sconce, [TORCH_WICKS[0] + Vector2(0.0, drop)], []]]
	side_wicks = [SIDE_WICK + Vector2(0.0, drop)]


func _light_as(other: DungeonTheme) -> void:
	sconce = other.sconce
	brackets = other.brackets
	flame = other.flame
	sconces = other.sconces
	side_wicks = other.side_wicks


func _hang(piece: Texture2D, loop: SpriteSheet = null) -> void:
	hangings.append(piece)
	if loop:
		loops[piece] = loop


func _stand(piece: Texture2D, loop: SpriteSheet = null) -> void:
	furniture.append(piece)
	if loop:
		loops[piece] = loop


func _feature(piece: Texture2D, loop: SpriteSheet = null) -> void:
	features.append(piece)
	if loop:
		loops[piece] = loop


func _kindle(piece: Texture2D, fire: Vector2, reach: float, color := HEARTH_LIGHT) -> void:
	embers[piece] = [fire, reach, color]


func _host_boss(
	piece: Texture2D, bottom: Texture2D, loop: SpriteSheet = null, light: Texture2D = null
) -> void:
	lair = piece
	arena = bottom
	if light:
		window_lights[piece] = light
	if loop:
		loops[piece] = loop


## A peça presa na parede, das salas em que ela dá para o abismo.
func _host_over_pit(piece: Texture2D, loop: SpriteSheet) -> void:
	_host_boss(piece, null, loop)
	lair_hangs = true


## O que há no fundo dos buracos, com a névoa por cima.
func _dig(bottom: String, drift: Vector2) -> void:
	pit = bottom
	pit_clouds = "res://art/pit_mist.res"
	pit_drift = drift


## O bicho que mora num buraco da parede.
func _house(kind: String) -> void:
	critter = kind
	den = load("res://art/den_%s.res" % name)


## O tapete do centro das salas e a passadeira, que vai das portas até ele.
func _lay_rug() -> void:
	emblems[0] = Vector2i(6, 4)
	rug = true
	track = load("res://art/runner.res")


## A abertura do teto: a mancha de luz no piso e os raios que descem até ela.
func _open_roof(light: Texture2D, shaft: Texture2D) -> void:
	skylight = light
	sky_shaft = shaft


## A janela fica para dentro da parede, e a luz dela, quando há, cai no piso.
func _open_window(window: Texture2D, light: Texture2D, loop: SpriteSheet = null) -> void:
	_hang(window, loop)
	window_lights[window] = light
