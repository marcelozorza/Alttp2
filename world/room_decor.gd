class_name RoomDecor
extends RefCounted
## Compõe os enfeites de uma sala. Aqui se decide o lugar de cada coisa, e o
## MapView pinta.
##
## Cada trecho de parede se divide em vãos iguais, com uma coluna entre eles, e
## os vãos se enchem em espelho: tocha, bandeira, tocha. As peças do tema se
## seguem da ponta para o meio, e a primeira muda de parede para parede. As
## passagens ficam entre duas colunas, e as portas entre duas tochas. Uma peça grande
## fica sozinha no meio da parede do norte, e as outras aos pares, na frente das
## colunas. O centro leva a peça do tema quando o chão ali está livre. Tudo sai da
## forma da sala e de um sorteio por posição, então a mesma dungeon fica igual em
## toda partida.

## Até quantas casas de parede levam 1, 3 e 5 vãos. Daí em diante, a largura
## de um vão, em casas. O número de vãos é sempre ímpar, para haver um no meio.
const BAYS := {5: 1, 10: 3, 15: 5}
const BAY := 2.6
## Distância mínima entre duas tochas, em casas.
const TORCH_GAP := 2.6
## Do lado da sala ao meio da primeira tocha do alto, em casas. Mais perto, ela
## ficaria cortada pela aba das chaves (ui/hud.gd).
const KEYS_TAB := 2.62
## Do fim do trecho ao meio da coluna que fica na ponta, em casas, e do lado da casa a
## qualquer uma, que fica no meio dela, em pixels do mundo.
const PIER_INSET := 0.25
const PIER_SIDE := 6.0
## Altura do topo da parede na casa da face, em pixels do mundo.
const CAP_HEIGHT := 8.0
## Do pé da parede ao começo da luz de uma janela, em pixels do mundo.
const LIGHT_GAP := 6.0
## Distância mínima das peças grandes ao meio da tela e o pé delas a partir do
## da parede, em casas. Rente à parede, ninguém passa por trás. A da sala do
## chefe, que é mais alta, fica mais à frente, ou meia casa abaixo da parede, se
## presa nela.
const MIDDLE_GAP := 2.0
const STAND := 0.4
const LAIR_STAND := 0.95
const LAIR_HANG := 0.5
## Altura do rodapé que corre pelo piso ao pé das paredes e a folga da peça do centro, em
## casas.
const SKIRT := 0.4
const EMBLEM_GAP := 0.5
## Quanto do desenho delas fica abaixo do pé (tools/pixel/sprites/furniture.py)
## e a folga mínima até o que está pendurado do lado, em pixels do mundo.
const BELOW := 8.0
const AIR := 1.0
## De cada cem pares de colunas, quantos levam uma, e quanto ela pode sair da
## frente da coluna para ficar no meio do que está pendurado dos dois lados, em
## casas.
const FURNISHED := 78
const SWAY := 0.3
## De cada cem salas, quantas têm uma peça grande sozinha na parede do norte, se ela tiver um
## trecho longo, e o sal que mais alterna as peças de sala em sala nas nove dungeons.
const FEATURED := 90
const FEATURE_SALT := 107
## Enfeites soltos pelo chão, por tela da sala, e a distância entre eles.
const LITTER := 3
const LITTER_GAP := 4.0
## Faixas de casas por onde se passa de uma sala à outra, dentro da tela.
const PATH_COLUMNS := Vector2i(8, 11)
const PATH_ROWS := Vector2i(3, 6)
## As poças na folha delas, em casas: as grandes e as pequenas, na ordem de
## tools/pixel/water.py. Cada água do tema tem as suas linhas da folha. E a
## distância mínima entre duas na sala.
const WIDE_POOLS: Array[Rect2i] = [Rect2i(0, 0, 3, 2), Rect2i(3, 0, 3, 2)]
const SMALL_POOLS: Array[Rect2i] = [Rect2i(6, 0, 2, 1), Rect2i(6, 1, 2, 1)]
const POOL_ROWS := 2
const POOL_GAP := 5.0
## Quanto a goteira cai ao lado do meio da poça, em fração da largura dela,
## para não passar na frente da tocha.
const LEAK_SIDE := 0.22

## Casas da sala e o tema dela.
var area: Rect2i
var look: DungeonTheme
## Cantos das tochas e das colunas, em pixels do mundo.
var torches: Array[Vector2] = []
var piers: Array[Vector2] = []
## Bandeiras, peças grandes e o que fica no chão: [desenho, canto].
var hangings: Array[Array] = []
var furniture: Array[Array] = []
var strewn: Array[Array] = []
## A luz das janelas e do sol no piso: [desenho, canto].
var glows: Array[Array] = []
## O lugar da peça da sala do chefe, em pixels do mundo. O que ficaria atrás dela não entra.
var lair_place := Rect2()
## Poças: [peça da folha, casa do canto].
var puddles: Array[Array] = []
## As peças rentes ao chão, no centro.
var emblems: Array[Emblem] = []
## Os trilhos da mina: [pedaço da folha, canto].
var tracks: Array[Array] = []
## As colunas soltas no meio da sala, em casas.
var pillars: Array[Vector2i] = []
## Os bichinhos que moram nela.
var habitat: Habitat

var _map: ChapterMap
## A peça que fica sozinha na parede do norte.
var _feature: Texture2D
## O meio das colunas entre dois vãos, em casas, por linha.
var _columns := {}
## O lugar de cada tocha, bandeira e janela, em pixels do mundo.
var _hung: Array[Rect2] = []
## Casas do chão embaixo de uma peça grande, de uma poça ou de um trilho.
var _taken := {}


## Uma peça do centro: o desenho, o pedaço dele, em pixels do mundo, e o lugar, em
## casas. O canto pode cair no meio de uma casa.
class Emblem:
	var texture: Texture2D
	var piece: Rect2
	var place: Rect2
	var is_rug := false


func _init(map: ChapterMap, room: Rect2i, theme: DungeonTheme) -> void:
	_map = map
	area = room
	look = theme
	pillars = map.find_all(ChapterMap.PILLAR).filter(area.has_point)
	var hosts := look.lair != null and ChapterMap.cells_in(area).any(_holds_boss)
	if hosts and look.arena:
		_lay_arena()
	if not emblems:
		_place_emblems()
	if hosts:
		_host_boss()
	elif look.features and chance(area.position, 10) < FEATURED:
		_feature = look.features[pick(area.position, FEATURE_SALT, look.features.size())]
	_shine_on_emblem()
	if look.track:
		var line := MineTrack.new(map, area, _has_emblem)
		tracks = line.pieces
		_taken = line.cells
	var walls := ChapterMap.runs_of(ChapterMap.cells_in(area).filter(map.is_face))
	# As portas escolhem as tochas primeiro, e os trechos longos as respeitam.
	walls.sort_custom(func(a: Rect2i, b: Rect2i) -> bool: return a.size.x < b.size.x)
	for wall: Rect2i in walls:
		_dress(wall)
	_furnish()
	if look.water != DungeonTheme.Water.NONE:
		_flood()
	_strew()
	habitat = Habitat.new(map, self, hosts)


## Número de 0 a 99 que depende só da casa e do sal.
static func chance(cell: Vector2i, salt: int) -> int:
	var h := (cell.x * 73856093) ^ (cell.y * 19349663) ^ (salt * 83492791)
	h = (h ^ (h >> 13)) * 1274126177
	return (h & 0x7fffffff) % 100


## Um de count, sorteado pela casa e pelo sal. O resto da divisão não serve: os cantos das
## salas são múltiplos de 10, e o sorteio cairia quase sempre no mesmo.
static func pick(cell: Vector2i, salt: int, count: int) -> int:
	return chance(cell, salt) * count / 100


## Onde nasce cada chama das tochas.
func wicks() -> Array[Vector2]:
	var points: Array[Vector2] = []
	for corner: Vector2 in torches:
		for wick: Vector2 in look.wicks:
			points.append(corner + wick)
	return points


## O pé de uma peça grande no chão, no meio dela.
static func foot_of(piece: Array) -> Vector2:
	var size := (piece[0] as Texture2D).get_size()
	return (piece[1] as Vector2) + Vector2(size.x / 2.0, size.y - BELOW)


## O lugar de uma coluna solta, em pixels do mundo. A base dela enche a casa, e o
## resto passa por cima da casa de trás.
static func place_of_pillar(cell: Vector2i, pillar: Texture2D) -> Rect2:
	var place := ChapterMap.pixels_of(Rect2i(cell, Vector2i.ONE))
	return place.grow_individual(0.0, pillar.get_height() - place.size.y, 0.0, 0.0)


## Onde bate a gota de cada poça.
func leaks() -> Array[Vector2]:
	var points: Array[Vector2] = []
	for puddle: Array in puddles:
		var size := Vector2((puddle[0] as Rect2i).size)
		var spot := Vector2(puddle[1]) + size * Vector2(0.5 + LEAK_SIDE, 0.5)
		points.append(ArtTexture.snap(spot * TileAtlas.TILE))
	return points


## Enche um trecho de parede visto de frente.
func _dress(wall: Rect2i) -> void:
	var left := float(wall.position.x)
	var length := wall.size.x
	if length < 3 and _guards_door(wall):
		_hang(look.sconce, left + length / 2.0, wall.position.y)
		return
	# As pontas encostam na passagem ou, nos trechos longos, na parede do lado.
	if length > 5 or _map.is_inside(wall.position + Vector2i.LEFT):
		_add_pier(left + PIER_INSET, wall.position.y)
	if length > 5 or _map.is_inside(Vector2i(wall.end.x, wall.position.y)):
		_add_pier(wall.end.x - PIER_INSET, wall.position.y)
	if length < 3:
		return
	var bays := int(length / BAY) | 1
	for limit: int in BAYS:
		if length <= limit:
			bays = BAYS[limit]
			break
	var width := float(length) / bays
	var featured := _featured_bay(wall, bays)
	var before := 0.0
	for i: int in bays:
		var order := mini(i, bays - 1 - i)
		var texture := look.sconce
		if not texture:
			texture = _hanging(wall.position.y, order)
		elif order % 2 == 1:
			texture = _hanging(wall.position.y, order / 2)
		var x := left + (i + 0.5) * width
		if wall.position.y == area.position.y:
			x = clampf(x, area.position.x + KEYS_TAB, area.end.x - KEYS_TAB)
		if i == featured and _fits(_feature, x, wall.position.y, STAND):
			_stand(_feature, x, wall.position.y, STAND)
		else:
			_hang(texture, x, wall.position.y)
		if i > 0:
			var middle := (before + x) / 2.0
			_add_pier(middle, wall.position.y)
			_columns.get_or_add(wall.position.y, []).append(middle)
		before = x


## O vão em que a peça da sala fica no lugar do que penderia ali, ou -1: o do meio do trecho
## da parede do norte que passa pelo meio da sala. Só a que tem fogo toma o lugar de uma
## tocha. As outras vão para o vão do lado, para o meio da sala.
func _featured_bay(wall: Rect2i, bays: int) -> int:
	if not _feature or bays < BAYS[10] or wall.position.y != area.position.y:
		return -1
	if not wall.has_point(Vector2i(area.get_center().x, wall.position.y)):
		return -1
	var middle := bays / 2
	if not look.sconce or middle % 2 == 1 or look.embers.has(_feature):
		return middle
	var off := signi(2 * area.position.x + area.size.x - 2 * wall.position.x - wall.size.x)
	return middle + off if off else -1


## Verdadeiro no batente de uma porta: o bloqueio está ao lado ou logo abaixo.
func _guards_door(wall: Rect2i) -> bool:
	for step: Vector2i in [Vector2i.LEFT, Vector2i(wall.size.x, 0), Vector2i.DOWN]:
		if ChapterMap.is_slot(_map.tile(wall.position + step)):
			return true
	return false


## A peça de parede que vem depois de outras nesta linha da sala.
func _hanging(y: int, others: int) -> Texture2D:
	if look.hangings.is_empty():
		return null
	var first := pick(Vector2i(area.position.x, y), 7, look.hangings.size())
	return look.hangings[(first + others) % look.hangings.size()]


## Pendura um desenho com o meio em x, medido em casas. O que é mais alto que
## a face se apoia no pé dela.
func _hang(texture: Texture2D, x: float, y: int) -> void:
	if not texture:
		return
	var tile := TileAtlas.TILE
	var size := texture.get_size()
	var room := tile - CAP_HEIGHT - size.y
	var top := CAP_HEIGHT + (room / 2.0 if room > 0.0 else room)
	var corner := ArtTexture.snap(Vector2(x * tile - size.x / 2.0, y * tile + top))
	if lair_place.intersects(Rect2(corner, size)):
		return
	if texture != look.sconce:
		hangings.append([texture, corner])
		_hung.append(Rect2(corner, size))
		_cast_light(texture, x, y + 1)
		return
	for other: Vector2 in torches:
		var apart := (other - corner).abs() / tile
		if maxf(apart.x, apart.y) < TORCH_GAP:
			return
	torches.append(corner)
	_hung.append(Rect2(corner, size))


## A luz da janela no piso, só onde ele é livre e plano até onde ela chega.
func _cast_light(window: Texture2D, x: float, y: int) -> void:
	var light: Texture2D = look.window_lights.get(window)
	if not light:
		return
	var tile := TileAtlas.TILE
	var size := light.get_size()
	var corner := ArtTexture.snap(Vector2(x * tile - size.x / 2.0, y * tile + LIGHT_GAP))
	var from := ChapterMap.cell_of(corner)
	var to := ChapterMap.cell_of(corner + size - Vector2.ONE)
	var level := _map.height_level(from)
	for cell: Vector2i in ChapterMap.cells_in(Rect2i(from, to - from + Vector2i.ONE)):
		if not _map.is_firm(cell) or _map.height_level(cell) != level:
			return
	glows.append([light, corner])


## Põe uma coluna com o meio em x, medido em casas.
func _add_pier(x: float, y: int) -> void:
	var corner := ArtTexture.snap(Vector2(x - 0.5, y) * TileAtlas.TILE)
	if not lair_place.has_point(corner + TileAtlas.TILE * Vector2(0.5, 0.5)):
		piers.append(corner)


## Verdadeiro na parede em que não há coluna nem nada pendurado ou na frente.
func is_bare(place: Rect2) -> bool:
	var filled := _hung.duplicate()
	for corner: Vector2 in piers:
		var house := Rect2(corner, Vector2.ONE * TileAtlas.TILE)
		filled.append(house.grow_individual(-PIER_SIDE, 0.0, -PIER_SIDE, 0.0))
	for piece: Array in furniture:
		filled.append(Rect2(piece[1], (piece[0] as Texture2D).get_size()))
	return not filled.any(place.intersects)


## Verdadeiro onde o chão está livre, sem nada posto, e todo na mesma altura.
func is_open(place: Rect2i) -> bool:
	var level := _map.height_level(place.position)
	for y: int in range(place.position.y, place.end.y):
		for x: int in range(place.position.x, place.end.x):
			var cell := Vector2i(x, y)
			if not _map.is_clear(cell) or _taken.has(cell) or _map.height_level(cell) != level:
				return false
	return true


func _has_emblem(cell: Vector2i) -> bool:
	return emblems.any(_covers.bind(cell))


static func _covers(one: Emblem, cell: Vector2i) -> bool:
	return one.place.intersects(Rect2(cell, Vector2.ONE))


## Verdadeiro na casa coberta pelo tapete, que não reflete.
func has_rug(cell: Vector2i) -> bool:
	return emblems.any(func(one: Emblem) -> bool: return one.is_rug and _covers(one, cell))


## De que é o chão num ponto da sala, para as pegadas. pools é a imagem da folha das
## poças.
func soil_at(point: Vector2, pools: Image) -> StringName:
	for puddle: Array in puddles:
		var pool := ChapterMap.pixels_of(puddle[0])
		var inside := point - Vector2(puddle[1]) * TileAtlas.TILE
		if Rect2(Vector2.ZERO, pool.size).has_point(inside):
			if pools.get_pixelv((pool.position + inside) * ArtTexture.DENSITY).a > 0.0:
				return PawPrints.WATER
	var cell := ChapterMap.cell_of(point)
	if not _map.is_clear(cell):
		return PawPrints.NONE
	return PawPrints.HARD if _taken.has(cell) or _has_emblem(cell) else look.soil


## A peça do chão da sala do chefe, entre o pé da que está na parede do fundo e o da
## parede do sul.
func _lay_arena() -> void:
	var middle := area.position.x + area.size.x / 2.0
	var north := area.position.y + 1.0 + LAIR_STAND
	var south := area.end.y - 1.0 - SKIRT
	var size := look.arena.get_size() / TileAtlas.TILE
	var one := Emblem.new()
	one.texture = look.arena
	one.piece = Rect2(Vector2.ZERO, look.arena.get_size())
	one.place = Rect2(Vector2(middle, (north + south) / 2.0) - size / 2.0, size)
	one.is_rug = look.rug
	if is_open(_cells_under(one.place)):
		emblems.append(one)


## A sala do chefe leva a peça grande dele na parede do fundo, na direção da do chão: de
## pé ou, onde a parede dá para o abismo, presa nela. A que não couber fica de fora.
func _host_boss() -> void:
	var y := area.position.y
	var middle := area.position.x + area.size.x / 2.0
	if emblems:
		middle = emblems[0].place.get_center().x
	if look.lair_hangs:
		if _map.is_pit(Vector2i(floori(middle), y + 1)):
			lair_place = _place_of(look.lair, middle, y, LAIR_HANG)
			hangings.append([look.lair, lair_place.position])
	elif _fits(look.lair, middle, y, LAIR_STAND):
		_stand(look.lair, middle, y, LAIR_STAND)
		lair_place = _place_of(look.lair, middle, y, LAIR_STAND)
		_cast_light(look.lair, middle, y + 2)
	if lair_place.has_area():
		_hung.append(lair_place)


## A peça do centro troca de uma sala para a vizinha. Se a da vez não cabe no meio, tenta a
## outra, e se é por uma parede ou um buraco encostado nela, as duas tentam o meio do maior
## piso livre e do igual a ele do outro lado. Nas ilhas da torre, cada uma leva a dela, e a
## da mina não sai de onde os trilhos se cruzam.
func _place_emblems() -> void:
	var screen := area.position / ChapterRooms.ROOM_TILES
	var turn := screen.x + screen.y + look.first_emblem
	if look.loose_emblems:
		for open_floor: Rect2i in open_floors():
			turn = _place_emblem(open_floor, turn, 0.0) + 1
	elif look.track:
		_place_emblem(area, turn, 0.0)
	elif _place_emblem(area, turn, EMBLEM_GAP) < 0 and _emblem_for(area, turn, 0.0) >= 0:
		for open_floor: Rect2i in open_floors():
			_place_emblem(open_floor, turn, EMBLEM_GAP)


## Põe no meio de um piso a peça que cabe nele. Devolve qual, ou -1.
func _place_emblem(open_floor: Rect2i, turn: int, gap: float) -> int:
	var kind := _emblem_for(open_floor, turn, gap)
	if kind >= 0:
		var one := Emblem.new()
		one.texture = look.atlas
		one.piece = ChapterMap.pixels_of(Rect2i(TileAtlas.EMBLEMS[kind], look.emblems[kind]))
		one.place = _middle_of(open_floor, look.emblems[kind])
		one.is_rug = look.rug and kind == 0
		emblems.append(one)
	return kind


## A primeira peça, a partir da vez, que cabe no meio de um piso com gap casas de folga até
## o que não é piso, ou -1.
func _emblem_for(open_floor: Rect2i, turn: int, gap: float) -> int:
	for i: int in look.emblems.size():
		var kind := (turn + i) % look.emblems.size()
		var place := _middle_of(open_floor, look.emblems[kind])
		var around := ChapterMap.cells_in(_cells_under(place.grow(gap)))
		if is_open(_cells_under(place)) and around.all(_map.is_firm):
			return kind
	return -1


static func _middle_of(open_floor: Rect2i, size: Vector2i) -> Rect2:
	return Rect2(Vector2(open_floor.position) + Vector2(open_floor.size - size) / 2.0, size)


## As casas em que um lugar encosta, que pode começar no meio de uma.
static func _cells_under(place: Rect2) -> Rect2i:
	var from := Vector2i(place.position.floor())
	return Rect2i(from, Vector2i(place.end.ceil()) - from)


## O sol que entra pelo teto bate na peça do centro.
func _shine_on_emblem() -> void:
	if emblems and look.sun_pool:
		var middle := emblems[0].place.get_center() * TileAtlas.TILE
		glows.append([look.sun_pool, ArtTexture.snap(middle - look.sun_pool.get_size() / 2.0)])


## O maior pedaço de piso livre em que cabe a menor das peças, e o igual a ele do outro
## lado da sala, se houver.
func open_floors() -> Array[Rect2i]:
	var widest := Rect2i()
	for corner: Vector2i in ChapterMap.cells_in(area).filter(_map.is_clear):
		# Dali até o fim da sala, já não cabe um maior.
		if Rect2i(corner, area.end - corner).get_area() <= widest.get_area():
			continue
		var place := Rect2i(corner, look.emblems.back())
		if not is_open(place):
			continue
		for side: Side in [SIDE_RIGHT, SIDE_BOTTOM]:
			while is_open(place.grow_side(side, 1)):
				place = place.grow_side(side, 1)
		if place.get_area() > widest.get_area():
			widest = place
	if not widest.has_area():
		return []
	var across := area.position.x + area.end.x - widest.end.x
	var twin := Rect2i(Vector2i(across, widest.position.y), widest.size)
	if twin.intersects(widest) or not is_open(twin):
		return [widest]
	return [widest, twin]


## Peças grandes à frente das colunas das paredes: estantes, estátuas,
## máquinas.
func _furnish() -> void:
	for screen: Rect2i in ChapterRooms.screens_in(area):
		_furnish_screen(screen)


func _holds_boss(cell: Vector2i) -> bool:
	return MapLegend.BOSSES.has(_map.tile(cell))


## Os dois lados da tela levam as mesmas peças: a guarda nas colunas mais perto
## do meio da parede do norte, e as outras nas demais, em lugares sorteados. Um
## par ao menos entra em toda tela em que alguma couber.
func _furnish_screen(screen: Rect2i) -> void:
	var middle := screen.position.x + screen.size.x / 2.0
	# Cada lugar é a distância até o meio e a linha da parede.
	var places: Array[Vector2] = []
	for y: int in range(screen.position.y, screen.end.y):
		for reach: float in _reaches(screen, y):
			places.append(Vector2(reach, y))
	if look.guard and places and int(places[0].y) == area.position.y:
		_stand_pair(look.guard, middle, places.pop_front())
	places.sort_custom(func(a: Vector2, b: Vector2) -> bool: return _lot(a) < _lot(b))
	# As telas vizinhas começam em peças diferentes, nos dois sentidos.
	var turn := screen.position / ChapterRooms.ROOM_TILES * Vector2i(look.pairs, look.pairs + 1)
	var first := (turn.x + turn.y) % look.furniture.size()
	var pieces := look.furniture.slice(first) + look.furniture.slice(0, first)
	var pairs := 0
	for piece: Texture2D in pieces:
		if pairs == look.pairs:
			return
		for place: Vector2 in places:
			if pairs > 0 and _lot(place) >= FURNISHED:
				break
			if _stand_pair(piece, middle, place):
				places.erase(place)
				pairs += 1
				break


## A vez de um lugar no sorteio das peças grandes.
func _lot(place: Vector2) -> int:
	return chance(Vector2i(area.position.x + int(place.x), int(place.y)), 5)


## Põe a peça dos dois lados do meio, onde couber. Verdadeiro se alguma entrou.
func _stand_pair(piece: Texture2D, middle: float, place: Vector2) -> bool:
	var stands := false
	for side: float in [-1.0, 1.0]:
		var x := _amid(middle + side * place.x, int(place.y))
		if _fits(piece, x, int(place.y), STAND):
			_stand(piece, x, int(place.y), STAND)
			stands = true
	return stands


## O meio do espaço livre na parede em volta de uma coluna, em casas.
func _amid(x: float, y: int) -> float:
	var column := x * TileAtlas.TILE
	var left := column - TileAtlas.TILE * 2.0
	var right := column + TileAtlas.TILE * 2.0
	for hung: Rect2 in _hung:
		if ChapterMap.cell_of(hung.get_center()).y != y:
			continue
		if hung.get_center().x < column:
			left = maxf(left, hung.end.x)
		else:
			right = minf(right, hung.position.x)
	return x + clampf((left + right) / 2.0 / TileAtlas.TILE - x, -SWAY, SWAY)


## As distâncias das colunas de uma parede ao meio da tela, da menor à maior.
func _reaches(screen: Rect2i, y: int) -> Array[float]:
	var reaches: Array[float] = []
	var middle := screen.position.x + screen.size.x / 2.0
	for x: float in _columns.get(y, []):
		var reach := absf(x - middle)
		if reach < MIDDLE_GAP or reach > screen.size.x / 2.0:
			continue
		if reaches.all(func(other: float) -> bool: return absf(other - reach) > 1.0):
			reaches.append(reach)
	reaches.sort()
	return reaches


## Verdadeiro onde a peça cabe sem tapar passagem, tocha, janela nem nada do
## jogo.
func _fits(piece: Texture2D, x: float, y: int, foot: float) -> bool:
	var place := _place_of(piece, x, y, foot).grow_individual(AIR, 0.0, AIR, 0.0)
	var from := ChapterMap.cell_of(place.position).x
	var wall := Rect2i(from, y, ChapterMap.cell_of(place.end).x - from + 1, 1)
	for cell: Vector2i in ChapterMap.cells_in(wall):
		if not _map.is_face(cell):
			return false
	if not is_open(Rect2i(wall.position + Vector2i.DOWN, wall.size)):
		return false
	for cell: Vector2i in pillars:
		if place.intersects(place_of_pillar(cell, look.pillar)):
			return false
	return not _hung.any(func(hung: Rect2) -> bool: return place.intersects(hung))


func _place_of(piece: Texture2D, x: float, y: int, foot: float) -> Rect2:
	var size := piece.get_size()
	var corner := Vector2(x, y + 1 + foot) * TileAtlas.TILE - Vector2(size.x / 2.0, size.y - BELOW)
	return Rect2(ArtTexture.snap(corner), size)


## Põe uma peça grande com o meio em x, medido em casas, e o pé a foot casas do
## pé da parede.
func _stand(piece: Texture2D, x: float, y: int, foot: float) -> void:
	var place := _place_of(piece, x, y, foot)
	furniture.append([piece, place.position])
	var from := ChapterMap.cell_of(Vector2(place.position.x, (y + 1.5) * TileAtlas.TILE))
	var to := ChapterMap.cell_of(Vector2(place.end.x - 1.0, (y + 1.5) * TileAtlas.TILE))
	for cell: Vector2i in ChapterMap.cells_in(Rect2i(from, to - from + Vector2i.ONE)):
		_taken[cell] = true


## Duas poças por tela: a grande aos pés de uma tocha, que se vê nela, e a
## pequena em qualquer lugar.
func _flood() -> void:
	for screen: Rect2i in ChapterRooms.screens_in(area):
		var lit: Array[Vector2i] = []
		for corner: Vector2 in torches:
			var cell := ChapterMap.cell_of(corner)
			if screen.has_point(cell):
				lit.append(cell + Vector2i(-1, 1))
		_pour(lit, WIDE_POOLS)
		_pour(ChapterMap.cells_in(screen), SMALL_POOLS)


## Abre uma poça na primeira casa sorteada em que ela cabe inteira.
func _pour(corners: Array[Vector2i], pools: Array[Rect2i]) -> void:
	for corner: Vector2i in by_lot(corners):
		var pool := pools[chance(corner, 6) % pools.size()]
		var place := Rect2i(corner, pool.size)
		if not is_open(place) or ChapterMap.cells_in(place).any(_has_emblem):
			continue
		if puddles.all(func(other: Array) -> bool: return corner.distance_to(other[1]) >= POOL_GAP):
			pool.position.y += look.water * POOL_ROWS
			puddles.append([pool, corner])
			for cell: Vector2i in ChapterMap.cells_in(place):
				_taken[cell] = true
			return


## Ossos, neve e afins: poucos, junto das paredes e fora do caminho.
func _strew() -> void:
	if look.floor_props.is_empty():
		return
	var chosen: Array[Vector2i] = []
	var most := LITTER * ChapterRooms.screens_in(area).size()
	for cell: Vector2i in by_lot(ChapterMap.cells_in(area).filter(_takes_litter)):
		if chosen.size() >= most:
			break
		if chosen.all(func(other: Vector2i) -> bool: return other.distance_to(cell) >= LITTER_GAP):
			chosen.append(cell)
	var tile := TileAtlas.TILE
	for cell: Vector2i in chosen:
		var prop: Texture2D = look.floor_props[chance(cell, 8) % look.floor_props.size()]
		var size := prop.get_size()
		var corner := Vector2((tile - size.x) / 2.0, tile - size.y - 4.0)
		strewn.append([prop, Vector2(cell) * tile + ArtTexture.snap(corner)])


## As casas pela vez de cada uma no sorteio do que fica no chão.
static func by_lot(cells: Array[Vector2i]) -> Array[Vector2i]:
	var lots: Array[Vector3i] = []
	for cell: Vector2i in cells:
		lots.append(Vector3i(chance(cell, 5), cell.x, cell.y))
	lots.sort()
	var drawn: Array[Vector2i] = []
	for lot: Vector3i in lots:
		drawn.append(Vector2i(lot.y, lot.z))
	return drawn


func _takes_litter(cell: Vector2i) -> bool:
	if not _map.is_plain(cell) or _taken.has(cell):
		return false
	var place := Vector2i(
		posmod(cell.x, ChapterRooms.ROOM_TILES.x), posmod(cell.y, ChapterRooms.ROOM_TILES.y)
	)
	if place.x >= PATH_COLUMNS.x and place.x <= PATH_COLUMNS.y:
		return false
	if place.y >= PATH_ROWS.x and place.y <= PATH_ROWS.y:
		return false
	for step: Vector2i in [Vector2i.UP, Vector2i.LEFT, Vector2i.RIGHT]:
		if _map.is_wall(cell + step):
			return true
	return false
