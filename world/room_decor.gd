class_name RoomDecor
extends RefCounted
## Compõe os enfeites de uma sala. Aqui se decide o lugar de cada coisa, e o
## RoomPainter pinta.
##
## Cada trecho de parede se divide em vãos iguais, com uma coluna entre eles, e
## os vãos se enchem em espelho: tocha, bandeira, tocha. Cada vão leva a peça da vez, a mesma
## dos dois lados se elas ficam longe uma da outra. As passagens ficam entre duas
## colunas, e as portas entre duas tochas. Em cada tela, uma peça grande fica sozinha no
## meio de um trecho longo, e as outras aos pares, na frente das colunas. A vez de cada uma
## pelo mapa é do PieceTurns, e o que fica rente ao chão é do RoomFloor. Tudo sai da forma da
## sala, da ordem das salas e de um sorteio por posição (CellLot), então a mesma dungeon
## fica igual em toda partida.

## Até quantas casas de parede levam 1, 3 e 5 vãos. Daí em diante, a largura
## de um vão, em casas. O número de vãos é sempre ímpar, para haver um no meio.
const BAYS := {5: 1, 10: 3, 15: 5}
const BAY := 2.6
## Distância mínima entre duas tochas, em casas.
const TORCH_GAP := 2.6
## As luminárias das paredes dos lados ficam no meio de cada trecho largo, a partir deste
## tamanho, e nos compridos cada uma cuida de um pedaço, em casas. SIDE_LIFT é a distância do
## pé da parede às costas delas, em pixels do mundo.
const SIDE_RUN := 4
const SIDE_REACH := 6.0
const SIDE_LIFT := 18.0
## Do lado da sala ao meio da primeira tocha do alto, em casas, para o canto ficar livre.
const CORNER_ROOM := 2.62
## Do fim do trecho ao meio da coluna que fica na ponta, em casas, e do lado da casa a
## qualquer uma, que fica no meio dela, em pixels do mundo.
const PIER_INSET := 0.25
const PIER_SIDE := 6.0
## Altura do topo da parede na casa da face, em pixels do mundo.
const CAP_HEIGHT := 8.0
## Quanto a ombreira de um portão passa do vão dele, em pixels do mundo.
const JAMB := 14.0 * ArtTexture.PIXEL
## Do lado da casa de um objeto alto ao do desenho dele, com folga, em pixels do mundo.
const TALL_SIDE := 4.0
## Do pé da parede ao começo da luz de uma janela, em pixels do mundo.
const LIGHT_GAP := 6.0
## Do alto do desenho da luz de uma janela do lado ao meio dela, onde nasce, e do pé da parede
## ao meio da janela, em pixels do mundo.
const SIDE_LIGHT_TOP := 21.0
const SIDE_PANE := 13.0
## Distância mínima das peças grandes ao meio da tela e o pé delas a partir do
## da parede, em casas. Rente à parede, ninguém passa por trás. A da sala do
## chefe, que é mais alta, fica mais à frente, ou meia casa abaixo da parede, se
## presa nela.
const MIDDLE_GAP := 2.0
const STAND := 0.4
const LAIR_STAND := 0.95
const LAIR_HANG := 0.5
## Quanto do desenho delas fica abaixo do pé (tools/pixel/sprites/furniture.py)
## e a folga mínima até o que está pendurado do lado, em pixels do mundo.
const BELOW := 8.0
const AIR := 1.0
## De cada cem pares de colunas, quantos levam uma, e quanto ela pode sair da
## frente da coluna para ficar no meio do que está pendurado dos dois lados, em
## casas.
const FURNISHED := 78
const SWAY := 0.3
## Mais perto do meio da tela que isto, em casas, a peça fica de um lado só: as duas do par
## estariam lado a lado, sem nada entre elas.
const PAIR_GAP := 3.0
## De cada cem telas, quantas têm uma peça grande sozinha, se houver nelas um trecho de parede
## longo, e a menor distância entre duas iguais, em telas, que deixa a sala vizinha sem ela.
## Quantas casas para cada lado e para baixo da peça grande não pode haver baú.
const CHEST_CLEARANCE := Vector2i(2, 4)
const FEATURED := 90
const FEATURE_GAP := 1.5
## A quantas casas das chamas o meio de uma sala pede a luz do teto, o chão livre que ela
## quer em volta, em casas, e o ponto que não existe.
const DIM := 4.0
const BEAM := Vector2i(4, 4)
## Até quantas casas os raios dela sobem do piso, e quanto pendem para o oeste a cada casa.
const BEAM_RISE := 6
const BEAM_LEAN := 150.0 / 360.0
const NOWHERE := Vector2(-1.0, -1.0)

## Casas da sala e o tema dela.
var area: Rect2i
var look: DungeonTheme
## Cantos das tochas e das colunas, em pixels do mundo, e qual das luminárias do tema
## (DungeonTheme.sconces) está em cada tocha.
var torches: Array[Vector2] = []
var sconces: Dictionary[Vector2, Array] = {}
var piers: Array[Vector2] = []
## Bandeiras, luminárias das paredes dos lados e peças grandes: [desenho, canto].
var hangings: Array[Array] = []
var brackets: Array[Array] = []
var furniture: Array[Array] = []
## As janelas altas das paredes dos lados da sala do chefe: [desenho, canto].
var panes: Array[Array] = []
## A luz das janelas e do teto no piso: [desenho, canto, se sai espelhada].
var glows: Array[Array] = []
## Onde bate a que vem do teto, em pixels do mundo, ou NOWHERE, e quanto ela sobe dali até o alto
## da parede em que nasce, ou zero.
var overhead := NOWHERE
var overhead_rise := 0.0
## O lugar da peça da sala do chefe, em pixels do mundo. O que ficaria atrás dela não entra.
var lair_place := Rect2()
## As colunas soltas no meio da sala, em casas, e a peça de cada uma ou de cada par delas:
## [casas, desenho].
var pillars: Array[Vector2i] = []
var pillar_pieces: Array[Array] = []
## Os pedestais: [casas, qual dos desenhos do tema, se há uma estátua nele].
var pedestals: Array[Array] = []
## As manchas do piso: [casa do atlas, casa do mapa].
var stains: Array[Array] = []
## O que fica rente ao chão, o que se junta nos cantos e os bichinhos que moram na sala.
var ground: RoomFloor
var railing: Railing
var corners: RoomCorners
var habitat: Habitat

var _map: ChapterMap
## O que pende e o que fica de pé nesta sala.
var _hangings: Array[Texture2D] = []
var _standing: Array[Texture2D] = []
## As casas dos pedestais, que são parede e não têm face, e se há uma estátua neles.
var _plinths: Dictionary[Vector2i, bool] = {}
## O vão que uma peça grande sozinha toma, pela primeira casa do trecho de parede dele.
var _featured := {}
## O meio das colunas entre dois vãos, em casas, por linha.
var _columns := {}
## O lugar de cada tocha, bandeira e janela, em pixels do mundo. No fim entram os das peças
## grandes, das luminárias dos lados e dos enfeites de canto.
var _hung: Array[Rect2] = []
## E das casas de portão, com as ombreiras, e das que guardam o que abre um chefe.
var _arches: Array[Rect2] = []
var _devices: Array[Rect2] = []


func _init(map: ChapterMap, room: Rect2i, theme: DungeonTheme, shape: WallShape) -> void:
	_map = map
	area = room
	look = theme
	pillars = map.find_all(ChapterMap.PILLAR).filter(area.has_point)
	_raise_pillars()
	if look.pedestals:
		_raise_pedestals(shape)
	railing = Railing.new(shape, area, look.railing, _plinths)
	for cell: Vector2i in ChapterMap.cells_in(area):
		if map.is_locked(cell):
			var arch := ChapterMap.pixels_of(Rect2i(cell, Vector2i.ONE))
			_arches.append(arch.grow_individual(JAMB, 0.0, JAMB, 0.0))
	for place: Rect2i in WallDevice.places_in(map, area).values():
		_devices.append(ChapterMap.pixels_of(place))
	var hosts := ChapterMap.cells_in(area).any(_holds_boss)
	_hangings = look.fitting(look.hangings, hosts)
	_standing = look.fitting(look.furniture, hosts)
	ground = RoomFloor.new(map, area, look, hosts, _ways_to_boss(shape))
	if hosts and look.lair:
		_host_boss()
	var walls := ChapterMap.runs_of(ChapterMap.cells_in(area).filter(is_face))
	# As portas escolhem as tochas primeiro, e os trechos longos as respeitam.
	walls.sort_custom(func(a: Rect2i, b: Rect2i) -> bool: return a.size.x < b.size.x)
	if not hosts:
		for screen: Rect2i in ChapterRooms.screens_in(area):
			_feature_in(screen, walls)
	for wall: Rect2i in walls:
		_dress(wall)
	if look.brackets:
		_light_sides(shape, hosts)
	for screen: Rect2i in ChapterRooms.screens_in(area):
		_furnish(screen)
	piers = piers.filter(func(corner: Vector2) -> bool: return not _is_replaced(corner))
	for piece: Array in furniture + brackets + panes:
		_hung.append(Rect2(piece[1], (piece[0] as Texture2D).get_size()))
	corners = RoomCorners.new(map, shape, self, _hung)
	_stain(shape)
	ground.scatter(torches)
	_light_from_above(hosts)
	habitat = Habitat.new(map, self, hosts)


## Põe as manchas onde o sorteio do piso pede uma, dentro do limite das peças pequenas. O sorteio
## sozinho punha duas iguais lado a lado.
func _stain(shape: WallShape) -> void:
	for cell: Vector2i in ChapterMap.cells_in(area):
		if not (_map.is_plain(cell) and shape.is_floor(cell)):
			continue
		if TileAtlas.decal_of(cell, look.decal_chance) not in TileAtlas.STAINS:
			continue
		var turn := look.turns.fresh(TileAtlas.STAINS, Vector2(cell))
		if turn and not shape.is_framed(cell):
			var stain := TileAtlas.STAINS[turn[0]]
			stains.append([stain, cell])
			look.turns.take(stain, Vector2(cell))


## Onde nasce cada chama das tochas.
func wicks() -> Array[Vector2]:
	return _on_torches(1)


## E o fio de fumaça das velas que se apagaram.
func smokes() -> Array[Vector2]:
	return _on_torches(2)


## Os pontos que cada luminária do tema guarda no lugar index dela, em todas as tochas.
func _on_torches(index: int) -> Array[Vector2]:
	var points: Array[Vector2] = []
	for corner: Vector2 in torches:
		for spot: Vector2 in sconces[corner][index]:
			points.append(corner + spot)
	return points


## E das luminárias das paredes dos lados. A do leste é o espelho da do oeste.
func side_wicks() -> Array[Vector2]:
	var points: Array[Vector2] = []
	for piece: Array in brackets:
		var lamp: Texture2D = piece[0]
		for wick: Vector2 in look.side_wicks:
			if lamp == look.brackets[1]:
				wick.x = lamp.get_width() - wick.x
			points.append(piece[1] + wick)
	return points


## O meio de cada tocha e luminária, de onde sai a luz, e o lado em que fica a parede dela.
func lamps() -> Dictionary[Vector2, Vector2]:
	var middles: Dictionary[Vector2, Vector2] = {}
	for corner: Vector2 in torches:
		middles[corner + look.sconce.get_size() / 2.0] = Vector2.UP
	for piece: Array in brackets:
		var lamp: Texture2D = piece[0]
		var wall := Vector2.LEFT if lamp == look.brackets[0] else Vector2.RIGHT
		middles[piece[1] + lamp.get_size() / 2.0] = wall
	return middles


## O pé de uma peça grande no chão, no meio dela.
static func foot_of(piece: Array) -> Vector2:
	var size := (piece[0] as Texture2D).get_size()
	return (piece[1] as Vector2) + Vector2(size.x / 2.0, size.y - BELOW)


## O lugar de uma coluna solta, em pixels do mundo. A base dela enche a casa, ou as duas de um
## par, e o resto passa por cima do que está atrás.
static func place_of_pillar(cells: Rect2i, pillar: Texture2D) -> Rect2:
	var place := ChapterMap.pixels_of(cells)
	return place.grow_individual(0.0, pillar.get_height() - place.size.y, 0.0, 0.0)


## Verdadeiro na parede que se vê de frente, onde se pendura algo. O pedestal não é uma.
func is_face(cell: Vector2i) -> bool:
	return _map.is_face(cell) and not _plinths.has(cell)


# --- As colunas e os pedestais --------------------------------------------


## Põe a peça de cada coluna solta. Onde o tema tem o desenho das duas juntas, um par é uma peça
## só, e os desenhos dele se revezam pelo mapa.
func _raise_pillars() -> void:
	for place: Rect2i in ChapterMap.runs_of(pillars):
		if look.pillar_pairs and place.size.x == ChapterMap.PILLARS_ABREAST:
			var kind := look.turns.order(look.pillar_pairs, place.get_center())[0]
			look.turns.take(look.pillar_pairs[kind], place.get_center())
			pillar_pieces.append([place, look.pillar_pairs[kind]])
			continue
		for cell: Vector2i in ChapterMap.cells_in(place):
			pillar_pieces.append([Rect2i(cell, Vector2i.ONE), look.pillar])


## Põe um pedestal em cada bloco solto de 2x2 casas. Os desenhos do tema se revezam pelo mapa,
## como as peças de parede.
func _raise_pedestals(shape: WallShape) -> void:
	var kinds := range(look.pedestals.length(&"base"))
	for cell: Vector2i in ChapterMap.cells_in(area):
		var place := shape.pedestal_at(cell)
		if not place.has_area() or place.position != cell:
			continue
		var kind: int = look.turns.order(kinds, place.get_center())[0]
		look.turns.take(kind, place.get_center())
		var is_filled := _is_clear_behind(place)
		pedestals.append([place, kind, is_filled])
		for part: Vector2i in ChapterMap.cells_in(place):
			_plinths[part] = is_filled


## Verdadeiro se atrás de um pedestal não há nada do jogo, que a estátua taparia: chão livre,
## gelo ou buraco na fileira que ela esconde. Na de trás dela pode haver também uma parede.
func _is_clear_behind(place: Rect2i) -> bool:
	for cell: Vector2i in ChapterMap.cells_in(Rect2i(place.position + Vector2i.UP * 2, place.size)):
		var is_vacant := (
			_map.is_plain(cell) or _map.is_pit(cell) or _map.tile(cell) == MapLegend.ICE
		)
		var is_wall := _map.is_wall(cell) and cell.y < place.position.y - 1
		if _map.used_ice.get(cell, false) or not (is_vacant or is_wall):
			return false
	return true


# --- As paredes -----------------------------------------------------------


## Enche um trecho de parede visto de frente.
func _dress(wall: Rect2i) -> void:
	var y := wall.position.y
	var length := wall.size.x
	if length < 3 and (_guards_door(wall) or _tops_ledge(wall)):
		_hang(look.sconce, wall.position.x + length / 2.0, y)
		return
	# As pontas encostam na passagem ou, nos trechos longos, na parede do lado.
	if length > 5 or _map.is_inside(wall.position + Vector2i.LEFT):
		_add_pier(wall.position.x + PIER_INSET, y)
	if length > 5 or _map.is_inside(Vector2i(wall.end.x, y)):
		_add_pier(wall.end.x - PIER_INSET, y)
	if length >= 3:
		_fill_bays(wall)


func _fill_bays(wall: Rect2i) -> void:
	var y := wall.position.y
	var bays := _bays_in(wall.size.x)
	var featured: int = _featured.get(wall.position, -1)
	var before := 0.0
	for i: int in bays:
		var x := _middle_of(wall, i, bays)
		if look.sconce and i != featured and mini(i, bays - 1 - i) % 2 == 0:
			_hang(look.sconce, x, y)
		if i > 0:
			var middle := (before + x) / 2.0
			_add_pier(middle, y)
			_columns.get_or_add(y, []).append(middle)
		before = x
	for reach: int in bays / 2 + 1:
		if not look.sconce or reach % 2 == 1:
			_hang_pair(wall, bays, reach)


## Enche os dois vãos que ficam à mesma distância das pontas do trecho, ou o do meio, com a
## peça da vez que cabe nos dois ou, se nenhuma cabe, com uma para cada. Alguns temas deixam
## vãos vazios, e fica vazio também o que não tem peça que caiba nele.
func _hang_pair(wall: Rect2i, bays: int, reach: int) -> void:
	var y := wall.position.y
	if CellLot.chance(Vector2i(area.position.x + reach, y), 7) >= look.hanging_chance:
		return
	var spots: Array[Vector2] = []
	for bay: int in [reach] if 2 * reach == bays - 1 else [reach, bays - 1 - reach]:
		if bay != _featured.get(wall.position, -1):
			spots.append(Vector2(_middle_of(wall, bay, bays), y))
	var both := -1
	if spots.size() == 2:
		both = look.turns.twin(_hangings, spots[0], spots[1])
	for spot: Vector2 in spots:
		var turn := look.turns.fresh(_hangings, spot)
		if turn:
			_hang(_hangings[both if both in turn else turn[0]], spot.x, y)


static func _bays_in(length: int) -> int:
	for limit: int in BAYS:
		if length <= limit:
			return BAYS[limit]
	return int(length / BAY) | 1


## O meio de um vão, em casas. Os da parede do norte ficam longe do canto.
func _middle_of(wall: Rect2i, bay: int, bays: int) -> float:
	var x := wall.position.x + (bay + 0.5) * wall.size.x / bays
	if wall.position.y == area.position.y:
		x = clampf(x, area.position.x + CORNER_ROOM, area.end.x - CORNER_ROOM)
	return x


## Põe a peça grande que fica sozinha numa tela, no primeiro trecho de parede em que uma
## couber: o do alto da sala que passa pelo meio da tela e, depois dele, do mais longo ao mais
## curto. walls vem do mais curto ao mais longo.
func _feature_in(screen: Rect2i, walls: Array[Rect2i]) -> void:
	if CellLot.chance(screen.position, 10) >= FEATURED:
		return
	var stages := walls.filter(
		func(wall: Rect2i) -> bool:
			return screen.has_point(wall.get_center()) and _bays_in(wall.size.x) >= BAYS[10]
	)
	stages.reverse()
	var top := Vector2i(screen.get_center().x, area.position.y)
	var first := stages.find_custom(func(wall: Rect2i) -> bool: return wall.has_point(top))
	if first > 0:
		stages.push_front(stages.pop_at(first))
	for wall: Rect2i in stages:
		for i: int in look.turns.order(look.features, wall.get_center(), FEATURE_GAP):
			var piece := look.features[i]
			var bay := _bay_for(piece, wall, screen)
			if bay >= 0:
				var x := _middle_of(wall, bay, _bays_in(wall.size.x))
				_stand(piece, x, wall.position.y, STAND)
				_featured[wall.position] = bay
				return


## O vão em que uma peça grande fica no lugar do que penderia ali, ou -1: o do meio do
## trecho. Só a que tem fogo toma o lugar de uma tocha. As outras vão para o vão do lado, para
## o meio da tela.
func _bay_for(piece: Texture2D, wall: Rect2i, screen: Rect2i) -> int:
	var bays := _bays_in(wall.size.x)
	var bay := bays / 2
	if look.sconce and bay % 2 == 0 and not look.embers.has(piece):
		var off := 2 * (screen.position.x - wall.position.x) + screen.size.x - wall.size.x
		if off == 0:
			return -1
		bay += signi(off)
	var x := _middle_of(wall, bay, bays)
	var fits := _fits(piece, x, wall.position.y, STAND) and not _over_chest(x, wall.position.y)
	return bay if fits else -1


## Verdadeiro se há um baú logo abaixo do meio x da peça grande, na parede da linha y. Com a
## boca escura do iglu em cima do baú, ela parecia uma porta.
func _over_chest(x: float, y: int) -> bool:
	var below := Rect2i(
		floori(x) - CHEST_CLEARANCE.x, y + 1, CHEST_CLEARANCE.x * 2, CHEST_CLEARANCE.y
	)
	return ChapterMap.cells_in(below).any(
		func(cell: Vector2i) -> bool: return ChapterMap.is_location(_map.tile(cell))
	)


## Verdadeiro no batente de uma porta: o bloqueio está ao lado ou logo abaixo.
func _guards_door(wall: Rect2i) -> bool:
	for step: Vector2i in [Vector2i.LEFT, Vector2i(wall.size.x, 0), Vector2i.DOWN]:
		if ChapterMap.is_slot(_map.tile(wall.position + step)):
			return true
	return false


## Verdadeiro ao lado de uma passagem no alto de um degrau: a luz mostra que há aonde subir.
func _tops_ledge(wall: Rect2i) -> bool:
	return wall.size.x == 2 and _map.is_ledge(wall.position + 2 * Vector2i.DOWN)


## Pendura um desenho com o meio em x, medido em casas. O que é mais alto que
## a face se apoia no pé dela.
func _hang(texture: Texture2D, x: float, y: int) -> void:
	if not texture:
		return
	var tile := TileAtlas.TILE
	var size := texture.get_size()
	var room := tile - CAP_HEIGHT - size.y
	var top := y * tile + CAP_HEIGHT + (room / 2.0 if room > 0.0 else room)
	# A ponta que passasse do alto da sala apareceria na borda de baixo da sala de cima.
	var corner := Vector2(x * tile - size.x / 2.0, maxf(top, area.position.y * tile))
	corner = ArtTexture.snap(corner)
	var place := Rect2(corner, size)
	if (
		_devices.any(place.intersects)
		or lair_place.intersects(place)
		or _is_covered(place, Vector2i(floori(x), y + 1))
	):
		return
	if texture != look.sconce:
		look.turns.take(texture, Vector2(x, y))
		hangings.append([texture, corner])
		_hung.append(place)
		_cast_light(texture, x, y + 1)
		return
	if not _is_near_torch(corner):
		var kinds := look.sconces.map(func(one: Array) -> Texture2D: return one[0])
		var turn := look.turns.order(kinds, Vector2(x, y))[0]
		look.turns.take(kinds[turn], Vector2(x, y))
		sconces[corner] = look.sconces[turn]
		torches.append(corner)
		_hung.append(place)


## Verdadeiro onde a face da parede fica atrás de algo alto. place é o lugar do que
## penderia nela, e front, a casa logo ao sul da parede, na frente do meio dele.
func _is_covered(place: Rect2, front: Vector2i) -> bool:
	if _map.is_fence(front):
		return true
	# Um portão de lado se inclina para as casas vizinhas.
	for aside: int in [-1, 0, 1]:
		if _map.is_locked(front + Vector2i(aside, 0)):
			return true
	for cell: Vector2i in _cells_before(place, front.y):
		# As labaredas ao norte da parede descem até ela e se juntariam às da tocha.
		for burning: Vector2i in [cell, cell + Vector2i.UP * 2]:
			if _map.block_at(burning) == ChapterMap.Block.FIRE_WALL:
				return true
	return _meets_tall(place, front.y)


## Verdadeiro onde um objeto alto da fileira y, a do pé da parede, taparia o que se pusesse
## nela.
func _meets_tall(place: Rect2, y: int) -> bool:
	for cell: Vector2i in _cells_before(place, y).filter(ground.has_tall):
		var thing := ChapterMap.pixels_of(Rect2i(cell, Vector2i.ONE))
		thing = thing.grow_individual(-TALL_SIDE, TileAtlas.TILE, -TALL_SIDE, 0.0)
		if thing.intersects(place):
			return true
	return false


## As casas da fileira y na frente de um lugar da parede.
static func _cells_before(place: Rect2, y: int) -> Array[Vector2i]:
	var from := ChapterMap.cell_of(place.position).x
	var to := ChapterMap.cell_of(place.end - Vector2.ONE).x
	return ChapterMap.cells_in(Rect2i(from, y, to - from + 1, 1))


## Verdadeiro onde há um encaixe do frisbee ou uma manivela, ou onde a ombreira de um portão
## taparia o que se pusesse ali.
func _meets_arch(place: Rect2) -> bool:
	return _arches.any(place.intersects) or _devices.any(place.intersects)


func _is_near_torch(corner: Vector2) -> bool:
	for other: Vector2 in torches:
		var apart := (other - corner).abs() / TileAtlas.TILE
		if maxf(apart.x, apart.y) < TORCH_GAP:
			return true
	return false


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
		if not _map.is_firm(cell) or _map.is_ledge(cell) or _map.height_level(cell) != level:
			return
	glows.append([light, corner, false])


## Põe uma coluna com o meio em x, medido em casas.
func _add_pier(x: float, y: int) -> void:
	var corner := ArtTexture.snap(Vector2(x - 0.5, y) * TileAtlas.TILE)
	var place := _place_of_pier(corner)
	if lair_place.has_point(place.get_center()) or _meets_arch(place) or _meets_tall(place, y + 1):
		return
	piers.append(corner)


static func _place_of_pier(corner: Vector2) -> Rect2:
	var place := Rect2(corner, Vector2.ONE * TileAtlas.TILE)
	return place.grow_individual(-PIER_SIDE, 0.0, -PIER_SIDE, 0.0)


## Verdadeiro na coluna atrás de uma peça grande, que toma o lugar dela: dali só sairiam as
## sobras.
func _is_replaced(corner: Vector2) -> bool:
	var middle := _place_of_pier(corner).get_center()
	return furniture.any(
		func(piece: Array) -> bool:
			return Rect2(piece[1], (piece[0] as Texture2D).get_size()).has_point(middle)
	)


## Prende luminárias nas paredes largas dos lados, longe das tochas da parede do norte. Na sala
## do chefe com janelas altas, elas tomam o meio de cada pedaço, e as luminárias ficam entre
## uma e outra.
func _light_sides(shape: WallShape, hosts: bool) -> void:
	var tile := TileAtlas.TILE
	for side: int in [1, -1]:
		# De pé, um trecho é uma coluna de casas. Trocando x por y, ele é uma linha.
		var walls: Array[Vector2i] = []
		for cell: Vector2i in ChapterMap.cells_in(
			Rect2i(_turned(area.position), _turned(area.size))
		):
			var wall := _turned(cell)
			if _map.is_wall(wall) and _map.is_inside(wall + Vector2i(side, 0)):
				if shape.width_of(wall, side) == TileAtlas.WIDE:
					walls.append(cell)
		var lamp := look.brackets[0 if side > 0 else 1]
		for run: Rect2i in ChapterMap.runs_of(walls):
			if run.size.x < SIDE_RUN:
				continue
			var foot := (run.position.y + maxi(side, 0)) * tile - side * SIDE_LIFT
			var count := maxi(1, roundi(run.size.x / SIDE_REACH))
			# Uma de cada lado do encaixe ou da manivela, que fica no meio.
			if _devices:
				count = maxi(count, 2)
			var part := run.size.x * tile / count
			var spots := range(count).map(func(i: int) -> float: return (i + 0.5) * part)
			if hosts and look.side_windows and _open_sides(run, side, spots):
				spots = range(1, count).map(func(i: int) -> float: return i * part)
			for spot: float in spots:
				var middle := Vector2(foot, run.position.x * tile + spot)
				var corner := middle - lamp.get_size() * Vector2(0.0 if side > 0 else 1.0, 0.5)
				if not (_is_near_torch(corner) or _meets_arch(Rect2(corner, lamp.get_size()))):
					brackets.append([lamp, ArtTexture.snap(corner)])


## Abre janelas altas numa parede do lado, se a luz de todas cai em piso livre e plano. Ela não
## chega ao tapete. run é o trecho de parede em pé, e spots, a altura de cada uma nele.
func _open_sides(run: Rect2i, side: int, spots: Array) -> bool:
	var foot := (run.position.y + maxi(side, 0)) * TileAtlas.TILE
	var window := look.side_windows[0 if side > 0 else 1]
	var size := look.side_light.get_size()
	var lights: Array[Rect2] = []
	for spot: float in spots:
		var y := run.position.x * TileAtlas.TILE + spot
		var x := foot + side * LIGHT_GAP - (0.0 if side > 0 else size.x)
		lights.append(Rect2(ArtTexture.snap(Vector2(x, y - SIDE_LIGHT_TOP)), size))
		if not _is_level(lights.back()):
			return false
	for light: Rect2 in lights:
		glows.append([look.side_light, light.position, side < 0])
		var middle := Vector2(foot - side * SIDE_PANE, light.position.y + SIDE_LIGHT_TOP)
		panes.append([window, ArtTexture.snap(middle - window.get_size() / 2.0)])
	return true


## Verdadeiro se um lugar, em pixels do mundo, é chão livre, plano e sem tapete nem poça, onde a
## luz pode cair.
func _is_level(place: Rect2) -> bool:
	var first := ChapterMap.cell_of(place.position)
	var last := ChapterMap.cell_of(place.end - Vector2.ONE)
	var level := _map.height_level(first)
	return ChapterMap.cells_in(Rect2i(first, last - first + Vector2i.ONE)).all(
		func(cell: Vector2i) -> bool:
			var is_free := _map.is_clear(cell) and _map.height_level(cell) == level
			return is_free and not (ground.has_rug(cell) or ground.has_puddle(cell))
	)


static func _turned(cell: Vector2i) -> Vector2i:
	return Vector2i(cell.y, cell.x)


## Verdadeiro na parede em que não há coluna, arco nem nada pendurado ou na frente.
func is_bare(place: Rect2) -> bool:
	var filled := _hung + _arches + _devices
	for corner: Vector2 in piers:
		filled.append(_place_of_pier(corner))
	return not filled.any(place.intersects)


# --- O meio da sala e a do chefe ------------------------------------------


## A sala do chefe leva a peça grande dele na parede do fundo, na direção da do chão: de
## pé ou, onde a parede dá para o vão, presa nela. A que não couber fica de fora.
func _host_boss() -> void:
	var y := area.position.y
	var middle := area.position.x + area.size.x / 2.0
	if ground.emblems:
		middle = ground.emblems[0].place.get_center().x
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


## A luz do teto: um raio que entra por uma claraboia ou, na mina, um lampião pendurado. Ela
## cai no meio escuro do salão, uma por sala. O sol das ruínas e o luar da pedra procuram antes
## a peça do centro. Na sala do chefe a luz só cai em cima da peça do chão, e onde o tema traz uma
## mancha maior para ela (DungeonTheme.lair_skylight), é essa.
func _light_from_above(hosts: bool) -> void:
	if not look.skylight and not look.ceiling_lamp:
		return
	var spot := NOWHERE
	var patch := look.lair_skylight if hosts and look.lair_skylight else look.skylight
	if look.lights_emblem or hosts and look.lair_skylight:
		spot = _spot_on_emblem(patch)
	if spot == NOWHERE and not hosts:
		spot = _dim_spot()
	if spot == NOWHERE:
		return
	overhead = spot * TileAtlas.TILE
	if look.wall_shaft:
		overhead_rise = _rise_to_wall(spot)
	if patch:
		glows.append([patch, ArtTexture.snap(overhead - patch.get_size() / 2.0), false])


## Do ponto em que a luz bate ao alto da primeira parede que os raios cruzam, em pixels do mundo,
## ou zero.
func _rise_to_wall(spot: Vector2) -> float:
	for up: int in range(1, BEAM_RISE + 1):
		var cell := Vector2i((spot - Vector2(BEAM_LEAN, 1.0) * up).floor())
		if is_face(cell):
			return (spot.y - cell.y) * TileAtlas.TILE - RoomPainter.FACE_TOP
	return 0.0


## O meio da primeira peça do chão em que a mancha de luz cai inteira no piso livre e plano.
func _spot_on_emblem(patch: Texture2D) -> Vector2:
	var size := patch.get_size()
	for one: RoomFloor.Emblem in ground.emblems:
		var middle := one.place.get_center()
		if _is_level(Rect2(middle * TileAtlas.TILE - size / 2.0, size)):
			return middle
	return NOWHERE


## O meio da peça do centro, se ela está longe das chamas, ou a quina entre quatro casas mais
## longe delas, com o chão vazio em volta. NOWHERE na sala em que nada fica a DIM casas de uma.
func _dim_spot() -> Vector2:
	var fires: Array[Vector2] = []
	for lamp: Vector2 in lamps():
		fires.append(lamp / TileAtlas.TILE)
	for one: RoomFloor.Emblem in ground.emblems:
		var middle := one.place.get_center()
		var dark := _from_fires(middle, fires, DIM) > DIM
		if (
			dark
			and ChapterMap.cells_in(_beam_at(middle)).all(_map.is_clear)
			and _hangs_free(middle)
		):
			return middle
	var best := NOWHERE
	var most := DIM
	# A menos de três casas da beirada, a luz encostaria na parede, e ali nada se mede.
	for cell: Vector2i in ChapterMap.cells_in(area.grow(-3)):
		var far := _from_fires(cell, fires, most)
		if far > most and _is_hall(_beam_at(cell)) and _hangs_free(cell):
			best = cell
			most = far
	return best


## Verdadeiro se a corrente do lampião, que sobe do ponto até o teto, só passa por cima de chão
## livre. Sobre um buraco, ela pareceria pregada na beira dele.
func _hangs_free(spot: Vector2) -> bool:
	if not look.ceiling_lamp:
		return true
	var rise := ceili((look.ceiling_lamp.get_size().y + MapView.LAMP_HEIGHT) / TileAtlas.TILE)
	var foot := Vector2i(spot.floor())
	for up: int in range(1, rise + 1):
		for side: int in [-1, 0]:
			if not _map.is_clear(foot + Vector2i(side, -up)):
				return false
	return true


## A distância de um ponto à chama mais perto, tudo em casas. Para de medir quando já é menor
## que least.
func _from_fires(spot: Vector2, fires: Array[Vector2], least: float) -> float:
	var near := 0.0 if fires.is_empty() else INF
	for fire: Vector2 in fires:
		near = minf(near, spot.distance_to(fire))
		if near <= least:
			break
	return near


## As casas que a luz do teto cobre em volta de um ponto.
static func _beam_at(spot: Vector2) -> Rect2i:
	return Rect2i(Vector2i(spot.floor()) - BEAM / 2, BEAM)


## Verdadeiro no chão livre, plano e vazio, sem parede por perto.
func _is_hall(beam: Rect2i) -> bool:
	if not ground.is_open(beam) or ChapterMap.cells_in(beam.grow(1)).any(_map.is_wall):
		return false
	return ground.emblems.all(
		func(one: RoomFloor.Emblem) -> bool: return not one.place.intersects(beam)
	)


func _holds_boss(cell: Vector2i) -> bool:
	if _map.goal:
		return _map.tile(cell) == _map.goal
	return MapLegend.BOSSES.has(_map.tile(cell))


## As passagens desta sala para a do chefe, de duas casas, pela casa do oeste de cada uma: o
## portão dele e, no alto da sala, o vão que dá na sala em que ele está.
func _ways_to_boss(shape: WallShape) -> Array[Vector2i]:
	var ways: Array[Vector2i] = []
	for cell: Vector2i in ChapterMap.cells_in(area):
		var is_way := _map.block_at(cell) == ChapterMap.Block.BOSS_DOOR
		if not is_way and cell.y == area.position.y and _map.is_firm(cell):
			is_way = ChapterMap.cells_in(shape.room_of(cell + Vector2i.UP)).any(_holds_boss)
		if is_way and not ways.any(func(way: Vector2i) -> bool: return absi(way.x - cell.x) <= 1):
			ways.append(cell)
	return ways


# --- As peças grandes -----------------------------------------------------


## Estantes, estátuas e máquinas na frente das colunas das paredes. Os dois lados da tela
## levam as mesmas: a guarda nas colunas mais perto do meio da parede do norte, e as outras
## nas demais, em lugares sorteados. Uma ao menos entra em toda tela em que couber, e o lugar
## que só tem um dos lados conta meio par.
func _furnish(screen: Rect2i) -> void:
	var middle := screen.position.x + screen.size.x / 2.0
	# Cada lugar é a distância até o meio e a linha da parede.
	var places: Array[Vector2] = []
	for y: int in range(screen.position.y, screen.end.y):
		for reach: float in _reaches(screen, y):
			places.append(Vector2(reach, y))
	if look.guard and places and int(places[0].y) == area.position.y:
		_stand_pair(look.guard, middle, places.pop_front())
	places.sort_custom(func(a: Vector2, b: Vector2) -> bool: return _lot(a) < _lot(b))
	var pieces := _standing.duplicate()
	var stood := 0
	for place: Vector2 in places:
		if stood >= 2 * look.pairs or (stood and _lot(place) >= FURNISHED):
			return
		for i: int in look.turns.order(pieces, Vector2(middle, place.y)):
			var pair := _stand_pair(pieces[i], middle, place)
			if pair:
				pieces.remove_at(i)
				stood += pair
				break


## A vez de um lugar no sorteio das peças grandes.
func _lot(place: Vector2) -> int:
	return CellLot.chance(Vector2i(area.position.x + int(place.x), int(place.y)), 5)


## Põe a peça dos dois lados do meio, onde couber, e devolve quantas entraram.
func _stand_pair(piece: Texture2D, middle: float, place: Vector2) -> int:
	var stood := 0
	for side: float in [-1.0, 1.0]:
		var x := _amid(middle + side * place.x, int(place.y))
		if _fits(piece, x, int(place.y), STAND) and (not stood or place.x >= PAIR_GAP):
			_stand(piece, x, int(place.y), STAND)
			stood += 1
	return stood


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
## jogo, e sem a ombreira de um arco por cima dela. A da sala do chefe é desenhada em volta do
## encaixe do frisbee, então ele não a impede.
func _fits(piece: Texture2D, x: float, y: int, foot: float) -> bool:
	var place := _place_of(piece, x, y, foot).grow_individual(AIR, 0.0, AIR, 0.0)
	var from := ChapterMap.cell_of(place.position).x
	var wall := Rect2i(from, y, ChapterMap.cell_of(place.end).x - from + 1, 1)
	for cell: Vector2i in ChapterMap.cells_in(wall):
		if not is_face(cell):
			return false
	var feet := Rect2i(wall.position + Vector2i.DOWN, wall.size)
	# Ao lado do que gira com o vento, a peça se passaria por parte dele.
	if not ground.is_open(feet) or ChapterMap.cells_in(feet.grow(1)).any(_has_wind):
		return false
	for one: Array in pillar_pieces:
		if place.intersects(place_of_pillar(one[0], one[1])):
			return false
	for one: Array in pedestals:
		if place.intersects(Pedestal.place_of(one[0])):
			return false
	var blocks := _arches if piece == look.lair else _arches + _devices
	return not (blocks + _hung).any(place.intersects)


## Verdadeiro na casa de um ventilador ou de um cata-vento.
func _has_wind(cell: Vector2i) -> bool:
	var entry: Array = MapLegend.MECHANISMS.get(_map.tile(cell), [&""])
	return entry[0] == &"fan" or entry[0] == &"pinwheel"


func _place_of(piece: Texture2D, x: float, y: int, foot: float) -> Rect2:
	var size := piece.get_size()
	var corner := Vector2(x, y + 1 + foot) * TileAtlas.TILE - Vector2(size.x / 2.0, size.y - BELOW)
	return Rect2(ArtTexture.snap(corner), size)


## Põe uma peça grande com o meio em x, medido em casas, e o pé a foot casas do
## pé da parede.
func _stand(piece: Texture2D, x: float, y: int, foot: float) -> void:
	var place := _place_of(piece, x, y, foot)
	look.turns.take(piece, Vector2(x, y))
	furniture.append([piece, place.position])
	var from := ChapterMap.cell_of(Vector2(place.position.x, (y + 1.5) * TileAtlas.TILE))
	var to := ChapterMap.cell_of(Vector2(place.end.x - 1.0, (y + 1.5) * TileAtlas.TILE))
	ground.take(ChapterMap.cells_in(Rect2i(from, to - from + Vector2i.ONE)))
