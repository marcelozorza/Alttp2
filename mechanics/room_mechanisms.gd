class_name RoomMechanisms
extends RefCounted
## Mecanismos de sala. Cada sala junta os objetos e as portas de mecanismo
## dela (mechanics/mech_door.gd), e este arquivo decide quando cada porta
## abre:
##
## - Arena: as portas vermelhas fecham quando o personagem entra numa sala
##   com inimigos vivos ou com levas por vir e passa das portas. Com levas
##   (WAVES nos dados do capítulo), cada leva nasce nos marcadores da sala
##   quando a anterior acaba, e as portas só abrem depois da última. O inimigo
##   que ficou do lado de fora delas volta para dentro, e o personagem que
##   foi parar lá as encontra abertas de novo. A sala de um chefe se tranca do mesmo jeito,
##   até ele cair.
## - Guizo: cada golpe troca o estado da sala, ou o da dungeon inteira quando os
##   dados dela pedem (ONE_CRYSTAL). As barreiras azuis abrem num estado e as laranja no
##   outro.
## - Tochas: cada tocha apaga sozinha depois de alguns segundos. Com todas
##   acesas ao mesmo tempo, as portas amarelas abrem de vez.
## - Placa de pressão: as portas verdes ficam abertas por alguns segundos
##   depois de a placa ser pisada, e é preciso correr para passar.
## - Guizo de uma vez só: a espada ou o frisbee o tocam. Com todos os da sala
##   tocados, as portas roxas abrem de vez.
## - Cata-vento: o sopro da ventarola o trava. Com todos os cata-ventos da
##   sala travados, as portas do cata-vento abrem de vez.
##
## A tocha, o guizo de uma vez só e o cata-vento seguem a mesma regra e têm a mesma
## classe mãe, RoomTrigger. Sem objetos registrados, nada age.
##
## Do objeto acionado, ou do último inimigo da arena, sai um fio de centelhas até cada porta
## que ele moveu (mechanics/spark_thread.gd). A que abre fora da tela a câmera mostra
## (world/chapter/door_reveal.gd), e a vinheta só toca quando algo abriu. A que pede vários
## guizos roxos ou cata-ventos acende uma lâmpada a cada um, e a câmera vai mostrar cada uma.

## Casas da borda da sala em que o personagem ainda não passou das portas.
const ENTRY_TILES := 2
## A "sala" dos guizos e das barreiras quando valem para a dungeon inteira.
const EVERYWHERE := Rect2i()

## O golpe num guizo troca as barreiras de todas as salas. Vale para o que se
## registra depois.
var one_crystal := false
## Mostra a porta que abre fora da tela.
var reveal: DoorReveal

var _rooms: ChapterRooms
## Cria um inimigo de leva: recebe o caractere, a posição e a sala.
var _spawn: Callable
## Portas e o que as abre de vez, por sala e tipo de porta: [sala, tipo] ->
## [MechDoor] e [sala, tipo] -> [RoomTrigger].
var _doors := {}
var _triggers := {}
var _bells := {}
var _plates := {}
## Estado do guizo de cada sala em que ele já foi golpeado.
var _bell_on := {}
## Marcadores de nascimento e levas de cada sala, e a próxima leva.
var _spawn_points := {}
var _waves := {}
var _next_wave := {}
## A sala atual vai trancar quando o personagem passar das portas.
var _pending := false
## Arena trancada, com o personagem dentro. Vazia sem nenhuma.
var _locked := Rect2i()


func _init(rooms: ChapterRooms, waves: Dictionary, spawn: Callable) -> void:
	_rooms = rooms
	_spawn = spawn
	for corner: Vector2i in waves:
		_waves[rooms.of_cell(corner)] = waves[corner]


func add_door(door: MechDoor, room: Rect2i) -> void:
	_doors.get_or_add([_scope(room, door.kind), door.kind], []).append(door)
	_count_asks(room, door.kind)
	# Começam abertas a porta de combate e a barreira laranja.
	if door.kind == ChapterMap.Block.SHUTTER or door.kind == ChapterMap.Block.BARRIER_ALT:
		door.set_open(true, true)


## As portas de um tipo que abrem junto com as da sala.
func doors_of(room: Rect2i, kind: ChapterMap.Block) -> Array:
	return _doors.get([_scope(room, kind), kind], [])


## Se o guizo da sala, ou o da dungeon inteira, está laranja, com as barreiras laranja de pé.
func is_orange(room: Rect2i) -> bool:
	return _bell_on.get(EVERYWHERE if one_crystal else room, false)


func add_bell(bell: JingleBell, room: Rect2i) -> void:
	var scope := EVERYWHERE if one_crystal else room
	_bells.get_or_add(scope, []).append(bell)
	bell.struck.connect(_on_bell_struck.bind(bell, scope))


## A tocha, o guizo de uma vez só ou o cata-vento de uma sala, e o tipo das portas que abre.
func add_trigger(trigger: RoomTrigger, kind: ChapterMap.Block, room: Rect2i) -> void:
	_triggers.get_or_add([room, kind], []).append(trigger)
	trigger.changed.connect(_on_trigger_changed.bind(trigger, room, kind))
	_count_asks(room, kind)


func add_plate(plate: TimedPlate, room: Rect2i) -> void:
	_plates.get_or_add(room, []).append(plate)
	plate.changed.connect(_on_plate_changed.bind(plate, room))
	plate.ticked.connect(_on_plate_ticked.bind(room))


func add_spawn_point(point: Vector2, room: Rect2i) -> void:
	_spawn_points.get_or_add(room, []).append(point)


## O personagem entrou na sala: se há o que matar, ela tranca assim que ele
## passar das portas (tick). A que ele não tem como vencer, com winnable falso, fica aberta.
func room_entered(room: Rect2i, winnable := true) -> void:
	var locks := winnable and _doors.has([room, ChapterMap.Block.SHUTTER])
	_pending = locks and _has_foes(room) and not _rooms.cleared.has(room)


## A cada tick, com a posição do personagem.
func tick(player_position: Vector2) -> void:
	if _locked.has_area():
		if _rooms.interior(_locked).has_point(player_position):
			_rooms.call_back_strays(_locked)
			return
		_let_back_in()
	var room := _rooms.current
	var inner := _rooms.pixels(room).grow(-float(ENTRY_TILES * ChapterMap.TILE))
	if not _pending or not inner.has_point(player_position):
		return
	_pending = false
	# A sala pode ter ficado limpa antes de ele passar das portas, com os
	# inimigos derrotados de longe: aí ela não tranca mais.
	if not _has_foes(room):
		return
	_locked = room
	_set_open(room, ChapterMap.Block.SHUTTER, false)
	if _rooms.enemies_alive(room) == 0:
		_spawn_wave(room)


## Um inimigo da sala morreu. Sem nenhum vivo e com levas por vir, nasce a
## próxima, antes de a sala ser dada como limpa.
func enemy_died(room: Rect2i) -> void:
	if _rooms.enemies_alive(room) == 0 and _waves_left(room) > 0:
		_spawn_wave(room)


## A sala ficou limpa: as portas de combate abrem. at é onde caiu o último inimigo.
func room_cleared(room: Rect2i, at: Vector2) -> void:
	var was_locked := room == _locked
	if was_locked:
		_locked = Rect2i()
	_open(room, ChapterMap.Block.SHUTTER, PackedVector2Array([at]), was_locked)


## As portas vermelhas da sala abrem, sem vinheta.
func unlock(room: Rect2i) -> void:
	if room == _locked:
		_locked = Rect2i()
	_set_open(room, ChapterMap.Block.SHUTTER, true)


## O que ficou resolvido, para o estado guardado da dungeon: o lugar de cada
## tocha, guizo roxo e cata-vento ligado de vez e o estado do guizo de cada sala.
func solved() -> Dictionary:
	var held := {}
	for triggers: Array in _triggers.values():
		for trigger: RoomTrigger in triggers:
			if trigger.held:
				held[trigger.position] = true
	return {"held": held, "crystals": _bell_on.duplicate()}


## Repõe, sem som, o que ficou resolvido (ver solved).
func restore(state: Dictionary) -> void:
	_hold_at(state["held"].keys())
	for key: Array in _triggers:
		_count_lit(key[0], key[1], true)
		if _triggers[key].all(func(trigger: RoomTrigger) -> bool: return trigger.held):
			_set_open(key[0], key[1], true, true)
	for room: Rect2i in state["crystals"]:
		_set_bells(room, state["crystals"][room])


## Liga de vez o que estava ligado em cada lugar guardado. Num mapa de antes que ainda vale, um
## deles pode ter mudado de casa (o guizo da VII, em 2027-01-01): liga o mais perto dos que sobram
## na mesma sala, para a porta que ele abriu não aparecer fechada.
func _hold_at(places: Array) -> void:
	var left: Array = []
	for triggers: Array in _triggers.values():
		left.append_array(triggers)
	var moved: Array = []
	for place: Vector2 in places:
		var at := left.find_custom(
			func(trigger: RoomTrigger) -> bool: return trigger.position == place
		)
		if at < 0:
			moved.append(place)
		else:
			(left.pop_at(at) as RoomTrigger).hold()
	for place: Vector2 in moved:
		var near := left.filter(
			func(trigger: RoomTrigger) -> bool:
				return _rooms.of_point(trigger.position) == _rooms.of_point(place)
		)
		near.sort_custom(
			func(a: RoomTrigger, b: RoomTrigger) -> bool:
				var gap := a.position.distance_squared_to(place)
				return gap < b.position.distance_squared_to(place)
		)
		if near:
			left.erase(near[0])
			(near[0] as RoomTrigger).hold()


## O personagem está do lado de fora da arena trancada: entrou pulando, caiu num
## buraco e voltou ao último chão em que pisou. As portas abrem, e ela tranca
## quando ele entrar de novo.
func _let_back_in() -> void:
	_pending = _pending or _locked == _rooms.current
	unlock(_locked)


## Se há inimigo ou chefe vivo na sala, ou leva por vir.
func _has_foes(room: Rect2i) -> bool:
	return _rooms.has_foes(room) or _waves_left(room) > 0


func _waves_left(room: Rect2i) -> int:
	var waves: Array = _waves.get(room, [])
	return waves.size() - int(_next_wave.get(room, 0))


## Cria os inimigos da próxima leva, um por marcador, em ordem.
func _spawn_wave(room: Rect2i) -> void:
	var waves: Array = _waves.get(room, [])
	var index: int = _next_wave.get(room, 0)
	var points: Array = _spawn_points.get(room, [])
	if index >= waves.size() or points.is_empty():
		return
	_next_wave[room] = index + 1
	var wave: String = waves[index]
	for i: int in wave.length():
		_spawn.call(wave[i], points[i % points.size()], room)
	Sfx.play(&"ambush")


func _on_bell_struck(bell: JingleBell, room: Rect2i) -> void:
	_set_bells(room, not _bell_on.get(room, false), bell)


## Põe a sala num dos dois estados do guizo. Sem um guizo golpeado, em silêncio.
func _set_bells(room: Rect2i, on: bool, struck: JingleBell = null) -> void:
	_bell_on[room] = on
	for bell: JingleBell in _bells.get(room, []):
		bell.turn(on, not struck)
	var opens := ChapterMap.Block.BARRIER if on else ChapterMap.Block.BARRIER_ALT
	var closes := ChapterMap.Block.BARRIER_ALT if on else ChapterMap.Block.BARRIER
	if not struck:
		_set_open(room, opens, true, true)
		_set_open(room, closes, false, true)
		return
	var causes := PackedVector2Array([struck.heart()])
	_open(room, opens, causes, false, doors_of(room, closes).filter(_is_near))
	_set_open(room, closes, false, false, causes)


## Com todos ligados ao mesmo tempo, as portas abrem e nenhum desliga mais. Antes do último, o
## guizo roxo e o cata-vento acendem a lâmpada deles nas portas.
func _on_trigger_changed(changed: RoomTrigger, room: Rect2i, kind: ChapterMap.Block) -> void:
	var triggers: Array = _triggers[[room, kind]]
	_count_lit(room, kind)
	if triggers.all(func(trigger: RoomTrigger) -> bool: return trigger.is_on()):
		var causes := PackedVector2Array()
		for trigger: RoomTrigger in triggers:
			trigger.hold()
			causes.append(trigger.heart())
		_open(room, kind, causes, true)
	elif kind in MechDoor.COUNTED:
		reveal.count(doors_of(room, kind).filter(_is_near), changed.heart())


## Diz às portas que contam o que as abre quantos são.
func _count_asks(room: Rect2i, kind: ChapterMap.Block) -> void:
	if kind in MechDoor.COUNTED:
		for door: MechDoor in doors_of(room, kind):
			door.ask_for(_triggers.get([room, kind], []))


## Diz a elas quantos já estão ligados.
func _count_lit(room: Rect2i, kind: ChapterMap.Block, silently := false) -> void:
	if kind in MechDoor.COUNTED:
		var lit: Array = _triggers[[room, kind]].filter(
			func(trigger: RoomTrigger) -> bool: return trigger.is_on()
		)
		for door: MechDoor in doors_of(room, kind):
			door.light(lit.size(), silently)


## A porta que fecha porque o tempo acabou não foi movida por ninguém, e por isso não tem fio.
func _on_plate_changed(active: bool, plate: TimedPlate, room: Rect2i) -> void:
	var any_active := false
	for other: TimedPlate in _plates[room]:
		any_active = any_active or other.active
	if active:
		_open(room, ChapterMap.Block.TIMED_GATE, PackedVector2Array([plate.global_position]))
	elif not any_active:
		_set_open(room, ChapterMap.Block.TIMED_GATE, false)


## As portas avisam que vão fechar pela placa em que sobra mais tempo.
func _on_plate_ticked(left: int, room: Rect2i) -> void:
	if _plates[room].any(func(plate: TimedPlate) -> bool: return plate.left() > left):
		return
	for door: MechDoor in doors_of(room, ChapterMap.Block.TIMED_GATE):
		door.warn(left <= TimedPlate.LAST_MARKS)


## Abre à vista de quem joga (world/chapter/door_reveal.gd), com a vinheta quando jingle. closing
## são as que fecham junto. As de longe, de um guizo que vale para a dungeon inteira, só abrem.
func _open(
	room: Rect2i,
	kind: ChapterMap.Block,
	causes: PackedVector2Array,
	jingle := false,
	closing: Array = []
) -> void:
	var doors := doors_of(room, kind)
	reveal.open(doors.filter(_is_near), causes, jingle, closing)
	for door: MechDoor in doors:
		door.set_open(true)


## causes são os lugares do que moveu as portas.
func _set_open(
	room: Rect2i,
	kind: ChapterMap.Block,
	open: bool,
	silently := false,
	causes := PackedVector2Array()
) -> void:
	for door: MechDoor in doors_of(room, kind):
		door.set_open(open, silently, causes if _is_near(door) else PackedVector2Array())


## A porta da sala em curso, ou a de uma vizinha que aparece na tela. O guizo que vale para a
## dungeon inteira move muitas outras, e um fio até elas só confundiria.
func _is_near(door: MechDoor) -> bool:
	var area := Rect2(door.global_position, door.size)
	if _rooms.of_point(area.get_center()) == _rooms.current:
		return true
	return Stage.view_of(door).intersects(area)


## A sala por que uma porta responde: a dela, ou todas, a barreira de um guizo que
## vale para a dungeon inteira.
func _scope(room: Rect2i, kind: ChapterMap.Block) -> Rect2i:
	var barrier := kind in [ChapterMap.Block.BARRIER, ChapterMap.Block.BARRIER_ALT]
	return EVERYWHERE if one_crystal and barrier else room
