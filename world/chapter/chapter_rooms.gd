class_name ChapterRooms
extends RefCounted
## Salas de um capítulo: que tela pertence a que sala, a sala atual, as já
## visitadas, as já limpas e os atores de cada uma.
##
## O mapa é dividido em telas de 20 por 10 casas. Uma sala é uma tela, ou
## várias telas juntas (ROOMS nos dados do capítulo). Uma sala é um Rect2i em
## unidades de tela.
##
## Os atores só agem na sala em que o personagem está. Numa sala limpa, em
## que todos os inimigos foram derrotados, eles não voltam mais (pedido de
## Marcelo em 2026-11-11). Numa sala em que sobrou algum, todos voltam quando
## o personagem sai e entra de novo.

## Tamanho de uma tela, em casas.
const ROOM_TILES := Vector2i(20, 10)

## Sala atual. Começa fora do mapa, para a primeira sala contar como troca.
var current := Rect2i(-1000, -1000, 1, 1)
## Salas em que o personagem já esteve, para o minimapa.
var visited := {}
## Salas em que todos os inimigos foram derrotados.
var cleared := {}
## Atores de cada sala: inimigos, chefes e blocos pesados.
var actors := {}

## Sala maior de cada tela que faz parte de uma.
var _rects := {}


func _init(rooms: Array) -> void:
	for rect: Rect2i in rooms:
		for screen: Vector2i in ChapterMap.cells_in(rect):
			_rects[screen] = rect


## Quantas telas um mapa tem de cada lado.
static func screens_of(map: ChapterMap) -> Vector2i:
	return Vector2i((Vector2(map.width, map.height) / Vector2(ROOM_TILES)).ceil())


## Tela de uma casa do mapa.
static func screen_of(cell: Vector2i) -> Vector2i:
	return Vector2i((Vector2(cell) / Vector2(ROOM_TILES)).floor())


## As telas de um grupo de casas, também em casas.
static func screens_in(area: Rect2i) -> Array[Rect2i]:
	var screens: Array[Rect2i] = []
	for y: int in range(area.position.y, area.end.y, ROOM_TILES.y):
		for x: int in range(area.position.x, area.end.x, ROOM_TILES.x):
			screens.append(Rect2i(Vector2i(x, y), ROOM_TILES))
	return screens


## As casas de uma sala.
static func cells_of(room: Rect2i) -> Rect2i:
	return Rect2i(room.position * ROOM_TILES, room.size * ROOM_TILES)


## Sala de uma tela: a sala maior que a contém, ou a própria tela.
func room_at(screen: Vector2i) -> Rect2i:
	return _rects.get(screen, Rect2i(screen, Vector2i.ONE))


## Todas as salas de um mapa, cada uma uma vez.
func all_of(map: ChapterMap) -> Array[Rect2i]:
	var found: Array[Rect2i] = []
	for screen: Vector2i in ChapterMap.cells_in(Rect2i(Vector2i.ZERO, screens_of(map))):
		var room := room_at(screen)
		# Uma sala de várias telas conta na primeira delas.
		if room.position == screen:
			found.append(room)
	return found


## Sala de uma casa do mapa.
func of_cell(cell: Vector2i) -> Rect2i:
	return room_at(screen_of(cell))


## Sala de um ponto do mundo, em pixels.
func of_point(point: Vector2) -> Rect2i:
	return of_cell(Vector2i((point / float(ChapterMap.TILE)).floor()))


## Área da sala em pixels, com as paredes em volta.
func pixels(room: Rect2i) -> Rect2:
	return ChapterMap.pixels_of(cells_of(room))


## Área da sala sem as paredes em volta, em pixels.
func interior(room: Rect2i) -> Rect2:
	return pixels(room).grow(-float(ChapterMap.TILE))


## Registra um ator na sala da casa dele.
func register(actor: Node, cell: Vector2i) -> void:
	actors.get_or_add(of_cell(cell), []).append(actor)


## Liga ou desliga os atores de uma sala. Todo ator tem a função set_active.
## Numa sala limpa, os inimigos ficam desligados para sempre.
func activate(room: Rect2i, active: bool) -> void:
	var is_cleared := cleared.has(room)
	for actor: Node in actors.get(room, []):
		actor.call("set_active", active and not (is_cleared and actor is Enemy))


## Inimigos vivos de uma sala.
func enemies_alive(room: Rect2i) -> int:
	var alive := 0
	for actor: Node in actors.get(room, []):
		var enemy := actor as Enemy
		if enemy and not enemy.is_dead():
			alive += 1
	return alive


## Chefe vivo de uma sala, ou null.
func boss_alive(room: Rect2i) -> Boss:
	for actor: Node in actors.get(room, []):
		var boss := actor as Boss
		if boss and not boss.is_dead():
			return boss
	return null


## Desenho de cada inimigo e chefe que está à vista numa sala.
func foe_arts(room: Rect2i) -> Array[CreatureArt]:
	var arts: Array[CreatureArt] = []
	for actor: Node2D in actors.get(room, []):
		var foe := actor as Creature
		if foe and foe.visible and foe.art.visible:
			arts.append(foe.art)
	return arts


## Lugar no mundo de cada um deles, na sala atual.
func foe_areas() -> Array[Rect2]:
	var areas: Array[Rect2] = []
	for art: CreatureArt in foe_arts(current):
		areas.append(art.painted_area())
	return areas


## Lugar no mundo do chefe da sala atual, ou vazio sem chefe à vista.
func boss_area() -> Rect2:
	for actor: Node in actors.get(current, []):
		if actor is Boss and (actor as Boss).visible:
			return (actor as Boss).art.painted_area()
	return Rect2()


## Sala em que um ator foi registrado, mesmo que ele esteja fora dela agora.
func home_of(actor: Node) -> Rect2i:
	for room: Rect2i in actors:
		if actor in actors[room]:
			return room
	return current


## Marca uma sala como limpa, se nenhum inimigo dela sobrou. Devolve se ficou.
func mark_cleared(room: Rect2i) -> bool:
	if enemies_alive(room) > 0:
		return false
	cleared[room] = true
	return true


## Traz de volta os inimigos de uma sala trancada que ficaram do lado de fora das
## portas dela.
func call_back_strays(room: Rect2i) -> void:
	var inside := interior(room)
	for actor: Node in actors.get(room, []):
		var enemy := actor as Enemy
		if enemy and not enemy.is_dead() and not inside.has_point(enemy.global_position):
			enemy.call_back()
