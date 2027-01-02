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
##   caixote com um osso, "0" bloco pesado, "=" interruptor no chão e "?" placa de
##   mensagem, que mostra um texto enquanto o personagem está em cima.
## - Os outros inimigos, os buracos, as escadas e os objetos de mecanismo estão
##   em progression/map_legend.gd.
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
	# cata-vento (ventarola), porta do guizo roxo (espada ou frisbee), muralha de ferro
	# (Bomba x3) e gelo eterno (Fogo x3).
	FIRE_WALL,
	PINWHEEL_DOOR,
	EYE_DOOR,
	IRON_WALL,
	ETERNAL_ICE,
}

## As paredes que uma explosão abre. Até cair, cada uma é um pedaço da parede da sala.
const BREAKABLE: Array[Block] = [Block.CRACKED, Block.BOARDED, Block.IRON_WALL]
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
	Block.LEDGE,
	Block.TALL_LEDGE,
]

## Tamanho de uma casa, em pixels.
const TILE := 32
const LOCATIONS := "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
const SLOTS := "123456789abdefghjklnopqrtv"
## Chão liso: o comum, o alto e o mais alto.
const PLAIN := ".:^"
## Onde alguém nasce sem deixar nada no chão.
const SPAWNS := MapLegend.PLAYER + "_"
const PITS := MapLegend.HOLE + MapLegend.BLACK_HOLE + MapLegend.DROP
## Casas sem chão livre: fora do mapa, parede, escada entre andares e buracos.
const UNFIRM := " #" + MapLegend.STAIRWELLS + PITS
const STEPS := [Vector2i.UP, Vector2i.DOWN, Vector2i.LEFT, Vector2i.RIGHT]
## Coluna solta no meio do chão. Só existe no mapa de quem desenha (to_draw), e
## até tantas casas de parede lado a lado viram colunas, em vez de um muro.
const PILLAR := "‖"
const PILLARS_ABREAST := 2
const NO_CELL := Vector2i(-1, -1)
## Com tantas casas de gelo liso ao lado, uma casa ocupada também é de gelo.
const AMID_ICE := 3

var width := 0
var height := 0
## Todas as casas da grade, linha por linha.
var cells: Array[Vector2i] = []

## Só no mapa de quem desenha: as casas do lago, e se o gelo tomou nelas o lugar de um inimigo ou
## de uma tocha.
var used_ice: Dictionary[Vector2i, bool] = {}
## As casas de gelo do chão que o Giorgino quebrou (mechanics/ice_cracks.gd). Enquanto o gelo não
## se refaz, são buracos.
var flooded: Dictionary[Vector2i, bool] = {}
## As casas cujo chão um chefe derrubou (world/floor_crater.gd), com o caractere que tinham. Até
## se refazerem, são buracos como os do mapa.
var fallen: Dictionary[Vector2i, String] = {}
## As casas de buraco com gradil na beira. Para o resto do jogo o caractere delas é o do buraco.
var railed: Dictionary[Vector2i, bool] = {}
## Caractere do chefe da dungeon (ChapterData.goal). Vazio, todo chefe da legenda conta.
## O miniboss não é o chefe: a sala dele não leva o trono.
var goal := ""
var _rows: Array[String] = []
var _blocks := {}
## O caractere de cada casa e o que já se procurou uma vez: as casas de um caractere
## e o nível do chão de uma casa. Montar uma dungeon faz dezenas de milhares de
## perguntas.
var _tiles: Dictionary[Vector2i, String] = {}
var _places: Dictionary[String, Array] = {}
var _levels: Dictionary[Vector2i, int] = {}


func _init(rows: Array, blocks: Dictionary) -> void:
	_blocks = blocks
	for row: String in rows:
		for x: int in row.length():
			if row[x] == MapLegend.RAILED_HOLE:
				railed[Vector2i(x, _rows.size())] = true
		_rows.append(row.replace(MapLegend.RAILED_HOLE, MapLegend.HOLE))
		width = maxi(width, row.length())
	height = _rows.size()
	cells = cells_in(Rect2i(0, 0, width, height))
	for y: int in height:
		for x: int in _rows[y].length():
			_tiles[Vector2i(x, y)] = _rows[y][x]


## O mapa de quem desenha: as paredes soltas no meio do chão viram colunas, que no
## jogo seguem sendo parede, e a casa de quem nasce no meio do lago é de gelo.
func to_draw() -> ChapterMap:
	var rows := _rows.duplicate()
	for cell: Vector2i in iced_cells():
		rows[cell.y][cell.x] = MapLegend.ICE
	for wall: Rect2i in runs_of(find_all("#")):
		if wall.size.x <= PILLARS_ABREAST and _stands_free(wall):
			for cell: Vector2i in cells_in(wall):
				rows[cell.y][cell.x] = PILLAR
	var drawn := ChapterMap.new(rows, _blocks)
	drawn.railed = railed
	drawn.goal = goal
	for cell: Vector2i in iced_cells():
		drawn.used_ice[cell] = tile(cell) != MapLegend.ICE
	return drawn


## Verdadeiro na parede que não encosta em outra nem em nada do jogo. Ao lado de uma porta
## ela é o batente, e a coluna, mais alta que a casa dela, taparia o que está logo atrás.
func _stands_free(wall: Rect2i) -> bool:
	var sides := cells_in(wall.grow_individual(1, 0, 1, 0))
	sides.append_array(cells_in(wall.grow_individual(0, 1, 0, 1)))
	return sides.all(
		func(cell: Vector2i) -> bool:
			var is_free := is_clear(cell) or is_pit(cell) or tile(cell) == MapLegend.ICE
			return is_free or wall.has_point(cell)
	)


## As casas de uma área, linha por linha.
static func cells_in(place: Rect2i) -> Array[Vector2i]:
	var found: Array[Vector2i] = []
	for y: int in range(place.position.y, place.end.y):
		for x: int in range(place.position.x, place.end.x):
			found.append(Vector2i(x, y))
	return found


## Junta em trechos as casas vizinhas da mesma linha. Elas vêm linha por linha.
static func runs_of(some: Array[Vector2i]) -> Array[Rect2i]:
	var runs: Array[Rect2i] = []
	for cell: Vector2i in some:
		if runs and runs[-1].end == cell + Vector2i.DOWN:
			runs[-1].size.x += 1
		else:
			runs.append(Rect2i(cell, Vector2i.ONE))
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
	return _tiles.get(cell, " ")


## Verdadeiro na casa com chão: nem parede, nem buraco, nem fora do mapa.
func is_firm(cell: Vector2i) -> bool:
	return not UNFIRM.contains(tile(cell)) and not flooded.has(cell)


func is_wall(cell: Vector2i) -> bool:
	return _tiles.get(cell) == "#"


func is_plain(cell: Vector2i) -> bool:
	return PLAIN.contains(tile(cell))


## Verdadeiro no chão sem nada do jogo em cima: o liso e aquele de onde sai só
## quem anda.
func is_clear(cell: Vector2i) -> bool:
	var character := tile(cell)
	return (
		PLAIN.contains(character)
		or SPAWNS.contains(character)
		or MapLegend.ENEMIES.has(character)
		or MapLegend.BOSSES.has(character)
	)


func is_pit(cell: Vector2i) -> bool:
	return PITS.contains(tile(cell)) or flooded.has(cell)


## Verdadeiro dentro de uma sala: chão, buraco ou o que estiver ali.
func is_inside(cell: Vector2i) -> bool:
	var character := tile(cell)
	return character != "#" and character != " "


## Verdadeiro na parede que se vê de frente, com a sala ao sul. A que fica em cima de uma parede
## que quebra não conta: até esta cair, as duas são uma só.
func is_face(cell: Vector2i) -> bool:
	var below := cell + Vector2i.DOWN
	return is_wall(cell) and is_inside(below) and block_at(below) not in BREAKABLE


## O chão desta casa cai.
func drop(cell: Vector2i) -> void:
	if not fallen.has(cell):
		fallen[cell] = tile(cell)
		_write(cell, MapLegend.HOLE)


## O chão desta casa volta a ser o que era.
func mend(cell: Vector2i) -> void:
	if fallen.has(cell):
		_write(cell, fallen[cell])
		fallen.erase(cell)


func _write(cell: Vector2i, character: String) -> void:
	_rows[cell.y][cell.x] = character
	_tiles[cell] = character
	_places.clear()


## As casas com o caractere, linha por linha. A lista é do mapa: quem a recebe não a
## muda.
func find_all(character: String) -> Array[Vector2i]:
	if not _places.has(character):
		var found: Array[Vector2i] = []
		for y: int in height:
			var x := _rows[y].find(character)
			while x >= 0:
				found.append(Vector2i(x, y))
				x = _rows[y].find(character, x + 1)
		_places[character] = found
	return _places[character]


## As casas de gelo liso. Um inimigo ou uma tocha no meio do lago toma o caractere da
## casa, e o gelo continua embaixo dele.
func iced_cells() -> Array[Vector2i]:
	var iced := find_all(MapLegend.ICE).duplicate()
	for character: String in MapLegend.ENEMIES.keys() + [MapLegend.TORCH]:
		for cell: Vector2i in find_all(character):
			var around := STEPS.filter(
				func(step: Vector2i) -> bool: return tile(cell + step) == MapLegend.ICE
			)
			if around.size() >= AMID_ICE:
				iced.append(cell)
	return iced


## Primeira casa com o caractere, ou NO_CELL.
func find(character: String) -> Vector2i:
	var found := find_all(character)
	return found[0] if found else NO_CELL


## Retângulos de um caractere, um por grupo de casas vizinhas: as vagas dos tipos de
## SHARED, as escadarias e as pontas das escadas.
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


## Verdadeiro na passagem de uma grade, a comum ou a de mecanismo.
func is_fence(cell: Vector2i) -> bool:
	var kind := block_at(cell)
	return kind == Block.GATE or kind in SHARED


## Verdadeiro na passagem de um portão trancado.
func is_locked(cell: Vector2i) -> bool:
	return block_at(cell) in [Block.LOCKED, Block.BOSS_DOOR]


## Verdadeiro na parede de um degrau, que o pulo sobe.
func is_ledge(cell: Vector2i) -> bool:
	return block_at(cell) in [Block.LEDGE, Block.TALL_LEDGE]


## Tipo do bloqueio de uma vaga, pelo caractere.
func block_type(slot: String) -> int:
	return _blocks.get(slot, -1)


## Nível do chão, o lugar do caractere em PLAIN: 0 no chão comum, 1 no chão alto,
## o topo de um degrau, e 2 no mais alto, o topo de um degrau duplo. Um baú, um
## inimigo ou um bloqueio toma o caractere da casa, então fica no nível do chão
## mais alto ao lado dele. A parede de um degrau fica no do chão em cima dela, com
## o que houver nele, e a escada entre andares, no do chão ao pé dela.
func height_level(cell: Vector2i) -> int:
	if not _levels.has(cell):
		var level := PLAIN.find(tile(cell))
		if is_ledge(cell):
			level = height_level(cell + Vector2i.UP)
		elif MapLegend.STAIRWELLS.contains(tile(cell)):
			level = height_level(cell + Vector2i.DOWN)
		elif level < 0 and is_inside(cell):
			for step: Vector2i in STEPS:
				level = maxi(level, PLAIN.find(tile(cell + step)))
		_levels[cell] = maxi(level, 0)
	return _levels[cell]
