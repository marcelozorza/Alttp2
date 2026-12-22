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
const CANDLE_WICKS: Array[Vector2] = [Vector2(4.0, 6.0), Vector2(14.0, 6.0), Vector2(24.0, 6.0)]
const FIRE_LIGHT := Color(0.98, 0.56, 0.20)
const ICE_LIGHT := Color(0.30, 0.52, 0.62)

var name := "stone"
var atlas: Texture2D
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
	match chapter:
		1:
			return by_name("castle")
		2:
			return by_name("ice")
		3:
			return by_name("moss")
		4, -8:
			return by_name("kennel")
		5, -9:
			return by_name("windmill")
		6, -10:
			return by_name("sky")
		7, -11:
			return by_name("mine")
		8, -12:
			return by_name("keep")
		_:
			return stone()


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
			theme.ambient = Color(0.76, 0.70, 0.88)
		"ice":
			theme._light_with(TORCH, BLUE_FLAME, TORCH_WICKS, 5)
			theme._strew([preload("res://art/snow_pile.res")], 6)
			theme.wall_detail_chance = 34
			theme.ambient = Color(0.80, 0.88, 1.0)
			theme.torch_light = ICE_LIGHT
		"moss":
			theme._light_with(TORCH, TORCH_FLAME, TORCH_WICKS, 5)
			theme._strew(
				[preload("res://art/bones_pile.res"), preload("res://art/grass_tuft.res")], 9
			)
			theme.wall_detail_chance = 38
			theme.decal_chance = 20
			theme.ambient = Color(0.78, 0.84, 0.80)
		"kennel":
			var chain := preload("res://art/chain.res")
			theme._light_with(TORCH, TORCH_FLAME, TORCH_WICKS, 5)
			theme._hang([preload("res://art/kennel_bars.res"), chain, chain], 20)
			theme._strew([preload("res://art/dog_bowl.res"), preload("res://art/bones_pile.res")], 7)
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
			theme.wall_detail_chance = 6
			theme.ambient = Color(0.94, 0.95, 1.0)
		"mine":
			var ore := preload("res://art/mine_ore.res")
			theme._light_with(preload("res://art/mine_lantern.res"), null, TORCH_WICKS, 5)
			theme._hang([preload("res://art/mine_beam.res")], 26)
			theme._strew([ore, preload("res://art/mine_cart.res"), ore], 8)
			theme.wall_detail_chance = 0
			theme.ambient = Color(0.68, 0.64, 0.76)
		"keep":
			theme._light_with(TORCH, TORCH_FLAME, TORCH_WICKS, 5)
			theme._hang([preload("res://art/keep_banner.res"), preload("res://art/keep_shield.res")], 20)
			theme._strew([preload("res://art/keep_armor.res")], 5)
			theme.carpet = true
			theme.ambient = Color(0.76, 0.66, 0.78)
		_:
			theme.name = "stone"
			theme._light_with(TORCH, TORCH_FLAME, TORCH_WICKS, 5)
			theme._strew([preload("res://art/bones_pile.res"), preload("res://art/rubble.res")], 5)
	theme.atlas = load("res://art/tiles_%s.res" % theme.name)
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
