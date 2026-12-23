class_name DungeonTheme
extends RefCounted
## O visual de uma dungeon: o atlas das casas, os enfeites e a luz.
##
## Tutorial de pedra, capítulo 1 castelo, 2 gelo, 3 ruínas com mato, 4 canil,
## 5 moinho, 6 torre no céu, 7 mina e 8 castelo final. Os enfeites são só
## desenho, nenhum tem colisão.

const TORCH := preload("res://art/torch.res")
const TORCH_FLAME := preload("res://art/flame.res")
const BLUE_FLAME := preload("res://art/flame_blue.res")
const CANDLE_FLAME := preload("res://art/candle_flame.res")
## Onde a chama nasce, a partir do canto do enfeite.
const TORCH_WICKS: Array[Vector2] = [Vector2(8.0, 6.0)]
const CANDLE_WICKS: Array[Vector2] = [Vector2(4.0, 10.0), Vector2(14.0, 10.0), Vector2(24.0, 10.0)]
const BONES := preload("res://art/bones_pile.res")
const CHAIN := preload("res://art/chain.res")
const ORE := preload("res://art/mine_ore.res")
## Tema de cada capítulo e das salas de teste dele. O resto é de pedra.
const BY_CHAPTER := {
	1: "castle",
	2: "ice",
	3: "moss",
	4: "kennel",
	5: "windmill",
	6: "sky",
	7: "mine",
	8: "keep",
	-8: "kennel",
	-9: "windmill",
	-10: "sky",
	-11: "mine",
	-12: "keep",
}
const FIRE_LIGHT := Color(0.98, 0.56, 0.20)
const ICE_LIGHT := Color(0.30, 0.52, 0.62)

var name := "stone"
var atlas: Texture2D
## As paredes que uma explosão abre e os pedaços delas.
var breach: SpriteSheet
## Pedaços e poeira do piso.
var rubble: SpriteSheet
## Tons da poeira do chão, do escuro ao claro.
var dust: Texture2D
## Fundo dos buracos com as nuvens que correm sobre ele. Sem isto, é o breu.
var pit: Texture2D
var pit_clouds: Texture2D
## Cor em que some quem cai num buraco.
var depth := Color(0.05, 0.05, 0.14)
var sconce: Texture2D
## Chama das tochas e os pontos onde ela nasce. A lanterna não tem chama à
## vista, só a luz.
var flame: SpriteSheet
var wicks: Array[Vector2] = []
## Distância mínima entre duas tochas, em casas.
var sconce_spacing := 5
var hangings: Array[Texture2D] = []
## Chances, de 0 a 100, por casa.
var hanging_chance := 12
var floor_props: Array[Texture2D] = []
var floor_prop_chance := 5
var decal_chance := 14
var wall_detail_chance := 9
var carpet := false
## Cor do ambiente longe das tochas. Multiplica o que está na tela.
var ambient := Color(0.70, 0.71, 0.86)
var torch_light := FIRE_LIGHT


static func for_chapter(chapter: int) -> DungeonTheme:
	return by_name(BY_CHAPTER.get(chapter, "stone"))


static func stone() -> DungeonTheme:
	return by_name("stone")


## Tema pelo nome, para os dados que pedem um tema só para uma tela. Nome
## desconhecido cai na pedra.
static func by_name(theme_name: String) -> DungeonTheme:
	var theme := DungeonTheme.new()
	theme.name = theme_name
	match theme_name:
		"castle":
			theme._light_with(preload("res://art/candelabra.res"), CANDLE_FLAME, CANDLE_WICKS, 5)
			theme._hang([preload("res://art/banner.res")], 18)
			theme.carpet = true
			theme.ambient = Color(0.88, 0.82, 0.98)
		"ice":
			theme._light_with(TORCH, BLUE_FLAME, TORCH_WICKS, 5)
			theme._strew([preload("res://art/snow_pile.res")], 6)
			theme.wall_detail_chance = 34
			theme.ambient = Color(0.80, 0.88, 1.0)
			theme.torch_light = ICE_LIGHT
		"moss":
			theme._light_with(TORCH, TORCH_FLAME, TORCH_WICKS, 5)
			theme._strew([BONES, preload("res://art/grass_tuft.res")], 9)
			theme.wall_detail_chance = 38
			theme.decal_chance = 20
			theme.ambient = Color(0.78, 0.84, 0.80)
		"kennel":
			theme._light_with(TORCH, TORCH_FLAME, TORCH_WICKS, 5)
			theme._hang([preload("res://art/kennel_bars.res"), CHAIN, CHAIN], 20)
			theme._strew([preload("res://art/dog_bowl.res"), BONES], 7)
			theme.ambient = Color(0.80, 0.72, 0.76)
		"windmill":
			theme._light_with(TORCH, TORCH_FLAME, TORCH_WICKS, 6)
			theme._hang([preload("res://art/gear.res"), preload("res://art/sky_window.res")], 20)
			theme._strew([preload("res://art/flour_sack.res")], 9)
			theme.wall_detail_chance = 0
			theme.ambient = Color(0.84, 0.76, 0.72)
		"sky":
			theme._hang([preload("res://art/pennants.res")], 26)
			theme._strew([preload("res://art/sky_column.res")], 7)
			theme.decal_chance = 6
			theme.wall_detail_chance = 0
			theme.ambient = Color(0.94, 0.95, 1.0)
			theme.pit = load("res://art/pit_sky.res")
			theme.pit_clouds = load("res://art/pit_clouds.res")
			theme.depth = Color(0.20, 0.40, 0.73)
		"mine":
			theme._light_with(preload("res://art/mine_lantern.res"), null, TORCH_WICKS, 5)
			theme._hang([preload("res://art/mine_beam.res")], 26)
			theme._strew([ORE, preload("res://art/mine_cart.res"), ORE], 8)
			theme.wall_detail_chance = 0
			theme.ambient = Color(0.78, 0.74, 0.84)
		"keep":
			theme._light_with(TORCH, TORCH_FLAME, TORCH_WICKS, 5)
			theme._hang(
				[preload("res://art/keep_banner.res"), preload("res://art/keep_shield.res")], 20
			)
			theme._strew([preload("res://art/keep_armor.res")], 5)
			theme.carpet = true
			theme.ambient = Color(0.88, 0.78, 0.88)
		_:
			theme.name = "stone"
			theme._light_with(TORCH, TORCH_FLAME, TORCH_WICKS, 5)
			theme._strew([BONES, preload("res://art/rubble.res")], 5)
	theme.atlas = load("res://art/tiles_%s.res" % theme.name)
	theme.breach = load("res://art/breach_%s.res" % theme.name)
	theme.rubble = load("res://art/rubble_%s.res" % theme.name)
	theme.dust = load("res://art/dust_%s.res" % theme.name)
	return theme


func _light_with(
	fixture: Texture2D, sheet: SpriteSheet, points: Array[Vector2], spacing: int
) -> void:
	sconce = fixture
	flame = sheet
	wicks = points
	sconce_spacing = spacing


func _hang(textures: Array[Texture2D], chance: int) -> void:
	hangings = textures
	hanging_chance = chance


func _strew(textures: Array[Texture2D], chance: int) -> void:
	floor_props = textures
	floor_prop_chance = chance
