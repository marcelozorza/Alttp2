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
## Os temas em que o vão sem porta tem um piso só dele. Marcelo procurou a saída com ela aberta
## na frente dele, no moinho, em 2027-01-02.
const WITH_THRESHOLD: Array[String] = ["windmill", "sky"]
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
const MOON_LIGHT := Color(0.26, 0.33, 0.44)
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
## A coluna que fica solta no meio do chão, e os desenhos que se revezam onde há duas lado a lado,
## no tema em que o par é uma peça só.
var pillar: Texture2D
var pillar_pairs: Array[Texture2D] = []
## A grade de lanças no alto das paredes que não se pulam (Railing).
var railing: Texture2D
## Os pedestais que tomam o lugar dos blocos soltos de 2x2 casas (Pedestal), ou nada, no tema
## em que esse bloco é de parede.
var pedestals: SpriteSheet
## Fundo dos buracos, as nuvens ou a névoa que correm sobre ele e quanto ele
## mesmo anda, em pixels do mundo por segundo (PitCanvas).
var pit := "res://art/pit_dark.res"
var pit_clouds := ""
var pit_drift := Vector2(2.0, 0.6)
## O vão é o céu aberto, e o que há em volta dele está solto no ar: sem parede de buraco nem
## sombra dos lados (RoomPainter).
var open_sky := false
## A sombra das paredes começa na diagonal na ponta delas, em vez de um corte reto (RoomPainter).
var slants_shade := false
## Luz que sobe do fundo dos buracos. Preto é nenhuma.
var pit_glow := Color.BLACK
## O atlas traz a parede do buraco negro, com a luz dele no pé (TileAtlas.BLACK_FACE).
var lit_black := false
## Cor em que some quem cai num buraco.
var depth := Color(0.05, 0.05, 0.14)
## A primeira das luminárias, que dá o tamanho das outras, ou nada onde não há nenhuma.
var sconce: Texture2D:
	get:
		return sconces[0][0] if sconces else null
## Chama das tochas. A lanterna não tem chama à vista, só a luz.
var flame: SpriteSheet
## As luminárias que se revezam na parede do norte, todas do mesmo tamanho, com o desenho,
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
## clarão. Uma vez por salão, no meio escuro dele. Nas ruínas e na pedra ela procura antes a
## peça do centro da sala. A da sala do chefe só entra onde o tema tem uma mancha para ela.
var skylight: Texture2D
var lair_skylight: Texture2D
var sky_shaft: Texture2D
## Os raios que nascem de uma vez, no alto da parede que cruzam. Sem eles, os do teto passam
## por cima dela.
var wall_shaft: Texture2D
## A sombra da pá que passa pela claraboia do moinho.
var sail: SpriteSheet
var sky_glow := DAY_LIGHT
var lights_emblem := false
## As janelas altas das paredes dos lados, só na sala do chefe: a do oeste, a do leste e a luz
## que a primeira deita no piso.
var side_windows: Array[Texture2D] = []
var side_light: Texture2D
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
## A folha da peça comprida e das soleiras da porta do chefe (RoomFloor.LONG e DOORSTEPS).
var landmarks: Texture2D
## O que se junta nos cantos da sala (RoomCorners) e a folha com os desenhos.
var corners: Array[StringName] = []
var corner_sheet: SpriteSheet
## O que liga as passagens da sala (FloorPath): os trilhos da mina ou, nos castelos, a
## passadeira.
var track: Texture2D
## O piso gasto de porta a porta (tools/pixel/trail.py), só nos temas de WITH_TRAIL.
var trail: Texture2D
## A soleira dos vãos sem porta (tools/pixel/thresholds.py), só nos temas de WITH_THRESHOLD.
var threshold: Texture2D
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
## O que só a sala do chefe tem: a peça no meio da parede do fundo, menos na mina, e a do chão, no
## lugar da do centro das outras salas. Com lair_hangs, a da parede fica presa nela,
## por cima do vão.
var lair: Texture2D
var arena: Texture2D
## A terra que o chefe revolveu, no meio da sala dele, que fica sem peça do centro, trilho nem poça.
var burrows: Texture2D
var lair_hangs := false
## As peças de parede, de pé e do chão que a sala do chefe aceita, para as miúdas não tirarem o
## peso dele. Sem nenhuma aqui, ela aceita todas.
var solemn: Array[Texture2D] = []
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
## Se o gelo racha com um pulo (IceCracks). No moinho ele é uma camada fina sobre as tábuas, e não
## racha (Marcelo, 2027-01-02).
var ice_breaks := true
## Se há água embaixo do gelo, e o segundo pulo na mesma casa abre um buraco. No castelo final ele é
## uma camada em cima do piso: "pode quebrar, trincar, mas não furar" (Marcelo, 2027-01-02).
var ice_opens := true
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
## Cor da barra do alto da tela (ui/hud.gd), que escurece onde a sala é mais escura que ela.
var bar_tint := Color.WHITE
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


## Tema pelo nome. Cada um tem o seu arquivo em world/themes/, e nome desconhecido cai na pedra.
static func by_name(theme_name: String) -> DungeonTheme:
	var known := theme_name if PATCHES.has(theme_name) else "stone"
	var theme := (load("res://world/themes/%s.gd" % known) as GDScript).new() as DungeonTheme
	theme.name = known
	theme._furnish()
	theme._load_sheets()
	return theme


## As peças, as luzes e as cores que são só deste tema.
func _furnish() -> void:
	pass


## Os desenhos que todo tema tem, pelo nome dele.
func _load_sheets() -> void:
	atlas = load("res://art/tiles_%s.res" % name)
	breach = load("res://art/breach_%s.res" % name)
	rubble = load("res://art/rubble_%s.res" % name)
	corner_sheet = load("res://art/corners_%s.res" % name)
	tones = load("res://art/tones_%s.res" % name)
	_list_colors()
	pillar = load("res://art/pillar_%s.res" % name)
	railing = load("res://art/railing_%s.res" % name)
	if name in WITH_PEDESTALS:
		pedestals = load("res://art/pedestal_%s.res" % name)
	if name in WITH_TRAIL:
		trail = load("res://art/trail_%s.res" % name)
	if name in WITH_THRESHOLD:
		threshold = load("res://art/threshold_%s.res" % name)
	landmarks = load("res://art/landmarks_%s.res" % name)
	_cut_patches()


## O arco dos portões trancados, na pedra do tema. Só carrega onde há portão.
func doorway() -> SpriteSheet:
	return load("res://art/doorway_%s.res" % name)


## As duas pontas das escadas entre andares, na pedra e no piso do tema.
func stairwell() -> SpriteSheet:
	return load("res://art/stairwell_%s.res" % name)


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
	flame = sheet
	sconces = [[fixture, points, []]]
	var sides: Array = SIDE_LAMPS[fixture]
	brackets.assign(sides.slice(0, 2))
	side_wicks.assign(sides[2])


## A luminária que só este tema tem (tools/pixel/sprites/sconces.py), nas três vistas, e a
## chama dela. A caixa é a da tocha, e o pavio fica no mesmo ponto ou, no lampião do moinho,
## drop abaixo dele.
func _light_own(drop := 0.0) -> void:
	brackets = [
		load("res://art/sconce_%s_west.res" % name), load("res://art/sconce_%s_east.res" % name)
	]
	flame = load("res://art/sconce_%s_flame.res" % name)
	sconces = [[load("res://art/sconce_%s.res" % name), [TORCH_WICKS[0] + Vector2(0.0, drop)], []]]
	side_wicks = [SIDE_WICK + Vector2(0.0, drop)]


func _light_as(other: DungeonTheme) -> void:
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


## As de pieces que entram numa sala: na do chefe, só as que combinam com ele.
func fitting(pieces: Array[Texture2D], hosts_boss: bool) -> Array[Texture2D]:
	return pieces.filter(solemn.has) if hosts_boss and solemn else pieces


## A peça presa na parede, das salas em que ela dá para o vão.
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


## O clarão em volta de uma mancha de luz do piso.
func glow_of(light: Texture2D) -> Color:
	if light == skylight or light == lair_skylight:
		return sky_glow
	return MOON_LIGHT if light == side_light else window_glow


## A janela fica para dentro da parede, e a luz dela, quando há, cai no piso.
func _open_window(window: Texture2D, light: Texture2D, loop: SpriteSheet = null) -> void:
	_hang(window, loop)
	window_lights[window] = light
