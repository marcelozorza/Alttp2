class_name ChapterRooms
extends RefCounted
## Salas de um capítulo: que casa pertence a que sala, a sala atual, as já
## visitadas, as já limpas e os atores de cada uma.
##
## Uma sala é um Rect2i em casas, com as paredes dela. As que estão em ROOMS, nos
## dados do capítulo, têm o tamanho e o lugar que quiserem, de uma tela de 20 por
## 10 casas para cima (2026-12-24). O resto do mapa se divide em salas de uma tela.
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

## Sala de cada casa das que estão nos dados.
var _room_of: Dictionary[Vector2i, Rect2i] = {}


func _init(rooms: Array) -> void:
	for room: Rect2i in rooms:
		for cell: Vector2i in ChapterMap.cells_in(room):
			_room_of[cell] = room


## Uma sala repartida em pedaços iguais, do tamanho de uma tela ou pouco mais, para
## quem enfeita. A menor que duas telas fica inteira.
static func screens_in(room: Rect2i) -> Array[Rect2i]:
	return split(room, ROOM_TILES)


## Uma área repartida em pedaços iguais, de tantas casas ou pouco mais.
static func split(area: Rect2i, tiles: Vector2i) -> Array[Rect2i]:
	var pieces: Array[Rect2i] = []
	var count := (area.size / tiles).max(Vector2i.ONE)
	for at: Vector2i in ChapterMap.cells_in(Rect2i(Vector2i.ZERO, count)):
		var from := area.size * at / count
		pieces.append(Rect2i(area.position + from, area.size * (at + Vector2i.ONE) / count - from))
	return pieces


## Todas as salas de um mapa, cada uma uma vez, na ordem de leitura do canto delas.
func all_of(map: ChapterMap) -> Array[Rect2i]:
	var found := {}
	for cell: Vector2i in map.cells:
		# O espaço em volta das salas não é de nenhuma.
		if map.tile(cell) != " ":
			found[of_cell(cell)] = true
	var rooms: Array[Rect2i] = []
	rooms.assign(found.keys())
	return rooms


## Sala de uma casa do mapa.
func of_cell(cell: Vector2i) -> Rect2i:
	if _room_of.has(cell):
		return _room_of[cell]
	var screen := Vector2i((Vector2(cell) / Vector2(ROOM_TILES)).floor())
	return Rect2i(screen * ROOM_TILES, ROOM_TILES)


## Sala de um ponto do mundo, em pixels.
func of_point(point: Vector2) -> Rect2i:
	return of_cell(ChapterMap.cell_of(point))


## A casa do andar de baixo a que cada casa de buraco que leva a ele leva. drops é o DROPS
## dos dados: o que somar à casa, pelo canto da sala.
func drop_landings(map: ChapterMap, drops: Dictionary) -> Dictionary[Vector2i, Vector2i]:
	var landings: Dictionary[Vector2i, Vector2i] = {}
	for cell: Vector2i in map.find_all(MapLegend.DROP):
		landings[cell] = cell + drops.get(of_cell(cell).position, Vector2i.ZERO)
	return landings


## Os vãos nas paredes de uma sala, um por entrada, menos os que já têm um bloqueio.
func doorways(map: ChapterMap, room: Rect2i) -> Array[Rect2i]:
	var inside := room.grow(-1)
	var gaps := ChapterMap.cells_in(room).filter(
		func(cell: Vector2i) -> bool: return map.is_plain(cell) and not inside.has_point(cell)
	)
	var found: Array[Rect2i] = []
	while gaps:
		var doorway := Rect2i(gaps[0], Vector2i.ONE)
		for cell: Vector2i in ChapterMap.spread(
			gaps[0], func(at: Vector2i) -> bool: return at in gaps
		):
			doorway = doorway.merge(Rect2i(cell, Vector2i.ONE))
			gaps.erase(cell)
		found.append(doorway)
	return found


## Área da sala em pixels, com as paredes em volta.
func pixels(room: Rect2i) -> Rect2:
	return ChapterMap.pixels_of(room)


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


## Se há na sala um inimigo ou um chefe vivo.
func has_foes(room: Rect2i) -> bool:
	return enemies_alive(room) > 0 or boss_alive(room) != null


## Tira do jogo o miniboss de cada sala limpa, numa dungeon que volta como estava.
func dismiss_minibosses() -> void:
	for room: Rect2i in cleared:
		var boss := boss_alive(room)
		if boss:
			actors[room].erase(boss)
			boss.queue_free()


## Marca uma sala como limpa, se nenhum inimigo dela sobrou. Devolve se ficou.
func mark_cleared(room: Rect2i) -> bool:
	if has_foes(room):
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
