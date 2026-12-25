class_name Habitat
extends RefCounted
## Os bichinhos de uma sala, que não lutam: quem mora ali e onde. O rato e o besouro
## têm a toca ao pé de uma parede, o sapo mora numa poça, o bando pousa num piso livre
## e os peixes passam embaixo do gelo. Cada tema tem o seu (DungeonTheme), nem toda
## sala o recebe, e a do chefe nunca.
##
## O lugar sai da forma da sala e do sorteio por posição (CellLot), então é o mesmo
## em toda partida.

## De cada cem salas, quantas têm bichos, e os sais dos sorteios.
const SETTLED := 70
const ROOM_SALT := 21
const SPOT_SALT := 22
## Quantas casas o quintal da toca tem para cada lado dela e à frente, e a largura
## mínima dele.
const YARD_SIDE := 3
const YARD_DEPTH := 2
const YARD_WIDTH := 3
## Os lugares da toca numa casa de parede, em casas, e a folga até o que há nela, em
## pixels do mundo.
const DEN_SPOTS := [0.5, 0.25, 0.75, 0.0, 0.375, 0.625, 0.125, 0.875]
const DEN_GAP := 3.0
## Quanto cada lugar de parar foge do meio da casa e a distância mínima dele à toca.
const STRAY := Vector2(8.0, 6.0)
const HAUNT_GAP := 22.0
## O piso de que um bando precisa, em casas, e de quantos pássaros ele é.
const PERCH := Vector2i(4, 2)
const FLOCK := Vector2i(3, 5)
## Um peixe miúdo para cada tanto de casas de gelo, e o mínimo e o máximo deles.
const CELLS_EACH := 16
const SCHOOL := Vector2i(4, 9)

## A boca da toca ou o meio da poça, e os lugares em que o bicho para, em pixels do
## mundo. Entre dois deles, e deles para casa, o caminho é livre em linha reta. Sem
## nenhum lugar, a sala não tem bicho de chão.
var home := Vector2.ZERO
var haunts: Array[Vector2] = []
## O meio do bando, em pixels do mundo, e quantos ele tem.
var perch := Vector2.ZERO
var flock := 0
## O piso por cima dos peixes, em casas, e quantos miúdos são.
var lake := Rect2i()
var fish := 0

var _map: ChapterMap
var _decor: RoomDecor
var _ground: RoomFloor


func _init(map: ChapterMap, decor: RoomDecor, hosts_boss: bool) -> void:
	_map = map
	_decor = decor
	_ground = decor.ground
	if not hosts_boss and CellLot.chance(decor.area.position, ROOM_SALT) < SETTLED:
		_settle(decor.look)
	# O RoomDecor guarda este objeto. Se este também o guardasse, os dois não sairiam
	# mais da memória.
	_decor = null


func _settle(look: DungeonTheme) -> void:
	if look.den:
		_dig_den(look.den)
	elif look.critter:
		_find_pond()
	if look.flock:
		_find_perch()
	if look.has_fish:
		var floors := _ground.open_floors()
		if floors:
			lake = floors[0]
			fish = clampi(lake.get_area() / CELLS_EACH, SCHOOL.x, SCHOOL.y)


## Abre a toca numa parede vazia com piso livre na frente.
func _dig_den(den: Texture2D) -> void:
	var size := den.get_size()
	for wall: Vector2i in CellLot.in_turn(ChapterMap.cells_in(_decor.area).filter(_is_in_sight)):
		var yard := _yard_of(wall + Vector2i.DOWN)
		if yard.size.x < YARD_WIDTH:
			continue
		for spot: float in DEN_SPOTS:
			var foot := ArtTexture.snap(Vector2(wall.x + spot, wall.y + 1) * TileAtlas.TILE)
			var hole := Rect2(foot - Vector2(size.x / 2.0, size.y), size)
			var around := hole.grow_individual(DEN_GAP, 0.0, DEN_GAP, 0.0)
			var ends := [around.position, Vector2(around.end.x, around.position.y)]
			if ends.map(ChapterMap.cell_of).all(_decor.is_face) and _decor.is_bare(around):
				_decor.hangings.append([den, hole.position])
				_move_in(foot, yard)
				return


## Verdadeiro na parede vista de frente, fora das passagens e da ponta que a aba das chaves
## cobre no alto da tela.
func _is_in_sight(wall: Vector2i) -> bool:
	var area := _decor.area
	var from_side := mini(wall.x - area.position.x, area.end.x - 1 - wall.x)
	var least := RoomDecor.KEYS_TAB if wall.y == area.position.y else 1.0
	return _decor.is_face(wall) and from_side >= least


## O piso livre em frente à toca, que fica na linha de cima dele.
func _yard_of(cell: Vector2i) -> Rect2i:
	var yard := Rect2i(cell, Vector2i.ONE)
	if not _ground.is_open(yard):
		return Rect2i()
	for side: Side in [SIDE_LEFT, SIDE_RIGHT]:
		yard = _widen(yard, side, YARD_SIDE)
	return _widen(yard, SIDE_BOTTOM, YARD_DEPTH - 1)


## Estende um piso livre até tantas casas para um lado, enquanto ele continua livre.
func _widen(place: Rect2i, side: Side, most: int) -> Rect2i:
	for i: int in most:
		var wider := place.grow_side(side, 1)
		if not _ground.is_open(wider):
			break
		place = wider
	return place


## O sapo fica numa margem do tamanho da poça e encostada nela, para o caminho até a água
## ser livre.
func _find_pond() -> void:
	for puddle: Array in _ground.puddles:
		var pool := Rect2i(puddle[1], (puddle[0] as Rect2i).size)
		for step: Vector2i in ChapterMap.STEPS:
			var bank := Rect2i(pool.position + step * pool.size, pool.size)
			if _ground.is_open(bank):
				_move_in(ArtTexture.snap(ChapterMap.pixels_of(pool).get_center()), bank)
				return


## O bicho mora em door e para em qualquer casa de um piso livre.
func _move_in(door: Vector2, yard: Rect2i) -> void:
	home = door
	for cell: Vector2i in ChapterMap.cells_in(yard):
		var luck := Vector2(CellLot.chance(cell, SPOT_SALT), CellLot.chance(cell, SPOT_SALT + 1))
		var spot := ChapterMap.center_of(cell) + (luck / 50.0 - Vector2.ONE) * STRAY
		if spot.distance_to(door) > HAUNT_GAP:
			haunts.append(spot)


## O bando fica dentro da sala, e não numa passagem.
func _find_perch() -> void:
	var inside := _decor.area.grow(-1)
	for cell: Vector2i in CellLot.in_turn(ChapterMap.cells_in(inside)):
		var place := Rect2i(cell, PERCH)
		if inside.encloses(place) and _ground.is_open(place):
			perch = ChapterMap.pixels_of(place).get_center()
			flock = FLOCK.x + CellLot.chance(cell, SPOT_SALT) % (FLOCK.y - FLOCK.x + 1)
			return
