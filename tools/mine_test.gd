extends PlayTest
const LEASH_SLOT := &"item_a"
const EARS_SLOT := &"item_y"
const SPRING_SLOT := &"item_x"
const LEASH_LIMIT := 240


func _run() -> void:
	RunSettings.chapter = 7
	var data := ChapterData.load_number(7)
	_check_logic(data)
	var tools: Array = data.starting_tools.duplicate()
	tools.append(Item.Id.LEASH)
	data.starting_tools = tools
	await _open_chapter(data)
	_expect("a mina abre com a guia", _player != null and _player.has_tool(Item.Id.LEASH))
	_player.invulnerable = true
	_remove_enemies()
	Loadout.assign(LEASH_SLOT, Item.Id.LEASH)
	Loadout.assign(EARS_SLOT, Item.Id.EARS)
	Loadout.assign(SPRING_SLOT, Item.Id.SPRING)
	await _check_collapse()
	await _check_lesson()
	await _check_descent()
	await _check_bottom()
	await _check_block()
	await _check_race()
	await _check_way_back()
	await _check_antechamber()
	await _check_boss()
	await _finish_checks("MINA")


## Lança a guia pelo botão e espera ela voltar ou acabar o puxão.
func _throw() -> int:
	await _hold(LEASH_SLOT, 2)
	if not Leash.is_out(_player):
		return -1
	for frame: int in LEASH_LIMIT:
		if not Leash.is_out(_player):
			return frame
		await _frames(1)
	return -1


func _check_logic(data: ChapterData) -> void:
	var tools := Item.bits(data.starting_tools)
	var logic := ChapterLogic.new(data)
	_expect("lógica do jogo: com a guia no baú, vence", logic.is_beatable(data.items, tools))
	var without: Dictionary = data.items.duplicate()
	without["L"] = Item.Id.HEART
	_expect(
		"lógica do jogo: sem a guia, a mina não é vencível", not logic.is_beatable(without, tools)
	)


## O piso desabado da entrada: o buraco grande cai na galeria das escoras, e o do
## quartinho atrás da parede rachada, na prateleira da chave A. Cair não fere.
func _check_collapse() -> void:
	await _fall(Vector2i(16, 6), Vector2i(16, 18), "entrada: o piso desabado cai na galeria")
	await _fall(Vector2i(23, 1), Vector2i(23, 13), "entrada: o buraco escondido cai na prateleira")


## Solta o Giorgino numa casa de buraco e confere onde ele cai, sem perder vida.
func _fall(from: Vector2i, to: Vector2i, what: String) -> void:
	await _go(from, Vector2.DOWN, 90)
	_expect(what, _here() == to and _player.health == _player.max_health)


## A lição da guia, na saída da sala dela: o buraco de (42, 27) a (45, 27), com gradil nas
## duas beiras e um gancho só, em (47, 27). Voando ou pulando, o Giorgino esbarra nas lanças
## sem cair, e a guia, lançada de (41, 27), o puxa por cima delas. Do outro lado, o guizo
## roxo em (54, 26) abre a porta que volta ao alto do poço.
func _check_lesson() -> void:
	var from := Vector2i(41, 27)
	_expect("lição: um gancho só à vista", await _stakes_seen_from(from) == 1)
	await _expect_barred("lição: voando", EARS_SLOT, from, &"move_right")
	await _expect_barred("lição: pulando", SPRING_SLOT, from, &"move_right")
	await _pull(from, Vector2.RIGHT, Vector2i(46, 27), "lição: a guia passa por cima das lanças")
	await _expect_barred("lição: de volta, voando", EARS_SLOT, Vector2i(46, 27), &"move_left")
	var door := _chapter.obstacle_at("j") as MechDoor
	_expect("lição: a porta da volta espera o guizo", not door.open)
	await _go(Vector2i(53, 26), Vector2.RIGHT)
	await _tap([&"attack"])
	await _frames(REST * 2)
	_expect("lição: o guizo do outro lado abre a volta", door.open)


## Corre para o buraco e voa ou pula: as lanças o seguram na beira, sem perder vida.
func _expect_barred(what: String, slot: StringName, from: Vector2i, way: StringName) -> void:
	await _go(from, Vector2.RIGHT if way == &"move_right" else Vector2.LEFT, REST)
	Input.action_press(way)
	await _hold(slot, 2)
	var left := false
	for _i: int in 90:
		left = left or not _chapter.map.is_firm(_here())
		await _frames(1)
	Input.action_release(way)
	if _player.belt.is_flying():
		await _tap([slot])
	await _frames(REST)
	_expect("%s, as lanças barram" % what, not left and not _falling() and _here() == from)


## Lança a guia de uma casa e confere em que casa ela o deixa.
func _pull(from: Vector2i, way: Vector2, to: Vector2i, what: String) -> void:
	await _go(from, way, 2)
	var frames := await _throw()
	print("  %s: %d ticks com a guia fora, em %s" % [what, frames, _player.global_position / TILE])
	_expect(what, _near(to))


## Quantos ganchos a tela mostra com o Giorgino nesta casa.
func _stakes_seen_from(cell: Vector2i) -> int:
	await _go(cell, Vector2.RIGHT, REST * 3)
	var middle := get_viewport().get_camera_2d().global_position
	var view := Rect2(middle - Stage.SCREEN / 2.0, Stage.SCREEN)
	return (
		_in_chapter(Stake)
		. filter(func(stake: Stake) -> bool: return view.has_point(stake.global_position))
		. size()
	)


## A galeria do bloco: a plataforma do bloco fica no meio do buraco, e só a guia, lançada
## de (16, 27), leva até ela. O bloco, em (6, 29), se empurra até o interruptor, em (10, 29),
## e a guia não o puxa. De (11, 30) se volta para a margem.
func _check_block() -> void:
	var gate := _chapter.obstacle_at("g") as SwitchDoor
	var block := _find(HeavyBlock) as HeavyBlock
	await _expect_barred("bloco: voando", EARS_SLOT, Vector2i(16, 28), &"move_left")
	await _pull(Vector2i(16, 27), Vector2.LEFT, Vector2i(11, 27), "bloco: a guia leva à plataforma")
	var before := block.global_position
	await _go(Vector2i(8, 29), Vector2.LEFT, 2)
	await _throw()
	await _frames(HeavyBlock.TUMBLE_TICKS + 10)
	_expect("bloco: a guia não o puxa", block.global_position == before and not gate.open)
	await _go(Vector2i(5, 29), Vector2.RIGHT)
	await _hold(&"move_right", 5 * (HeavyBlock.EFFORT_TICKS + HeavyBlock.TUMBLE_TICKS + 12))
	_expect("bloco: empurrado até o interruptor, a grade abre", block.locked and gate.open)
	await _pull(Vector2i(11, 30), Vector2.RIGHT, Vector2i(16, 30), "bloco: a guia o traz de volta")


## A corrida: placa em (20, 42), grade verde em (13, 43) e (13, 45), gancho em (8, 43).
## Pisa-se na placa, corre-se em volta do buraco e lança-se a guia de (14, 43) antes que a
## grade feche. Quem para no caminho não chega.
func _check_race() -> void:
	var door := _chapter.obstacle_at("k") as MechDoor
	var start := await _run_to_gate(0)
	_expect("corrida: a placa abre a grade, e dá tempo de chegar", door.open)
	await _throw()
	print("  corrida: %d ticks da placa ao outro lado" % (Clock.tick - start))
	_expect("corrida: a guia passa pela grade aberta até o gancho", _near(Vector2i(9, 43)))


## Pisa na placa e corre até a frente da grade, com pause ticks parado logo depois de sair
## dela, porque o tempo só conta com a placa livre. Devolve o tick em que a pisou.
func _run_to_gate(pause: int) -> int:
	await _go(Vector2i(20, 42), Vector2.DOWN, 12)
	var start := Clock.tick
	await _walk(&"move_down", Vector2i(20, 44))
	await _frames(pause)
	await _walk(&"move_left", Vector2i(14, 44))
	await _walk(&"move_up", Vector2i(14, 43))
	_player.facing = Vector2.LEFT
	return start


## Do outro lado, com a grade já fechada, a placa em (4, 46) a abre, e a guia, lançada de
## (9, 45), o leva ao gancho em (15, 45).
func _check_way_back() -> void:
	var door := _chapter.obstacle_at("k") as MechDoor
	await _go(Vector2i(5, 48), Vector2.LEFT, GameMath.ticks(4.0))
	_expect("corrida: a grade fecha com ele do outro lado", not door.open)
	await _go(Vector2i(4, 46), Vector2.UP, 12)
	_expect("corrida: a placa de lá abre a grade", door.open)
	await _walk(&"move_up", Vector2i(4, 45))
	await _walk(&"move_right", Vector2i(9, 45))
	_expect("corrida: na volta também dá tempo", door.open)
	await _throw()
	_expect("corrida: e a guia o traz de volta", _near(Vector2i(14, 45)))
	await _frames(GameMath.ticks(4.0))
	await _run_to_gate(60)
	await _throw()
	_expect("corrida: quem para um segundo no caminho não passa", not _near(Vector2i(9, 43)))


## O resto da descida: do primeiro patamar para o sul, de (50, 29) a (50, 34), e do segundo
## para oeste, de (46, 34) a (41, 34). A volta usa outros ganchos, em outra linha.
func _check_descent() -> void:
	for step: Array in [
		[Vector2i(50, 29), Vector2.DOWN, Vector2i(50, 34), "descida: ao segundo patamar"],
		[Vector2i(53, 34), Vector2.UP, Vector2i(53, 29), "descida: de volta ao primeiro"],
		[Vector2i(50, 29), Vector2.DOWN, Vector2i(50, 34), "descida: ao segundo, de novo"],
		[Vector2i(46, 34), Vector2.LEFT, Vector2i(41, 34), "descida: ao último patamar"],
		[Vector2i(41, 37), Vector2.RIGHT, Vector2i(46, 37), "descida: de volta ao segundo"],
	]:
		await _pull(step[0], step[1], step[2], step[3])


## Os dois buracos do último patamar: um cai no fundo do poço, e o outro, no cercado do
## coração. O da ventilação devolve ao segundo patamar.
func _check_bottom() -> void:
	await _fall(Vector2i(38, 36), Vector2i(38, 43), "último patamar: um buraco cai no fundo")
	await _fall(Vector2i(34, 36), Vector2i(34, 43), "último patamar: o outro cai no cercado")
	await _fall(Vector2i(58, 39), Vector2i(52, 36), "ventilação: o buraco devolve ao poço")


## Anda numa direção até o meio da casa.
func _walk(action: StringName, cell: Vector2i) -> void:
	Input.action_press(action)
	for _i: int in 200:
		var way := Input.get_vector("move_left", "move_right", "move_up", "move_down")
		if (_center(cell) - _player.global_position).dot(way) <= 2.0 and way != Vector2.ZERO:
			break
		await _frames(1)
	Input.action_release(action)


## A antessala: a guia puxa do leste, da linha 54, até a margem do oeste, e a frente da porta
## do chefe, em (72, 53) e (73, 53), fica livre. A volta é pela linha 56.
func _check_antechamber() -> void:
	await _expect_barred("antessala: voando", EARS_SLOT, Vector2i(81, 54), &"move_left")
	await _pull(
		Vector2i(81, 54), Vector2.LEFT, Vector2i(76, 54), "antessala: a guia cruza o buraco"
	)
	await _pull(Vector2i(76, 56), Vector2.RIGHT, Vector2i(81, 56), "antessala: e o traz de volta")
	for x: int in [72, 73]:
		var cell := Vector2i(x, 54)
		_expect("antessala: a porta do chefe tem a frente livre", _chapter.map.is_plain(cell))


## A toupeira. Enterrada, ela persegue e nada a fere. Quem fica parado leva a patada, e quem
## anda ou pula quando o capacete sobe escapa. Cada manivela puxada pela guia derruba nela a
## pedra, onde ela estiver, e só de barriga para cima ela apanha. A usada fica travada até as
## três terem sido usadas, e a cada queda ela corre mais.
func _check_boss() -> void:
	var door := Vector2i(72, 49)
	var room := _chapter.rooms.of_cell(door)
	var floor_cells := ChapterMap.cells_in(room.grow(-1))
	_expect("chefe: a sala é toda de chão", floor_cells.all(_chapter.map.is_firm))
	_expect("chefe: três manivelas", _in_chapter(WallCrank).size() == 3)
	await _go(door, Vector2.UP, 30)
	var mole := _find(DrillMole) as DrillMole
	_expect("chefe: a toupeira está na sala", mole != null)
	if not mole:
		return
	await _check_swipe(mole)
	var cycles := 0
	var speeds: Array[float] = []
	var used: Array[WallCrank] = []
	while mole.health > 0 and cycles < 8:
		var before := mole.health
		speeds.append(mole.call("_speed"))
		var crank := _ready_crank()
		_expect("chefe: há manivela livre", crank != null)
		if not crank:
			return
		if cycles < 3:
			_expect("chefe: a usada fica travada até as três", crank not in used)
			used.append(crank)
		mole.global_position = mole.arena.get_center()
		await _place(crank.heart() - crank.side * TILE * 3.0, crank.side, 2)
		await _throw()
		await _until_down(mole)
		_expect("chefe: a pedra a tira da terra", mole.is_down())
		if not mole.is_down():
			return
		cycles += 1
		if cycles == 2:
			await _blast_down(mole)
		else:
			await _strike_down(mole)
		print("  chefe: queda %d, vida %d" % [cycles, mole.health])
		var lost := before - mole.health
		_expect("chefe: caída, apanha até o limite", lost > 0 and lost <= mole.fall_damage_cap)
		if mole.health > 0:
			_expect("chefe: no limite, ela se vira", not mole.is_down())
			await _frames(DrillMole.ROLL_TICKS + 4)
	print("  chefe: vencido em %d quedas" % cycles)
	_expect("chefe: vencido em 5 quedas", mole.health <= 0 and cycles == 5)
	var faster := range(1, speeds.size()).all(
		func(i: int) -> bool: return speeds[i] > speeds[i - 1]
	)
	_expect("chefe: a cada queda ela corre mais", faster)
	_expect(
		"chefe: e quem foge andando ainda ganha dela",
		speeds.back() < _player.walk_speed and speeds.back() > _player.walk_speed * 0.8
	)


## A perseguição e a patada, antes da primeira manivela.
func _check_swipe(mole: DrillMole) -> void:
	_expect("chefe: antes de ela acordar, as manivelas estão travadas", not _ready_crank())
	await _place(Vector2(mole.arena.end.x - TILE, mole.arena.position.y + TILE))
	await _until_phase(mole, DrillMole.Phase.CHASE)
	var far := mole.global_position.distance_to(_player.global_position)
	await _frames(30)
	var near := mole.global_position.distance_to(_player.global_position)
	_expect("chefe: ela corre atrás dele debaixo da terra", near < far - TILE)
	var before := mole.health
	mole.take_hit(3, Vector2.UP)
	_expect("chefe: enterrada, a espada não fere", mole.health == before)
	_player.invulnerable = false
	await _until_phase(mole, DrillMole.Phase.SINK)
	_expect("chefe: a patada pega quem fica parado", _player.health < _player.max_health)
	for escape: Array in [[&"move_left", 40, "andando"], [SPRING_SLOT, 4, "pulando"]]:
		await _place(mole.arena.get_center())
		await _until_phase(mole, DrillMole.Phase.WARN)
		if escape[0] == SPRING_SLOT:
			await _frames(GameMath.ticks(mole.warn_time) - 6)
		await _hold(escape[0], escape[1])
		await _until_phase(mole, DrillMole.Phase.SINK)
		var whole := _player.health == _player.max_health
		_expect("chefe: quem sai %s quando o capacete sobe escapa" % escape[2], whole)
	_player.invulnerable = true
	await _frames(REST * 3)


func _until_phase(mole: DrillMole, phase: DrillMole.Phase) -> void:
	for _i: int in 900:
		if mole.get("_phase") == phase:
			return
		await _frames(1)
	_expect("chefe: ela chega à fase %d" % phase, false)


func _until_down(mole: DrillMole) -> void:
	for _i: int in 180:
		if mole.is_down():
			return
		await _frames(1)


## Bate nela com a espada enquanto ela está caída.
func _strike_down(mole: DrillMole) -> void:
	await _place(mole.global_position + Vector2(0.0, 30.0), Vector2.UP, 2)
	for _i: int in 20:
		if not mole.is_down() or mole.health <= 0:
			break
		await _hold(&"attack", 3)
		await _frames(9)


## A Bomba x3 vale quatro golpes, e o teto da queda vale depois disso: a segunda
## bomba tira só os dois que faltam.
func _blast_down(mole: DrillMole) -> void:
	for _i: int in 4:
		if not mole.is_down() or mole.health <= 0:
			break
		mole.take_hit(1, Vector2.UP, Hit.Kind.HEAVY_BLAST)
		await _frames(2)


## Uma manivela pronta para a guia, ou null.
func _ready_crank() -> WallCrank:
	for crank: WallCrank in WallCrank.all(self):
		if crank.get("_state") == WallCrank.State.READY and crank.get("_armed"):
			return crank
	return null
