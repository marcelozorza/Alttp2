class_name ChapterMap
extends RefCounted
## Grade de um capítulo lida de linhas de texto.
##
## Cada caractere é uma casa de 32 pixels:
## - "#" parede, " " fora do mapa, "." chão, ":" chão alto, o topo de um degrau,
##   "^" chão mais alto, o topo de um degrau duplo.
## - "@" início do personagem.
## - "A" a "Z" baús. O conteúdo vem dos itens do capítulo, nunca do mapa.
## - SLOTS: bloqueios, os algarismos de 1 a 9 e as letras minúsculas que não
##   são inimigos. O tipo de cada um vem dos dados do capítulo. Casas com o
##   mesmo caractere formam um só bloqueio, menos nos tipos de SHARED.
## - "m" minion, "u" ugly, "i" inimigo de gelo, "w" morsa de gelo, "s" atirador
##   de pedras, "x" tatu de pedra, "y" morcego, "z" planta de espinhos, "c"
##   caixa leve, "0" bloco pesado, "=" interruptor no chão e "?" placa de
##   mensagem, que mostra um texto enquanto o personagem está em cima.
## - Os outros inimigos e os objetos de mecanismo estão em
##   progression/map_legend.gd.
## - "*" guardião de gelo, "&" sentinela, "%" guardião antigo e "$" colosso, os
##   chefes.
##
## A conferência de que o capítulo tem caminho até o fim fica fora do jogo, em
## tools/check_chapter.py, que lê os mesmos dados.

enum Block {
	CRACKED,
	ICE,
	LEDGE,
	LOCKED,
	BOSS_DOOR,
	THICK_ICE,
	TALL_LEDGE,
	GATE,
	BOARDED,
	# Portas de mecanismo (mechanics/).
	SHUTTER,
	BARRIER,
	BARRIER_ALT,
	TORCH_DOOR,
	TIMED_GATE,
	# Bloqueios dos itens das dungeons 4 a 8: parede de fogo e porta do
	# cata-vento (ventarola), porta do olho (bumerangue), muralha de ferro
	# (bazuca) e gelo eterno (lança-chamas).
	FIRE_WALL,
	PINWHEEL_DOOR,
	EYE_DOOR,
	IRON_WALL,
	ETERNAL_ICE,
}

## Tipos de bloqueio em que o mesmo caractere serve a vários bloqueios
## separados: cada grupo de casas vizinhas forma um bloqueio. Nos outros
## tipos, todas as casas do caractere formam um bloqueio só.
const SHARED := [
	Block.SHUTTER,
	Block.BARRIER,
	Block.BARRIER_ALT,
	Block.TORCH_DOOR,
	Block.TIMED_GATE,
	Block.EYE_DOOR,
	Block.PINWHEEL_DOOR,
]

## Tamanho de uma casa, em pixels.
const TILE := 32
const LOCATIONS := "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
const SLOTS := "123456789abdefghjklnopqrtv"
## Chão liso: o comum, o alto e o mais alto.
const PLAIN := ".:^"
## Onde alguém nasce sem deixar nada no chão.
const SPAWNS := MapLegend.PLAYER + "_"
const PITS := MapLegend.HOLE + MapLegend.ABYSS
## Casas sem chão: fora do mapa, parede e buracos.
const UNFIRM := " #" + PITS
const STEPS := [Vector2i.UP, Vector2i.DOWN, Vector2i.LEFT, Vector2i.RIGHT]
## Coluna solta no meio do chão. Só existe no mapa de quem desenha (to_draw), e
## até tantas casas de parede lado a lado viram colunas, em vez de um muro.
const PILLAR := "‖"
const PILLARS_ABREAST := 2
const NO_CELL := Vector2i(-1, -1)

var width := 0
var height := 0
## Todas as casas da grade, linha por linha.
var cells: Array[Vector2i] = []

var _rows: Array[String] = []
var _blocks := {}


func _init(rows: Array, blocks: Dictionary) -> void:
	for row: String in rows:
		_rows.append(row)
		width = maxi(width, row.length())
	height = _rows.size()
	cells = cells_in(Rect2i(0, 0, width, height))
	_blocks = blocks


## O mapa de quem desenha: as paredes soltas no meio do chão viram colunas. No
## jogo, elas seguem sendo parede.
func to_draw() -> ChapterMap:
	var drawn := ChapterMap.new(_rows, _blocks)
	for wall: Rect2i in runs_in(Rect2i(0, 0, width, height), is_wall):
		if wall.size.x <= PILLARS_ABREAST and _stands_free(wall):
			for cell: Vector2i in cells_in(wall):
				drawn._rows[cell.y][cell.x] = PILLAR
	return drawn


## Verdadeiro na parede que não encosta em outra nem é o batente de uma porta.
func _stands_free(wall: Rect2i) -> bool:
	var sides := cells_in(wall.grow_individual(1, 0, 1, 0))
	sides.append_array(cells_in(wall.grow_individual(0, 1, 0, 1)))
	return sides.all(
		func(cell: Vector2i) -> bool:
			return wall.has_point(cell) or (is_inside(cell) and not is_slot(tile(cell)))
	)


## As casas de uma área, linha por linha.
static func cells_in(place: Rect2i) -> Array[Vector2i]:
	var found: Array[Vector2i] = []
	for y: int in range(place.position.y, place.end.y):
		for x: int in range(place.position.x, place.end.x):
			found.append(Vector2i(x, y))
	return found


## Os trechos de casas vizinhas numa linha que passam na prova, de cima para
## baixo.
static func runs_in(place: Rect2i, passes: Callable) -> Array[Rect2i]:
	var runs: Array[Rect2i] = []
	for y: int in range(place.position.y, place.end.y):
		var length := 0
		for x: int in range(place.position.x, place.end.x + 1):
			if x < place.end.x and passes.call(Vector2i(x, y)):
				length += 1
			elif length > 0:
				runs.append(Rect2i(x - length, y, length, 1))
				length = 0
	return runs


## As casas ligadas a first, de vizinha em vizinha, que passam na prova. A first
## vem junto, sem prova, e é a primeira.
static func spread(first: Vector2i, passes: Callable) -> Array[Vector2i]:
	var found: Array[Vector2i] = [first]
	var seen := {first: true}
	var index := 0
	while index < found.size():
		for step: Vector2i in STEPS:
			var next := found[index] + step
			if not seen.has(next) and passes.call(next):
				seen[next] = true
				found.append(next)
		index += 1
	return found


## Casa de um ponto do mundo, em pixels.
static func cell_of(point: Vector2) -> Vector2i:
	return Vector2i((point / TILE).floor())


## Um grupo de casas, em pixels do mundo.
static func pixels_of(place: Rect2i) -> Rect2:
	return Rect2(place.position * TILE, place.size * TILE)


## Meio de uma casa, em pixels do mundo.
static func center_of(cell: Vector2i) -> Vector2:
	return (Vector2(cell) + Vector2(0.5, 0.5)) * TILE


static func is_location(character: String) -> bool:
	return character.length() == 1 and LOCATIONS.contains(character)


static func is_slot(character: String) -> bool:
	return character.length() == 1 and SLOTS.contains(character)


## O mapa inteiro, em pixels do mundo.
func area() -> Rect2:
	return pixels_of(Rect2i(0, 0, width, height))


## Caractere da casa, ou espaço fora da grade.
func tile(cell: Vector2i) -> String:
	if cell.y < 0 or cell.y >= height or cell.x < 0 or cell.x >= _rows[cell.y].length():
		return " "
	return _rows[cell.y][cell.x]


## Verdadeiro na casa com chão: nem parede, nem buraco, nem fora do mapa.
func is_firm(cell: Vector2i) -> bool:
	return not UNFIRM.contains(tile(cell))


func is_wall(cell: Vector2i) -> bool:
	return tile(cell) == "#"


func is_plain(cell: Vector2i) -> bool:
	return PLAIN.contains(tile(cell))


## Verdadeiro no chão sem nada do jogo em cima: o liso e aquele de onde sai só
## quem anda.
func is_clear(cell: Vector2i) -> bool:
	var character := tile(cell)
	return (
		is_plain(cell)
		or SPAWNS.contains(character)
		or MapLegend.ENEMIES.has(character)
		or MapLegend.BOSSES.has(character)
	)


func is_pit(cell: Vector2i) -> bool:
	return PITS.contains(tile(cell))


## Verdadeiro dentro de uma sala: chão, buraco ou o que estiver ali.
func is_inside(cell: Vector2i) -> bool:
	var character := tile(cell)
	return character != "#" and character != " "


## Verdadeiro na parede que se vê de frente, com a sala ao sul.
func is_face(cell: Vector2i) -> bool:
	return is_wall(cell) and is_inside(cell + Vector2i.DOWN)


## As casas com o caractere, linha por linha.
func find_all(character: String) -> Array[Vector2i]:
	var found: Array[Vector2i] = []
	for y: int in height:
		var x := _rows[y].find(character)
		while x >= 0:
			found.append(Vector2i(x, y))
			x = _rows[y].find(character, x + 1)
	return found


## Primeira casa com o caractere, ou NO_CELL.
func find(character: String) -> Vector2i:
	for y: int in height:
		var x := _rows[y].find(character)
		if x >= 0:
			return Vector2i(x, y)
	return NO_CELL


## Retângulos de uma vaga, um por grupo de casas vizinhas, para os tipos de
## SHARED.
func slot_groups(slot: String) -> Array[Rect2i]:
	var groups: Array[Rect2i] = []
	var grouped := {}
	for first: Vector2i in find_all(slot):
		if grouped.has(first):
			continue
		var group := Rect2i(first, Vector2i.ONE)
		for cell: Vector2i in spread(first, func(at: Vector2i) -> bool: return tile(at) == slot):
			grouped[cell] = true
			group = group.merge(Rect2i(cell, Vector2i.ONE))
		groups.append(group)
	return groups


## Tipo do bloqueio da casa, um Block, ou -1 se não for bloqueio.
func block_at(cell: Vector2i) -> int:
	return _blocks.get(tile(cell), -1)


## Verdadeiro na parede de um degrau, que o pulo sobe.
func is_ledge(cell: Vector2i) -> bool:
	return block_at(cell) in [Block.LEDGE, Block.TALL_LEDGE]


## Tipo do bloqueio de uma vaga, pelo caractere.
func block_type(slot: String) -> int:
	return _blocks.get(slot, -1)


## Nível do chão: 0 no chão comum, 1 no chão alto (":"), o topo de um degrau,
## e 2 no chão mais alto ("^"), o topo de um degrau duplo. Um baú, um inimigo
## ou um bloqueio toma o caractere da casa, então fica no nível do chão mais
## alto ao lado dele.
func height_level(cell: Vector2i) -> int:
	var character := tile(cell)
	if character == "^":
		return 2
	if character == ":":
		return 1
	if character == "." or character == "#" or character == " ":
		return 0
	var level := 0
	for step: Vector2i in STEPS:
		var neighbor := tile(cell + step)
		if neighbor == "^":
			return 2
		if neighbor == ":":
			level = 1
	return level
