class_name MineTrack
extends RefCounted
## Os trilhos pelo chão da mina: as peças que desenham a rede de caminhos de uma sala
## (FloorPath). Onde a rede dobra, a via faz a curva, e o ramo que chega a uma reta entra nela
## por uma chave. Duas dobras perto uma da outra, para lados contrários, viram um desvio em
## S. No tablado do meio da sala a via entra pelas pontas das tábuas, e a que não leva a lugar
## nenhum acaba quebrada. É só desenho, sem colisão. O canal do bloco pesado é o RailView.

## As peças na folha (tools/pixel/track.py), em casas: as retas, em pé na primeira linha e
## deitadas na segunda, o cruzamento e as pontas, quatro quebradas e quatro que entram no
## tablado, pelo lado de onde a via vem.
const STRAIGHTS := 4
const CROSSING := Rect2(4, 0, 2, 2)
const ENDS_ROW := 2
const DOCKS := 4
## Onde começam as curvas de uma casa de raio e as de duas, quatro de lado a lado pelas vias
## que ligam. Embaixo delas, as chaves da via deitada e depois as da via em pé. O desenho
## passa meia casa do meio das vias.
const CURVES: Array[Vector2] = [Vector2(10, 0), Vector2(0, 3)]
const TURNS: Array[Vector2i] = [Vector2i(1, -1), Vector2i(1, 1), Vector2i(-1, 1), Vector2i(-1, -1)]
## Onde começam os desvios de uma, de duas e de três casas para o lado, aos pares: o que
## desce para a direita e o que sobe. Todos andam SWAY casas, metade antes do meio.
const LEVEL_SWAYS: Array[Vector2] = [Vector2(10, 4.5), Vector2(10, 6.5), Vector2(10, 9.5)]
const UPRIGHT_SWAYS: Array[Vector2] = [Vector2(0, 10.5), Vector2(4, 10.5), Vector2(10, 13.5)]
const SWAY := 4

## [pedaço da folha, canto no mundo], os dois em pixels do mundo.
var pieces: Array[Array] = []

var _path: FloorPath
## Os passos da rede que ainda não têm desenho, pelo vértice de cima ou da esquerda.
var _bare: Dictionary[Vector3i, bool] = {}


func _init(path: FloorPath) -> void:
	_path = path
	var bends: Array[Vector2i] = []
	for vertex: Vector2i in path.links:
		for way: int in [FloorPath.Way.RIGHT, FloorPath.Way.DOWN]:
			if _goes(vertex, way):
				_bare[Vector3i(vertex.x, vertex.y, way)] = true
		if FloorPath.bends(path.links[vertex]):
			bends.append(vertex)
	for vertex: Vector2i in bends:
		_lay_sway(vertex)
	for vertex: Vector2i in bends:
		_lay_bend(vertex)
	for step: Vector3i in _bare:
		_lay_straight(Vector2i(step.x, step.y), step.z)
	for vertex: Vector2i in path.docks:
		_add_step(Vector2(DOCKS + (path.docks[vertex] ^ 2), ENDS_ROW), vertex, path.docks[vertex])


## Verdadeiro se a rede segue de um vértice num sentido.
func _goes(vertex: Vector2i, way: int) -> bool:
	return _path.links.get(vertex, 0) >> way & 1


## O passo que sai de um vértice num sentido, como está em _bare.
static func _step(vertex: Vector2i, way: int) -> Vector3i:
	if way == FloorPath.Way.UP or way == FloorPath.Way.LEFT:
		vertex += FloorPath.WAYS[way]
		way ^= 2
	return Vector3i(vertex.x, vertex.y, way)


## Quantos passos sem desenho uma peça pode tomar a partir de uma dobra. Até a dobra
## seguinte, cada uma fica com a metade, e a ponta quebrada guarda o último.
func _room(vertex: Vector2i, way: int) -> int:
	var steps := 0
	while _bare.has(_step(vertex, way)):
		steps += 1
		vertex += FloorPath.WAYS[way]
		if FloorPath.bends(_path.links[vertex]):
			return maxi(steps / 2, 1)
	return steps - int(_path.breaks.has(vertex))


func _use(vertex: Vector2i, way: int, steps: int) -> void:
	for i: int in steps:
		_bare.erase(_step(vertex, way))
		vertex += FloorPath.WAYS[way]


## Duas dobras seguidas para lados contrários, a três casas uma da outra ou menos, com espaço
## antes e depois.
func _lay_sway(vertex: Vector2i) -> void:
	var ways := _ways_of(vertex)
	if ways.size() != 2:
		return
	for i: int in 2:
		var out: int = ways[i]
		var across: int = ways[1 - i]
		var other := vertex
		var aside := 0
		while aside < LEVEL_SWAYS.size() and _bare.has(_step(other, across)):
			other += FloorPath.WAYS[across]
			aside += 1
			if FloorPath.bends(_path.links[other]):
				break
		var back := out ^ 2
		if _path.links[other] != (1 << (across ^ 2) | 1 << back):
			continue
		if aside > 1 and mini(_room(vertex, out), _room(other, back)) < SWAY / 2:
			continue
		_use(vertex, across, aside)
		_use(vertex, out, SWAY / 2)
		_use(other, back, SWAY / 2)
		var from := vertex + FloorPath.WAYS[out] * SWAY / 2
		var to := other + FloorPath.WAYS[back] * SWAY / 2
		var is_level := out % 2 == 1
		var rises := int(signi(to.x - from.x) != signi(to.y - from.y))
		var size := Vector2(SWAY, aside + 1) if is_level else Vector2(aside + 1, SWAY)
		var sheet := LEVEL_SWAYS[aside - 1] if is_level else UPRIGHT_SWAYS[aside - 1]
		var corner := Vector2(from.min(to)) - (Vector2(0, 0.5) if is_level else Vector2(0.5, 0))
		_add(Rect2(sheet + Vector2(size.x * rises, 0), size), corner)
		return


## A curva, a chave ou o cruzamento de um vértice.
func _lay_bend(vertex: Vector2i) -> void:
	var ways := _ways_of(vertex).filter(
		func(way: int) -> bool: return _bare.has(_step(vertex, way))
	)
	if ways.size() == 4:
		for way: int in ways:
			_use(vertex, way, 1)
		_add(CROSSING, Vector2(vertex) - Vector2.ONE)
		return
	if ways.size() < 2 or ways[0] ^ ways[1] == 2 and ways.size() == 2:
		return
	# Na chave, o ramo é a via sem outra em frente, e ele entra na reta pelo lado mais folgado.
	var row := 0
	if ways.size() == 3:
		var branch: int = ways.filter(func(way: int) -> bool: return not ways.has(way ^ 2))[0]
		ways.erase(branch)
		var side: int = ways[0] if _room(vertex, ways[0]) > _room(vertex, ways[1]) else ways[1]
		ways = [side, branch]
		row = 1 if side % 2 == 1 else 2
	var radius := mini(mini(_room(vertex, ways[0]), _room(vertex, ways[1])), CURVES.size())
	_use(vertex, ways[0], radius)
	_use(vertex, ways[1], radius)
	var turn := FloorPath.WAYS[ways[0]] + FloorPath.WAYS[ways[1]]
	var side_size := radius + 0.5
	var from := CURVES[radius - 1] + Vector2(TURNS.find(turn), row) * side_size
	var corner := Vector2(vertex) - Vector2(0.5, 0.5) + Vector2(turn.mini(0)) * (radius - 0.5)
	_add(Rect2(from, Vector2(side_size, side_size)), corner)


func _ways_of(vertex: Vector2i) -> Array:
	return range(FloorPath.WAYS.size()).filter(func(way: int) -> bool: return _goes(vertex, way))


func _lay_straight(vertex: Vector2i, way: int) -> void:
	var from := Vector2(CellLot.pick(vertex, 11, STRAIGHTS), way % 2)
	for end: Vector2i in [vertex, vertex + FloorPath.WAYS[way]]:
		if _path.breaks.has(end):
			from = Vector2(_ways_of(end)[0], ENDS_ROW)
	_add_step(from, vertex, way)


## Põe uma peça de uma casa em cima do passo que sai de um vértice.
func _add_step(from: Vector2, vertex: Vector2i, way: int) -> void:
	var corner := Vector2(vertex) + FloorPath.WAYS[way] / 2.0 - Vector2(0.5, 0.5)
	_add(Rect2(from, Vector2.ONE), corner)


func _add(piece: Rect2, corner: Vector2) -> void:
	var tile := TileAtlas.TILE
	pieces.append([Rect2(piece.position * tile, piece.size * tile), corner * tile])
