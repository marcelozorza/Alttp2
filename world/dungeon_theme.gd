class_name DungeonTheme
extends RefCounted
## Tema visual de uma dungeon: os tiles de chão e de parede e os adornos que o
## MapView espalha pelas salas. Cada capítulo tem o seu, para que o jogador
## saiba onde está só de olhar (pedido de Marcelo em 2026-11-07, a partir de
## quatro esboços da mesma sala em estilos diferentes):
##
## - Pedra: o tutorial, a dungeon crua, com tochas, ossos e entulho pelo chão
##   e uma ou outra laje rachada.
## - Castelo: o capítulo 1, roxo e dourado, com candelabros, estandartes e
##   um tapete vermelho no centro das salas.
## - Gelo: o capítulo 2, azul, com tochas de chama azul, estalactites, geada no
##   chão e cristais de gelo.
## - Ruínas: o capítulo 3, verde e tomado pelo mato, com trepadeiras, teias nos
##   cantos, musgo, capim e ossos.
## - Canil: a dungeon 4, o canil abandonado, pedra e ferrugem, com chão de
##   tábuas gastas, grades de canil e correntes nas paredes, tigelas e ossos
##   pelo chão (2026-12-04).
## - Moinho: a dungeon 5, o moinho dos ventos, de tábuas de assoalho e pedra
##   clara, com engrenagens e janelas de céu nas paredes, sacos de farinha e
##   farinha espalhada pelo chão.
## - Céu: a dungeon 6, a Torre suspensa, de pedra clara quase branca com frisos
##   azul-céu, colunas brancas, bandeirolas e o céu com nuvens no fundo dos
##   buracos (2026-12-04).
## - Mina: a dungeon 7, a Mina Funda (2026-12-04), chão de terra escura e
##   parede de rocha, com lanternas de mineiro, vigas de madeira escorando o
##   teto, cristais de minério, vagonetes, trilhos largados e cascalho.
## - Castelo final: a dungeon 8 (2026-12-04), pedra cinza-chumbo e
##   vermelho-escuro, com tochas, estandartes vinho com a coroa, escudos com
##   espadas cruzadas, armaduras vazias de guarda, braseiros e o tapete
##   vermelho no centro das salas.
##
## Não há vasos: Marcelo os tirou em 2026-11-07, porque eram só enfeite, como
## os potes do A Link to the Past, sem utilidade no jogo.
##
## O chão alterna duas variações em tabuleiro e, numa minoria de casas
## sorteadas pela posição, mostra uma terceira e uma quarta (floor_var e
## floor_var_alt, 2026-12-05), para o detalhe não se repetir a cada 64 pixels.
##
## Desde 2026-12-04 cada tema tem lajes e tijolos de forma própria, desenhados
## por tools/art/dungeon.py no acabamento de GBA do mundo de chegada. Os
## adornos são só desenho: não têm colisão e não mudam o mapa.
##
## O arandela (sconce) é a tocha ou o candelabro na face da parede. A tocha
## tem a chama à parte, em dois quadros, para piscar (world/flames.gd). As
## peças penduradas (hangings) descem da face da parede, e as de chão (floor
## props) ficam no chão encostado numa parede.

const TILE := ChapterMap.TILE
const TORCH := preload("res://art/torch.svg")
const FLAME_1 := preload("res://art/flame_1.svg")
const FLAME_2 := preload("res://art/flame_2.svg")
const FLAME_BLUE_1 := preload("res://art/flame_blue_1.svg")
const FLAME_BLUE_2 := preload("res://art/flame_blue_2.svg")
const CANDELABRA := preload("res://art/candelabra.svg")
const BANNER := preload("res://art/banner.svg")
const VINE := preload("res://art/vine.svg")
const BONES_PILE := preload("res://art/bones_pile.svg")
const SNOW_PILE := preload("res://art/snow_pile.svg")
const FROST := preload("res://art/frost.svg")
const ICICLES := preload("res://art/icicles.svg")
const MOSS_PATCH := preload("res://art/moss_patch.svg")
const COBWEB := preload("res://art/cobweb.svg")
const CARPET := preload("res://art/carpet.svg")
const KENNEL_BARS := preload("res://art/kennel_bars.svg")
const CHAIN := preload("res://art/chain.svg")
const DOG_BOWL := preload("res://art/dog_bowl.svg")
const GEAR := preload("res://art/gear.svg")
const SKY_WINDOW := preload("res://art/sky_window.svg")
const FLOUR_SACK := preload("res://art/flour_sack.svg")
const FLOUR_DUST := preload("res://art/flour_dust.svg")
const SKY_COLUMN := preload("res://art/sky_column.svg")
const PENNANTS := preload("res://art/pennants.svg")
const HOLE_SKY := preload("res://art/hole_sky.svg")
const HOLE_SKY_WIDE := preload("res://art/hole_sky_wide.svg")
const MINE_LANTERN := preload("res://art/mine_lantern.svg")
const MINE_BEAM := preload("res://art/mine_beam.svg")
const MINE_ORE := preload("res://art/mine_ore.svg")
const MINE_CART := preload("res://art/mine_cart.svg")
const MINE_RAILS := preload("res://art/mine_rails.svg")
const MINE_GRAVEL := preload("res://art/mine_gravel.svg")
const KEEP_BANNER := preload("res://art/keep_banner.svg")
const KEEP_SHIELD := preload("res://art/keep_shield.svg")
const KEEP_ARMOR := preload("res://art/keep_armor.svg")
const KEEP_BRAZIER := preload("res://art/keep_brazier.svg")
## Fundo do buraco, igual em todos os temas.
const HOLE := preload("res://art/hole.svg")
## Fundo do abismo (2026-12-04), mais escuro, com a corrente que puxa para
## baixo, e a altura da face de terra no alto do buraco com chão ao norte, que
## o abismo mantém.
const ABYSS := preload("res://art/abyss.svg")
const HOLE_FACE_DEPTH := 15
const FLOOR_CRACK := preload("res://art/floor_crack.svg")
const RUBBLE := preload("res://art/rubble.svg")
const GRASS_TUFT := preload("res://art/grass_tuft.svg")
## Posição da chama a partir do canto da tocha: a base da chama sobre o aro.
const TORCH_FLAME_OFFSET := Vector2(1.0, -2.0)

var name := "stone"
var floor_tile: Texture2D
var floor_alt: Texture2D
var high_floor: Texture2D
var high_floor_alt: Texture2D
var higher_floor: Texture2D
var higher_floor_alt: Texture2D
## Variações raras do chão (2026-12-05), por nível: a do tile comum e a do
## alternado. O MapView as sorteia por casa, numa minoria das casas, para
## quebrar a repetição do tabuleiro de duas variações.
var floor_var: Texture2D
var floor_var_alt: Texture2D
var high_floor_var: Texture2D
var high_floor_var_alt: Texture2D
var higher_floor_var: Texture2D
var higher_floor_var_alt: Texture2D
## Chance, em cem, de cada bloco de 3 por 2 casas do MapView ter uma casa com
## a variação rara. Com 100, perto de 1 casa em 8 a tem (o MapView descarta a
## que encosta em outra).
var floor_variant_chance := 100
var wall: Texture2D
## Face de frente, com o chão ao sul, e face lateral, com o chão a leste.
var wall_face: Texture2D
var wall_side: Texture2D
## Casa de buraco com chão ao norte: a face de terra no alto e o fundo preto.
## As casas de buraco com outro buraco ao norte usam só o fundo (HOLE).
var hole_face: Texture2D
## Fundo do buraco com outro buraco ao norte: o preto (HOLE), ou o céu da
## Torre suspensa.
var hole_fill: Texture2D = HOLE
## Fundo maior que a casa, opcional: o MapView recorta dele o pedaço que cai
## na posição de cada casa de buraco no mapa, e casas vizinhas formam um
## fundo só, sem repetir a cada casa. Com ele, hole_fill fica sem uso. O lado
## tem de ser múltiplo de TILE. Nulo nos temas de buraco preto.
var hole_fill_wide: Texture2D
## Beira escura nos lados do buraco que dão em chão.
var hole_rim := Color("3a3750")
## Tocha ou candelabro na face da parede. Nulo, sem arandela.
var sconce: Texture2D
## Quadros da chama da tocha, desenhados sobre a arandela. Vazio, sem chama.
var flames: Array[Texture2D] = []
## Posição da chama a partir do canto da arandela.
var flame_offset := Vector2.ZERO
## A cada quantas faces de parede, mais ou menos, há uma arandela.
var sconce_spacing := 5
## Peças penduradas na face da parede, com a base na base da face.
var hangings: Array[Texture2D] = []
## Chance, em cem, de uma face de parede ter uma peça pendurada.
var hanging_chance := 12
## Peças no chão junto de uma parede.
var floor_props: Array[Texture2D] = []
## Chance, em cem, de uma casa de chão junto de uma parede ter uma peça.
var floor_prop_chance := 5
## Mancha desenhada sobre o chão, como musgo ou geada. Nula, sem mancha.
var overlay: Texture2D
## Chance, em cem, de uma casa de chão ter a mancha.
var overlay_chance := 9
## Estalactites no alto da face da parede. Nula, sem estalactites.
var icicles: Texture2D
var icicle_chance := 30
## Teia no canto de cima à esquerda, espelhada à direita. Nula, sem teia.
var cobweb: Texture2D
var cobweb_chance := 45
## Tapete no centro das salas de chão liso. Nulo, sem tapete.
var carpet: Texture2D
var carpet_border := Color(0.72, 0.51, 0.31, 1.0)
var carpet_edge := Color(0.12, 0.09, 0.12, 1.0)


## Tema do capítulo pelo número. O tutorial é a pedra.
static func for_chapter(chapter: int) -> DungeonTheme:
	match chapter:
		1:
			return castle()
		2:
			return ice()
		3:
			return moss()
		# O canil, dungeon 4, e a dungeon de teste -8 enquanto não entra no mundo.
		4, -8:
			return kennel()
		5, -9:
			return windmill()
		6, -10:
			return sky()
		# A Mina Funda: o número final do capítulo e o da dungeon de teste.
		7, -11:
			return mine()
		# O Castelo final: o número final do capítulo e o da dungeon de teste.
		8, -12:
			return keep()
		_:
			return stone()


## Tema pelo nome usado nos dados: "stone", "castle", "ice", "moss",
## "kennel", "windmill", "sky", "mine" ou "keep".
static func by_name(theme_name: String) -> DungeonTheme:
	match theme_name:
		"castle":
			return castle()
		"ice":
			return ice()
		"moss":
			return moss()
		"kennel":
			return kennel()
		"windmill":
			return windmill()
		"sky":
			return sky()
		"mine":
			return mine()
		"keep":
			return keep()
		_:
			return stone()


static func stone() -> DungeonTheme:
	var theme := DungeonTheme.new()
	theme.load_tiles("")
	theme.sconce = TORCH
	theme.flames.assign([FLAME_1, FLAME_2])
	theme.flame_offset = TORCH_FLAME_OFFSET
	theme.floor_props.assign([BONES_PILE, RUBBLE])
	theme.overlay = FLOOR_CRACK
	theme.overlay_chance = 6
	return theme


static func castle() -> DungeonTheme:
	var theme := DungeonTheme.new()
	theme.name = "castle"
	theme.load_tiles("_castle")
	theme.sconce = CANDELABRA
	theme.sconce_spacing = 6
	theme.hangings.assign([BANNER])
	theme.hanging_chance = 18
	theme.carpet = CARPET
	return theme


static func ice() -> DungeonTheme:
	var theme := DungeonTheme.new()
	theme.name = "ice"
	theme.load_tiles("_ice")
	theme.sconce = TORCH
	theme.flames.assign([FLAME_BLUE_1, FLAME_BLUE_2])
	theme.flame_offset = TORCH_FLAME_OFFSET
	theme.floor_props.assign([SNOW_PILE])
	theme.overlay = FROST
	theme.icicles = ICICLES
	return theme


static func moss() -> DungeonTheme:
	var theme := DungeonTheme.new()
	theme.name = "moss"
	theme.load_tiles("_moss")
	theme.sconce = TORCH
	theme.flames.assign([FLAME_1, FLAME_2])
	theme.flame_offset = TORCH_FLAME_OFFSET
	theme.sconce_spacing = 7
	theme.hangings.assign([VINE])
	theme.hanging_chance = 22
	theme.floor_props.assign([BONES_PILE, GRASS_TUFT])
	theme.overlay = MOSS_PATCH
	theme.overlay_chance = 8
	theme.cobweb = COBWEB
	return theme


static func kennel() -> DungeonTheme:
	var theme := DungeonTheme.new()
	theme.name = "kennel"
	theme.load_tiles("_kennel")
	theme.sconce = TORCH
	theme.flames.assign([FLAME_1, FLAME_2])
	theme.flame_offset = TORCH_FLAME_OFFSET
	theme.sconce_spacing = 7
	theme.hangings.assign([KENNEL_BARS, CHAIN, CHAIN])
	theme.hanging_chance = 20
	theme.floor_props.assign([DOG_BOWL, BONES_PILE, BONES_PILE])
	theme.floor_prop_chance = 7
	return theme


## Moinho dos ventos, a dungeon 5 (2026-12-04): tábuas de assoalho, parede de
## pedra clara com viga de madeira, lampiões, engrenagens e janelas de céu
## na parede, sacos de farinha e farinha no chão.
static func windmill() -> DungeonTheme:
	var theme := DungeonTheme.new()
	theme.name = "windmill"
	theme.load_tiles("_windmill")
	theme.sconce = TORCH
	theme.flames.assign([FLAME_1, FLAME_2])
	theme.flame_offset = TORCH_FLAME_OFFSET
	theme.sconce_spacing = 8
	theme.hangings.assign([GEAR, SKY_WINDOW])
	theme.hanging_chance = 20
	theme.floor_props.assign([FLOUR_SACK])
	theme.floor_prop_chance = 9
	theme.overlay = FLOUR_DUST
	theme.overlay_chance = 8
	return theme


## Torre suspensa (dungeon 6): sem tochas, com bandeirolas na face da parede,
## colunas brancas encostadas nela e o céu no fundo dos buracos.
static func sky() -> DungeonTheme:
	var theme := DungeonTheme.new()
	theme.name = "sky"
	theme.load_tiles("_sky")
	theme.hole_fill = HOLE_SKY
	theme.hole_fill_wide = HOLE_SKY_WIDE
	theme.hole_rim = Color("7c7b99")
	theme.hangings.assign([PENNANTS])
	theme.hanging_chance = 26
	theme.floor_props.assign([SKY_COLUMN])
	theme.floor_prop_chance = 7
	return theme


static func mine() -> DungeonTheme:
	var theme := DungeonTheme.new()
	theme.name = "mine"
	theme.load_tiles("_mine")
	theme.hole_rim = Color("5c4232")
	theme.sconce = MINE_LANTERN
	theme.sconce_spacing = 6
	theme.hangings.assign([MINE_BEAM])
	theme.hanging_chance = 26
	theme.floor_props.assign([MINE_ORE, MINE_CART, MINE_RAILS, MINE_ORE])
	theme.floor_prop_chance = 8
	theme.overlay = MINE_GRAVEL
	theme.overlay_chance = 14
	return theme


## Castelo final, a dungeon 8 (2026-12-04): laje chumbo de junta vinho, parede de
## tijolo quase preto com cinta de ferro e presilha dourada, tochas, estandartes e
## escudos na parede, armaduras e braseiros no chão e o tapete vermelho.
static func keep() -> DungeonTheme:
	var theme := DungeonTheme.new()
	theme.name = "keep"
	theme.load_tiles("_keep")
	theme.sconce = TORCH
	theme.flames.assign([FLAME_1, FLAME_2])
	theme.flame_offset = TORCH_FLAME_OFFSET
	theme.sconce_spacing = 6
	theme.hangings.assign([KEEP_BANNER, KEEP_SHIELD, KEEP_BANNER])
	theme.hanging_chance = 20
	theme.floor_props.assign([KEEP_ARMOR, KEEP_BRAZIER])
	theme.floor_prop_chance = 6
	theme.carpet = CARPET
	return theme


## Carrega os dezesseis tiles com o sufixo do tema ("" para a pedra).
func load_tiles(suffix: String) -> void:
	floor_tile = load("res://art/floor%s.svg" % suffix)
	floor_alt = load("res://art/floor_alt%s.svg" % suffix)
	high_floor = load("res://art/high_floor%s.svg" % suffix)
	high_floor_alt = load("res://art/high_floor_alt%s.svg" % suffix)
	higher_floor = load("res://art/higher_floor%s.svg" % suffix)
	higher_floor_alt = load("res://art/higher_floor_alt%s.svg" % suffix)
	floor_var = load("res://art/floor_var%s.svg" % suffix)
	floor_var_alt = load("res://art/floor_var_alt%s.svg" % suffix)
	high_floor_var = load("res://art/high_floor_var%s.svg" % suffix)
	high_floor_var_alt = load("res://art/high_floor_var_alt%s.svg" % suffix)
	higher_floor_var = load("res://art/higher_floor_var%s.svg" % suffix)
	higher_floor_var_alt = load("res://art/higher_floor_var_alt%s.svg" % suffix)
	wall = load("res://art/wall%s.svg" % suffix)
	wall_face = load("res://art/wall_face%s.svg" % suffix)
	wall_side = load("res://art/wall_side%s.svg" % suffix)
	hole_face = load("res://art/hole_face%s.svg" % suffix)


## Tile de chão pelo nível, pela alternância do tabuleiro e pelo sorteio da
## variação rara, que troca o tile pela variação da mesma casa do tabuleiro.
func floor_texture(level: int, alternate: bool, variant := false) -> Texture2D:
	match level:
		2:
			if variant:
				return higher_floor_var_alt if alternate else higher_floor_var
			return higher_floor_alt if alternate else higher_floor
		1:
			if variant:
				return high_floor_var_alt if alternate else high_floor_var
			return high_floor_alt if alternate else high_floor
		_:
			if variant:
				return floor_var_alt if alternate else floor_var
			return floor_alt if alternate else floor_tile


## Canto de uma peça centrada numa casa, para a arandela.
static func centered(texture: Texture2D, origin: Vector2) -> Vector2:
	var size := texture.get_size()
	return origin + Vector2(floorf((TILE - size.x) / 2.0), floorf((TILE - size.y) / 2.0))


## Canto de uma peça pendurada, com a base na base da casa e centrada.
static func hanging_origin(texture: Texture2D, origin: Vector2) -> Vector2:
	var size := texture.get_size()
	return origin + Vector2(floorf((TILE - size.x) / 2.0), TILE - size.y)


## Canto de uma peça de chão, centrada na casa e com a base um pouco acima da
## base da casa.
static func floor_prop_origin(texture: Texture2D, origin: Vector2) -> Vector2:
	var size := texture.get_size()
	return origin + Vector2(floorf((TILE - size.x) / 2.0), TILE - size.y - 4.0)
