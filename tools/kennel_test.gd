extends PlayTest
## Teste do canil abandonado (world/kennel/kennel_data.gd) e da pantera
## (enemies/panther.gd), rodado pelo Godot sem tela, junto com o teste de
## fumaça (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/kennel_test.tscn
##
## Abre o canil e confere as jaulas da rua: a cerca fechada prende os inimigos mesmo com o
## Giorgino à vista, a aberta solta, e a que fecha com alguém embaixo espera ele sair.
## Depois, sem inimigos, dá o frisbee ao Giorgino e resolve, pelos botões, o que pede o frisbee:
## o guizo da casa do frisbee, o da rua do meio, que tem uma janela para a rua e outra para
## dentro da jaula (o gradil da beira do buraco segura a chama, a espada e o pulo), o do nicho
## do poço e o das três janelas da torre. Cada golpe troca as cercas da dungeon inteira. Na sala
## das tochas, cada pira fica atrás de uma cerca, uma azul e uma laranja, e só o frisbee
## alcança o guizo que as troca. Por fim, confere a pantera: eriçada,
## nada a fere, nem o frisbee, e ela aponta os encaixes das paredes. O frisbee entra em cada um
## dos três, fica preso, e só então a espada fere, com ela ainda avisando e investindo. O encaixe
## usado fica fechado até os três terem sido usados, o frisbee sempre volta, e parado em nenhum
## canto o Giorgino escapa dela. Cada conferência imprime uma linha, e a última diz quantas
## falharam. Não muda nada no projeto.

const KENNEL := "res://world/kennel/kennel_data.gd"
## Botão em que o teste põe o frisbee. A chama fica no Y, como num jogo novo.
const BONE_BUTTON := &"item_a"
const FIRE_BUTTON := &"item_y"
const SPRING_BUTTON := &"item_x"
const FLIGHT_LIMIT := 240
## Ticks até uma bomba deixada no chão explodir.
const BLAST_WAIT := 200
## Primeira casa de cada sala (ROOMS, nos dados).
const STREET_SOUTH := Vector2i(28, 42)
const STREET_MIDDLE := Vector2i(28, 26)
const STREET_NORTH := Vector2i(28, 10)
## Ticks para a matilha dar a volta pela escadaria.
const WAY_DOWN := 600
const BONE_HOUSE := Vector2i(48, 30)
const WELL := Vector2i(4, 20)
const TORCHES := Vector2i(0, 6)
const TOWER := Vector2i(48, 3)
const DEN := Vector2i(28, 0)
## O botão de cada direção, na ordem de MOVES.
const MOVES_TOWARD := {Vector2.LEFT: 0, Vector2.RIGHT: 1, Vector2.UP: 2, Vector2.DOWN: 3}


func _run() -> void:
	await _open_chapter(ChapterData.from_source(load(KENNEL) as Script, 4))
	_expect("o canil abre", _player != null)
	_expect("o Giorgino chega sem o frisbee", not _player.has_tool(Item.Id.BOOMERANG))
	_player.invulnerable = true
	await _check_cages()
	_player.give_item(Item.Id.BOOMERANG)
	Loadout.assign(FIRE_BUTTON, Item.Id.FIRE)
	Loadout.assign(BONE_BUTTON, Item.Id.BOOMERANG)
	_remove_enemies()
	await _check_fence_foot()
	await _check_door_bell()
	await _check_street()
	await _check_well()
	await _check_torches()
	await _check_tower()
	await _check_boss()
	await _finish_checks("CANIL")


## Joga o frisbee pelo botão e espera ele voltar à mão.
func _throw() -> void:
	await _hold(BONE_BUTTON, 2)
	for _i: int in FLIGHT_LIMIT:
		if _bone() == null:
			return
		await get_tree().physics_frame


## Solta a chama pelo botão e espera a bola sumir.
func _fire() -> void:
	await _hold(FIRE_BUTTON, 2)
	await _frames(45)


## Se as portas de um tipo, na sala que começa numa casa, estão abertas ou fechadas.
func _doors(corner: Vector2i, kind: ChapterMap.Block, open := true) -> bool:
	return _doors_are(_room_of(corner), kind, open)


## Se as cercas estão no estado do guizo: a azul e a laranja nunca ficam iguais.
func _fences(corner: Vector2i, blue_open: bool) -> bool:
	return (
		_doors(corner, ChapterMap.Block.BARRIER, blue_open)
		and _doors(corner, ChapterMap.Block.BARRIER_ALT, not blue_open)
	)


## Os inimigos vivos da sala que estão num retângulo dela, em casas.
func _pack(corner: Vector2i, pen: Rect2i) -> Array:
	return _in_room(_room_of(corner), Enemy).filter(
		func(enemy: Enemy) -> bool:
			return pen.has_point(ChapterMap.cell_of(enemy.global_position) - corner)
	)


func _caged(corner: Vector2i, pen: Rect2i) -> int:
	return _pack(corner, pen).size()


## Rua de baixo: com a azul aberta, as baias de cerca laranja prendem a matilha, e o golpe
## no guizo a solta. Rua de cima: quem está na passagem de uma cerca que fecha não fica
## preso nela.
func _check_cages() -> void:
	var west := Rect2i(1, 2, 5, 4)
	var east := Rect2i(14, 2, 5, 4)
	_expect("rua de baixo: azul fechada e laranja aberta no início", _fences(STREET_SOUTH, false))
	_strike_bell(STREET_NORTH)
	await _go(STREET_SOUTH + Vector2i(9, 9), Vector2.UP)
	await _frames(240)
	_expect("jaulas: a cerca laranja fechada prende os três", _held(west, east) == 3)
	await _go(STREET_SOUTH + Vector2i(9, 7), Vector2.UP)
	await _hold(&"attack", 2)
	await _frames(20)
	_expect("jaulas: a espada no guizo troca as cercas", _fences(STREET_SOUTH, false))
	await _go(STREET_SOUTH + Vector2i(9, 4), Vector2.UP)
	await _frames(120)
	_expect("jaulas: a laranja aberta solta a matilha", _held(west, east) == 0)
	var foe: Enemy = _in_room(_room_of(STREET_SOUTH), Enemy)[0]
	foe.global_position = _center(STREET_SOUTH + Vector2i(6, 4))
	_strike_bell(STREET_SOUTH)
	await _frames(180)
	var cell := ChapterMap.cell_of(foe.global_position) - STREET_SOUTH
	_expect("jaulas: quem estava na passagem sai dela", cell.x != 6 or foe.is_queued_for_deletion())
	_expect(
		"jaulas: a cerca fecha depois", _doors(STREET_SOUTH, ChapterMap.Block.BARRIER_ALT, false)
	)
	_strike_bell(STREET_SOUTH)
	await _frames(20)
	await _check_terrace()


## Rua de cima: o golpe no guizo tranca a matilha do leste e solta a do oeste. Solta, a
## do leste não pula o degrau da baia dela: vem pela escadaria, e quem desceu ganha tempo.
## Ela sai assim que o Giorgino chega, e por isso volta à baia na hora do golpe.
func _check_terrace() -> void:
	var west := Rect2i(1, 6, 5, 2)
	var east := Rect2i(14, 6, 5, 2)
	await _go(STREET_NORTH + Vector2i(16, 11), Vector2.RIGHT)
	_expect("rua de cima: a laranja começa aberta", _fences(STREET_NORTH, false))
	await _hold(&"attack", 2)
	await _frames(20)
	_expect("jaulas: o golpe na rua de cima troca as cercas", _fences(STREET_NORTH, true))
	for foe: Enemy in _pack(STREET_NORTH, east):
		foe.reset()
	await _go(STREET_NORTH + Vector2i(9, 7), Vector2.LEFT)
	await _frames(150)
	_expect("jaulas: a matilha do leste fica trancada", _caged(STREET_NORTH, east) == 2)
	_expect("jaulas: a do oeste sai", _caged(STREET_NORTH, west) == 0)
	_strike_bell(STREET_NORTH)
	await _check_way_down(east)
	await _frames(20)


## Com o Giorgino embaixo do degrau, segue a matilha até um deles preparar o bote.
func _check_way_down(pen: Rect2i) -> void:
	var stand := STREET_NORTH + Vector2i(16, 10)
	var face := Rect2i(STREET_NORTH + Vector2i(13, 8), Vector2i(6, 1))
	var pack := _pack(STREET_NORTH, pen)
	var jumped := false
	var ticks := 0
	while ticks < WAY_DOWN and not pack.any(_is_striking):
		await _place(_center(stand), Vector2.UP, 1)
		for foe: Enemy in pack:
			jumped = jumped or face.has_point(ChapterMap.cell_of(foe.global_position))
		ticks += 1
	print("  matilha pela escadaria: %d ticks" % ticks)
	_expect("jaulas: a matilha solta não pula o degrau", not jumped)
	_expect("jaulas: ela vem pela escadaria, com atraso", ticks > 90 and ticks < WAY_DOWN)


## O degrau segue por baixo da cerca: baixa, ela deixa subir com a mola, e erguida barra.
func _check_fence_foot() -> void:
	var blue := STREET_NORTH + Vector2i(5, 9)
	Loadout.assign(SPRING_BUTTON, Item.Id.SPRING)
	_player.give_item(Item.Id.SPRING)
	for _i: int in 2:
		var is_open := _doors(STREET_NORTH, ChapterMap.Block.BARRIER)
		await _go(blue, Vector2.UP)
		await _tap([&"move_up", SPRING_BUTTON], 30)
		await _frames(20)
		var is_up := _here().y < blue.y - 1
		_expect("cerca no degrau: aberta %s, sobe %s" % [is_open, is_up], is_up == is_open)
		await _go(STREET_NORTH + Vector2i(9, 12))
		_strike_bell(STREET_NORTH)
		await _frames(30)


func _is_striking(foe: Enemy) -> bool:
	return foe.get("_state") == Enemy.State.WINDUP


func _held(west: Rect2i, east: Rect2i) -> int:
	return _caged(STREET_SOUTH, west) + _caged(STREET_SOUTH, east)


## Um golpe no guizo de uma sala, sem passar pelos botões.
func _strike_bell(corner: Vector2i) -> void:
	var bell: JingleBell = _in_room(_room_of(corner), JingleBell)[0]
	bell.take_hit(0, Vector2.UP)


## Casa do frisbee: do palco do frisbee, o guizo do outro lado do buraco abre a porta do atalho.
func _check_door_bell() -> void:
	await _go(BONE_HOUSE + Vector2i(11, 2), Vector2.RIGHT)
	var kind := ChapterMap.Block.EYE_DOOR
	_expect("casa do frisbee: a porta do guizo começa fechada", _doors(BONE_HOUSE, kind, false))
	await _hold(&"attack", 2)
	await _frames(20)
	_expect("casa do frisbee: a espada não abre pelo guizo", _doors(BONE_HOUSE, kind, false))
	await _throw()
	_expect("casa do frisbee: o frisbee toca o guizo e abre a porta", _doors(BONE_HOUSE, kind))
	_expect("casa do frisbee: a porta da rua segue fechada", _doors(STREET_NORTH, kind, false))


## Rua do meio: só o frisbee alcança o guizo, pela janela da rua, que abre a jaula, e pela de
## dentro dela, que abre a saída do norte.
func _check_street() -> void:
	var street := STREET_MIDDLE
	_expect("rua do meio: a jaula começa fechada", _fences(street, false))
	await _check_railing("rua do meio, pela rua", street, Vector2i(2, 6), Vector2.UP)
	await _throw()
	_expect("rua do meio: o frisbee passa por cima do gradil e abre a jaula", _fences(street, true))
	_expect("rua do meio: o golpe vale para a torre", _fences(TOWER, true))
	await _check_railing("rua do meio, por dentro", street, Vector2i(5, 3), Vector2.LEFT)
	await _throw()
	_expect("rua do meio: o frisbee de dentro da jaula abre a saída dela", _fences(street, false))


## Junto do gradil, o Giorgino não alcança o guizo de nenhum outro jeito: a chama e a espada
## param nele, a mola forte não passa por cima, e a bomba deixada ali não toca o guizo.
func _check_railing(what: String, room: Vector2i, spot: Vector2i, facing: Vector2) -> void:
	var before := _fences(room, true)
	await _go(room + spot, facing)
	await _fire()
	await _hold(&"attack", 2)
	await _frames(20)
	_expect("%s: a chama e a espada não passam do gradil" % what, _fences(room, true) == before)
	Loadout.assign(SPRING_BUTTON, Item.Id.SPRING)
	_player.give_item(Item.Id.STRONG_SPRING)
	var forward := MOVES[MOVES_TOWARD[facing]]
	await _tap([forward, SPRING_BUTTON], 30)
	await _frames(20)
	_expect("%s: a mola forte não passa do gradil" % what, _here() == room + spot)
	_player.give_item(Item.Id.STRONG_BOMB)
	Loadout.assign(SPRING_BUTTON, Item.Id.BOMB)
	await _go(room + spot, facing)
	await _hold(SPRING_BUTTON, 2)
	await _frames(BLAST_WAIT)
	_expect("%s: a bomba não toca o guizo atrás dele" % what, _fences(room, true) == before)
	await _go(room + spot, facing)


## Poço: só o frisbee alcança o guizo do nicho, do outro lado do buraco.
func _check_well() -> void:
	await _go(WELL + Vector2i(11, 8), Vector2.UP)
	await _fire()
	_expect("poço: a chama não abre pelo guizo", _doors(WELL, ChapterMap.Block.EYE_DOOR, false))
	await _throw()
	_expect("poço: o frisbee toca o guizo do nicho", _doors(WELL, ChapterMap.Block.EYE_DOOR))


## Tochas: a pira de trás da cerca erguida não acende, o guizo só atende ao frisbee, e a pira
## acesa não se apaga, nem com o tempo, nem quando a cerca dela sobe.
func _check_torches() -> void:
	var kind := ChapterMap.Block.TORCH_DOOR
	var torches := _in_room(_room_of(TORCHES), TimedTorch)
	torches.sort_custom(
		func(a: TimedTorch, b: TimedTorch) -> bool: return a.position.x < b.position.x
	)
	_expect("tochas: duas piras", torches.size() == 2)
	# A da cerca que está baixa agora vem primeiro.
	var first := 0 if _fences(TORCHES, true) else 1
	var near: TimedTorch = torches[first]
	var far: TimedTorch = torches[1 - first]
	var stands: Array[Vector2i] = [Vector2i(11, 4), Vector2i(17, 4)]
	await _go(TORCHES + stands[1 - first], Vector2.UP)
	await _fire()
	_expect("tochas: a cerca erguida segura a chama", not far.lit)
	await _check_railing("tochas", TORCHES, Vector2i(14, 4), Vector2.UP)
	await _go(TORCHES + stands[first], Vector2.UP)
	await _fire()
	_expect("tochas: a cerca baixa deixa a chama passar", near.lit)
	await _frames(GameMath.ticks(near.burn_time) * 2)
	_expect("tochas: sozinha, ela segue acesa", near.lit and _doors(TORCHES, kind, false))
	var start := Clock.tick
	await _walk_by([Vector2i(14, 5), Vector2i(14, 4)])
	await _hold(BONE_BUTTON, 2)
	while _fences(TORCHES, first == 0) and Clock.tick - start < 300:
		await _frames(1)
	_expect("tochas: o frisbee troca as cercas", _fences(TORCHES, first != 0))
	_expect("tochas: a pira acesa segue acesa atrás da cerca erguida", near.lit)
	await _walk_by([Vector2i(14, 5), stands[1 - first] + Vector2i.DOWN, stands[1 - first]])
	await _hold(FIRE_BUTTON, 2)
	while not _doors(TORCHES, kind) and Clock.tick - start < 300:
		await _frames(1)
	_expect("tochas: chama, frisbee, chama, e a porta abre", _doors(TORCHES, kind))
	while _bone():
		await _frames(1)


## Anda pelos botões de uma casa a outra da sala das tochas, uma direção por vez.
func _walk_by(stops: Array[Vector2i]) -> void:
	for stop: Vector2i in stops:
		var gap := _center(TORCHES + stop) - _player.global_position
		while absf(gap.x) > 4.0 or absf(gap.y) > 4.0:
			var way := (
				Vector2(signf(gap.x), 0.0) if absf(gap.x) > 4.0 else Vector2(0.0, signf(gap.y))
			)
			var button := MOVES[0 if way.x < 0.0 else 1 if way.x > 0.0 else 2 if way.y < 0.0 else 3]
			await _hold(button, 1)
			gap = _center(TORCHES + stop) - _player.global_position


## Torre: o guizo roxo do alto da rua abre a porta, e o das cercas se acerta pelas três
## janelas: a do corredor do norte, a do sul e a do oeste, de dentro da câmara do baú.
func _check_tower() -> void:
	await _go(STREET_NORTH + Vector2i(6, 2), Vector2.LEFT)
	await _throw()
	_expect("torre: o guizo da rua abre a porta", _doors(STREET_NORTH, ChapterMap.Block.EYE_DOOR))
	var is_open := _fences(TOWER, true)
	var windows := {
		"norte": [Vector2i(18, 4), Vector2.DOWN],
		"sul": [Vector2i(18, 8), Vector2.UP],
		"oeste": [Vector2i(14, 6), Vector2.RIGHT],
	}
	for side: String in windows:
		var spot: Vector2i = windows[side][0]
		var facing: Vector2 = windows[side][1]
		if side != "oeste":
			await _check_railing("torre, janela do %s" % side, TOWER, spot, facing)
		await _go(TOWER + spot, facing)
		await _throw()
		is_open = not is_open
		_expect("torre: a janela do %s troca as cercas" % side, _fences(TOWER, true) == is_open)


## Espera a pantera chegar a um estado, até um limite de quadros.
func _wait_state(cat: Panther, state: Boss.State, limit := 300) -> bool:
	for _i: int in limit:
		if cat.get("_state") == state:
			return true
		await get_tree().physics_frame
	return false


func _check_boss() -> void:
	await _go(DEN + Vector2i(10, 8), Vector2.UP)
	var cats := _in_room(_room_of(DEN), Panther)
	_expect("pantera: está na sala", cats.size() == 1)
	if cats.is_empty():
		return
	var cat: Panther = cats[0]
	var sockets := {}
	for socket: DiscSocket in get_tree().get_nodes_in_group(DiscSocket.GROUP):
		sockets[socket.side] = socket
	_expect("encaixes: um em cada parede sem porta", _sides_of(sockets) == "norte oeste leste")
	_expect("encaixes: fechados até ela acordar", _open_sides(sockets) == "")
	await _wait_state(cat, Boss.State.APPROACH)
	_expect("encaixes: ela acorda, e os três se abrem", _open_sides(sockets) == "norte oeste leste")
	await _check_refusal(cat)
	await _check_socket(cat, sockets, Vector2i(9, 5), Vector2.UP, "oeste leste")
	await _check_socket(cat, sockets, Vector2i(5, 5), Vector2.LEFT, "leste")
	await _check_socket(cat, sockets, Vector2i(14, 4), Vector2.RIGHT, "")
	await _check_way_out(cat, sockets)
	await _check_reach(cat)
	await _check_doorway(cat)
	await _check_end(cat, sockets)


func _sides_of(sockets: Dictionary) -> String:
	var names := {Vector2.UP: "norte", Vector2.LEFT: "oeste", Vector2.RIGHT: "leste"}
	var found: Array[String] = []
	for side: Vector2 in names:
		if sockets.has(side):
			found.append(names[side])
	return " ".join(found)


func _open_sides(sockets: Dictionary) -> String:
	var open := {}
	for side: Vector2 in sockets:
		if sockets[side].get("_state") == DiscSocket.State.OPEN:
			open[side] = true
	return _sides_of(open)


## Eriçada, nada a fere, e o primeiro golpe que ela rebate aponta os três encaixes.
func _check_refusal(cat: Panther) -> void:
	var full := cat.health
	cat.take_hit(1, Vector2.UP, Hit.Kind.SWORD)
	await _frames(1)
	_expect("pantera: rebate a espada e aponta os encaixes", _in_chapter(SparkThread).size() == 3)
	cat.take_hit(1, Vector2.UP, Hit.Kind.BLAST)
	var bone := Boomerang.new()
	bone.direction = Vector2.DOWN
	bone.thrower = _player
	_player.get_parent().add_child(bone)
	bone.global_position = cat.global_position + Vector2(0.0, -40.0)
	await _frames(12)
	_expect("pantera: o frisbee nela não faz nada", cat.health == full and not cat.is_charmed())
	while _bone():
		await _frames(1)


## O frisbee jogado pelo botão numa parede: fica preso, a espada fere, um golpe de cada vez, a
## pantera segue na luta, e ele volta sozinho à mão. Com o último encaixe aberto usado, os três
## reabrem.
func _check_socket(
	cat: Panther, sockets: Dictionary, from: Vector2i, side: Vector2, open: String
) -> void:
	var wall := _sides_of({side: true})
	var full := cat.health
	var warning: int = cat.call("_windup_ticks")
	var pace: float = cat.call("_pace")
	_send_away(cat, from)
	await _go(DEN + from, side)
	_send_away(cat, from)
	await _hold(BONE_BUTTON, 2)
	for _i: int in 90:
		if cat.is_charmed():
			break
		await _frames(1)
	var socket: DiscSocket = sockets[side]
	_expect("%s: o frisbee fica preso e ela apanha" % wall, cat.is_charmed())
	_expect("%s: é o encaixe dessa parede" % wall, DiscSocket.holding(cat) == socket)
	_expect("%s: só os que não foram usados estão abertos" % wall, _open_sides(sockets) == open)
	await _hold(BONE_BUTTON, 2)
	_expect("%s: com ele preso não sai outro" % wall, _count_bones() == 1)
	cat.take_hit(1, Vector2.UP, Hit.Kind.SWORD)
	cat.take_hit(1, Vector2.UP, Hit.Kind.SWORD)
	_expect("%s: a espada fere, um golpe por vez" % wall, cat.health == full - 1)
	await _frames(Panther.RUFFLE_TICKS)
	_expect("%s: o pelo dela baixa" % wall, cat.art.sheet == cat.core_sheet)
	await _frames(GameMath.ticks(Lighting.DUSK_TIME))
	var calm: float = cat.call("_pace")
	_expect("%s: calma, ela anda a um terço" % wall, is_equal_approx(calm, pace * Panther.DROWSY))
	_expect("%s: a luz da sala cai" % wall, _dusk() == 1.0)
	_expect("%s: a música da luta dá a vez à canção de ninar" % wall, _is_lullaby())
	_expect("%s: e ela segue investindo, com aviso" % wall, await _fights_on(cat))
	await _frames(2)
	_expect("%s: solto, ela não apanha mais" % wall, not cat.is_charmed())
	_expect("%s: e o pelo dela se eriça" % wall, cat.art.sheet == cat.shell_sheet)
	_expect("%s: e ela não dispara sem aviso" % wall, cat.get("_state") != Boss.State.CHARGE)
	await _frames(GameMath.ticks(Panther.CALM_TIME))
	_expect("%s: e ela volta a correr como antes" % wall, is_equal_approx(cat.call("_pace"), pace))
	_expect("%s: com a música da luta" % wall, not _is_lullaby())
	var after := open if open else "norte oeste leste"
	_expect(
		"%s: esse encaixe se fecha, e o último abre os três" % wall, _open_sides(sockets) == after
	)
	for _i: int in FLIGHT_LIMIT:
		if _bone() == null:
			break
		await _frames(1)
	_expect("%s: o frisbee volta à mão" % wall, _bone() == null)
	var shorter: int = cat.call("_windup_ticks")
	print("  pantera: aviso de %d ticks, e depois, %d" % [warning, shorter])
	_expect("%s: o aviso não encurta" % wall, shorter == warning)


## Quanto a luz da sala caiu, de 0 a 1.
func _dusk() -> float:
	return Lighting.current.get("_dusk")


## Se quem toca é a canção de ninar, no lugar da faixa da luta.
func _is_lullaby() -> bool:
	return Music.get("_on_air") == Music.get("_guest")


## Leva a pantera ao canto do sul mais longe de uma casa, trotando, para o lance sair em paz.
func _send_away(cat: Panther, from: Vector2i) -> void:
	cat.global_position = _center(DEN + Vector2i(17 if from.x < 10 else 2, 8))
	cat.velocity = Vector2.ZERO
	cat.call("_enter", Boss.State.APPROACH)


## Se ela avisa e corre enquanto o frisbee está preso. Espera ele se soltar.
func _fights_on(cat: Panther) -> bool:
	var states: Array[Boss.State] = []
	while DiscSocket.holding(cat):
		var state: Boss.State = cat.get("_state")
		if states.is_empty() or states.back() != state:
			states.append(state)
		await _frames(1)
	var charge := states.rfind(Boss.State.CHARGE)
	return charge == 0 or charge > 0 and states[charge - 1] == Boss.State.CHARGE_WINDUP


func _count_bones() -> int:
	return get_tree().get_nodes_in_group("boomerangs").size()


## Quem sai da sala com o frisbee preso o recebe de volta, e a luta recomeça do zero. Num encaixe
## fechado ele só bate e volta.
func _check_way_out(cat: Panther, sockets: Dictionary) -> void:
	(sockets[Vector2.RIGHT] as DiscSocket).call("_enter", DiscSocket.State.SHUT)
	for stop: Array in [[Vector2i(14, 4), Vector2.RIGHT], [Vector2i(5, 5), Vector2.LEFT]]:
		_send_away(cat, stop[0])
		await _go(DEN + stop[0], stop[1])
		_send_away(cat, stop[0])
		await _hold(BONE_BUTTON, 2)
		if stop[1] == Vector2.RIGHT:
			while _bone():
				await _frames(1)
			_expect("encaixes: o fechado não prende o frisbee", not cat.is_charmed())
	while _bone() and not DiscSocket.holding(cat):
		await _frames(1)
	_expect("saída: o frisbee está preso", DiscSocket.holding(cat) != null)
	await _go(STREET_NORTH + Vector2i(9, 4), Vector2.UP)
	await _frames(FLIGHT_LIMIT)
	_expect("saída: longe da sala, ele volta à mão", _bone() == null)
	_expect("saída: a pantera se refaz", cat.health == cat.max_health)
	_expect("saída: os encaixes se fecham", _open_sides(sockets) == "")
	await _go(DEN + Vector2i(10, 8), Vector2.UP)
	await _wait_state(cat, Boss.State.APPROACH)


## Parado de lado, longe da linha em que ela corre, ou encolhido no vão da porta, o
## Giorgino apanha: a pantera trota até a reta dele, e o focinho entra no vão.
func _check_reach(cat: Panther) -> void:
	_player.invulnerable = false
	var corner := Vector2(DEN) * TILE
	var spots := {
		"de lado": corner + Vector2(4.5, 7.5) * TILE,
		"no canto": corner + Vector2(1.5, 1.5) * TILE,
		"no vão da porta": corner + Vector2(10.0, 9.9) * TILE,
	}
	for spot: String in spots:
		cat.reset()
		# A porta vermelha, já fechada, não deixaria ele voltar ao vão.
		_chapter.mechanisms.unlock(_room_of(DEN))
		await _place(spots[spot])
		var waited := 0
		while _player.health == _player.max_health and waited < 600:
			waited += 1
			await _frames(1)
		_expect("pantera: alcança quem fica parado %s" % spot, _player.health < _player.max_health)
		await _frames(GameMath.ticks(_player.invincibility_time))
	_player.invulnerable = true


## A investida que pega o Giorgino de costas para a porta não o joga para fora da sala, o que
## recomeçaria a luta.
func _check_doorway(cat: Panther) -> void:
	cat.reset()
	cat.set_physics_process(true)
	await _place(Vector2(DEN) * TILE + Vector2(10.0, 9.0) * TILE)
	_player.take_hit(cat.charge_damage, Vector2.DOWN)
	while _player.is_knocked_back():
		await _frames(1)
	var room := Rect2(_room_of(DEN))
	_expect(
		"pantera: o golpe na porta não tira o Giorgino da sala",
		room.has_point(_player.global_position / TILE)
	)
	# E dali ele entra de volta, mesmo que ela o morda no vão.
	await _place(Vector2(DEN) * TILE + Vector2(10.0, 9.9) * TILE)
	_player.invulnerable = false
	_player.health = _player.max_health
	while _player.health == _player.max_health:
		await _frames(1)
	_player.invulnerable = true
	Input.action_press(&"move_up")
	var ticks := 0
	while _player.global_position.y > (DEN.y + 7) * TILE and ticks < 240:
		ticks += 1
		await _frames(1)
	Input.action_release(&"move_up")
	_expect("pantera: quem ela morde no vão da porta consegue voltar", ticks < 240)


## Vencida ela, os encaixes se fecham de vez. E quem cai com o frisbee preso não o perde: ele
## sai do encaixe, e a mão fica livre para o próximo lance.
func _check_end(cat: Panther, sockets: Dictionary) -> void:
	await _wait_state(cat, Boss.State.APPROACH)
	cat.take_hit(1, Vector2.UP)
	_send_away(cat, Vector2i(9, 5))
	await _go(DEN + Vector2i(9, 5), Vector2.UP)
	_send_away(cat, Vector2i(9, 5))
	await _hold(BONE_BUTTON, 2)
	while _bone() and not cat.is_charmed():
		await _frames(1)
	_expect("fim: o frisbee está preso", cat.is_charmed())
	cat.health = 1
	cat.take_hit(1, Vector2.UP)
	await _frames(2)
	_expect("fim: vencida, solta o frisbee", DiscSocket.holding(_player) == null)
	_expect("fim: e os encaixes se fecham", _open_sides(sockets) == "")
	while _bone():
		await _frames(1)
	DiscSocket.set_all(_player, true)
	await _hold(BONE_BUTTON, 2)
	while _bone() and not DiscSocket.holding(_player):
		await _frames(1)
	_expect("derrota: o frisbee está preso", DiscSocket.holding(_player) != null)
	_player.invulnerable = false
	_player.take_hit(_player.health * 10, Vector2.DOWN)
	await _frames(4)
	_expect("derrota: ele sai do encaixe", _player.is_dead() and _bone() == null)
	_expect("derrota: e nenhum encaixe fica com ele", DiscSocket.holding(_player) == null)
