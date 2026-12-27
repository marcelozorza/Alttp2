extends PlayTest
## Teste dos mecanismos de sala (mechanics/), rodado pelo Godot sem tela,
## junto com o teste de fumaça (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/mechanics_test.tscn
##
## Abre a bancada (tools/bench/bench_data.gd), que não faz parte do jogo, e
## confere cada mecânica na sala dela. Onde a sala depende de tempo, um piloto
## a atravessa só pelos botões, andando e correndo, como o jogador faria: a
## corrida da placa e as tochas que apagam. Cada conferência imprime uma
## linha, as linhas com dois espaços são medidas de folga, e a última linha
## diz quantas falharam. Não muda nada no projeto.

const BENCH := "res://tools/bench/bench_data.gd"
## Distância do alvo que conta como chegada. Maior que a diagonal de SLACK,
## para o piloto nunca soltar todos os botões antes de chegar: soltar e
## apertar de novo seria o toque duplo da corrida.
const ARRIVE := 6.0
## Quadros de espera por ponto do caminho antes de desistir.
const STEP_LIMIT := 420
## Segundos da placa da bancada.
const PLATE_TIME := 3.2


func _run() -> void:
	await _open_bench(BENCH)
	_expect("a bancada abre", _player != null)
	await _check_bell()
	await _check_scars()
	await _check_plate()
	await _check_torches()
	await _check_arena()
	await _check_ice()
	await _check_wind()
	await _check_cornered()
	await _check_leap()
	await _check_charged_pace()
	await _finish_checks("MECANISMOS")


func _kill_room(screen: Vector2i) -> void:
	var actors: Array = _chapter.rooms.actors.get(_room_at(screen), [])
	# Cópia da lista: a leva seguinte entra nela durante o laço.
	for actor: Node in actors.duplicate():
		var enemy := actor as Enemy
		var guard := 0
		while enemy and not enemy.is_dead() and guard < 60:
			enemy.take_hit(5, Vector2.DOWN, Hit.Kind.BLAST)
			await _frames(2)
			guard += 1
	await _frames(4)


## Anda até o alvo sem soltar os botões na chegada. Devolve falso se o tempo
## acabar (caminho fechado).
func _walk_to(target: Vector2) -> bool:
	for _i: int in STEP_LIMIT:
		if _player.global_position.distance_to(target) < ARRIVE:
			return true
		_head_to(target)
		await get_tree().physics_frame
	return false


## Começa a correr na direção do alvo: solta e aperta de novo. Antes anda
## alguns quadros, para a direção já ser a do alvo nos dois toques.
func _start_run(target: Vector2) -> void:
	for _i: int in 6:
		_head_to(target)
		await _frames(1)
	_release_all()
	await _frames(3)
	_head_to(target)
	await _frames(1)


## Segue um caminho numa tela. Cada passo é uma casa (Vector2) ou &"run"
## (passa a correr rumo à casa seguinte).
func _follow(screen: Vector2i, path: Array) -> bool:
	var arrived := true
	for index: int in path.size():
		var step: Variant = path[index]
		if step is Vector2:
			arrived = await _walk_to(_spot(screen, step))
		else:
			await _start_run(_spot(screen, path[index + 1]))
		if not arrived:
			break
	_release_all()
	return arrived


## Vira o personagem para um lado com um toque curto e solta a chama.
func _fire(action: StringName) -> void:
	_release_all()
	await _frames(4)
	await _hold(action, 2)
	await _hold(&"item_y", 2)


func _check_bell() -> void:
	var screen := Vector2i(0, 0)
	var blue_closed := _all_open(screen, ChapterMap.Block.BARRIER, false)
	var orange_open := _all_open(screen, ChapterMap.Block.BARRIER_ALT)
	_expect("guizo: azul fechada e laranja aberta no início", blue_closed and orange_open)
	var bell: JingleBell = _in_screen(screen, JingleBell)[0]
	bell.take_hit(1, Vector2.UP, Hit.Kind.SWORD)
	await _frames(40)
	var blue_open := _all_open(screen, ChapterMap.Block.BARRIER)
	var orange_closed := _all_open(screen, ChapterMap.Block.BARRIER_ALT, false)
	_expect("guizo: um golpe troca as duas", blue_open and orange_closed)
	bell.take_hit(1, Vector2.UP, Hit.Kind.FIRE)
	await _frames(40)
	_expect("guizo: outro golpe destroca", _all_open(screen, ChapterMap.Block.BARRIER, false))


## A fuligem não passa para o outro lado da parede, não se acumula e some sozinha.
func _check_scars() -> void:
	var wall := Vector2i(13, 2)
	var scars := _chapter.get_node(^"Scars") as Scars
	for _i: int in 2:
		var blast := Blast.new(52.0, 0, 0.0, Hit.Kind.HEAVY_BLAST)
		blast.strike(_player, _center(wall + Vector2i.LEFT))
		await _frames(4)
	_expect("marcas: uma explosão no mesmo lugar troca a fuligem", scars._scars.size() == 1)
	var cells: Array = scars._scars[0].places.map(
		func(place: Rect2) -> Vector2i:
			return ChapterMap.cell_of(scars._scars[0].at + place.get_center())
	)
	_expect("marcas: a fuligem chega à parede", cells.has(wall + Vector2i.LEFT))
	_expect(
		"marcas: e não passa para o outro lado",
		cells.all(_chapter.map.is_firm) and not cells.has(wall + Vector2i.RIGHT)
	)
	await _frames(Scars.LIFE)
	_expect("marcas: some sozinha", scars._scars.is_empty())


## A placa fica no sul, e a grade no fim de um corredor que dá a volta pelo
## oeste: andando o tempo acaba, correndo dá. A corrida está desligada no jogo
## desde 2026-12-04 (Sprint.enabled), e a bancada a liga só aqui, porque
## a sala confere o tempo da placa e da grade, não a corrida.
func _check_plate() -> void:
	var screen := Vector2i(1, 0)
	# A sala foi medida com o andar de 180 px/s. Com o de hoje, a placa conta menos tempo.
	for plate: TimedPlate in _in_screen(screen, TimedPlate):
		plate.hold_time = PLATE_TIME
	var limit := GameMath.ticks(PLATE_TIME)
	var route := [Vector2(0, 6), Vector2(0, 4), Vector2(15.5, 4)]
	await _place(_spot(screen, Vector2(12, 7)))
	await _follow(screen, [Vector2(9, 7)])
	_expect("placa: pisada, abre a grade verde", _all_open(screen, ChapterMap.Block.TIMED_GATE))
	var start := Clock.tick
	var walked := await _follow(screen, route)
	print("  placa, andando: %d ticks de %d" % [Clock.tick - start, limit])
	_expect("placa: andando não dá tempo", not walked)
	_expect("placa: a grade fecha", _all_open(screen, ChapterMap.Block.TIMED_GATE, false))
	await _place(_spot(screen, Vector2(12, 7)))
	await _follow(screen, [Vector2(9, 7)])
	start = Clock.tick
	_player.sprint.enabled = true
	var ran := await _follow(screen, [&"run", route[0], route[1], route[2]])
	_player.sprint.enabled = false
	print("  placa, correndo: %d ticks de %d" % [Clock.tick - start, limit])
	_expect("placa: correndo passa pela grade", ran)


func _check_torches() -> void:
	var screen := Vector2i(2, 0)
	await _place(_spot(screen, Vector2(9, 4)))
	var torches := _in_screen(screen, TimedTorch)
	var first: TimedTorch = torches[0]
	first.take_hit(1, Vector2.UP, Hit.Kind.SWORD)
	_expect("tocha: a espada não acende", not first.lit)
	first.take_hit(1, Vector2.UP, Hit.Kind.FIRE)
	await _frames(GameMath.ticks(4.0) - 10)
	var still := first.lit
	await _frames(20)
	_expect("tocha: apaga sozinha em 4 segundos", still and not first.lit)
	_expect("tocha: uma só não abre a porta", _all_open(screen, ChapterMap.Block.TORCH_DOOR, false))
	# O piloto acende as três com a chama, andando de uma à outra.
	await _place(_spot(screen, Vector2(4, 1)))
	var start := Clock.tick
	await _fire(&"move_left")
	await _follow(screen, [Vector2(9, 1)])
	await _fire(&"move_right")
	await _follow(screen, [Vector2(4, 6)])
	await _fire(&"move_left")
	await _frames(40)
	print("  tochas: %d ticks de %d" % [Clock.tick - start - 40, GameMath.ticks(4.0)])
	_expect(
		"tochas: três chamas a tempo abrem a porta amarela",
		_all_open(screen, ChapterMap.Block.TORCH_DOOR)
	)
	await _frames(GameMath.ticks(4.0))
	_expect("tochas: com a porta aberta, ficam acesas", first.lit)


func _check_arena() -> void:
	var screen := Vector2i(3, 0)
	var room := _room_at(screen)
	_expect("arena: portas abertas antes", _all_open(screen, ChapterMap.Block.SHUTTER))
	await _place(_spot(screen, Vector2(9, 4)))
	_expect("arena: portas fecham", _all_open(screen, ChapterMap.Block.SHUTTER, false))
	var first := _in_screen(screen, Enemy)
	var stray := first.back() as Enemy
	stray.global_position = _spot(screen, Vector2(-1, 4))
	await _frames(2)
	var inside := _chapter.rooms.interior(room)
	_expect("arena: quem ficou fora da porta volta", inside.has_point(stray.global_position))
	(first.front() as Enemy).take_hit(99, Vector2.DOWN, Hit.Kind.BLAST)
	stray.global_position = _spot(screen + Vector2i.LEFT, Vector2(15, 4))
	stray.take_hit(99, Vector2.DOWN, Hit.Kind.BLAST)
	await _frames(14)
	var second := _chapter.rooms.enemies_alive(room)
	_expect("arena: duas levas de dois inimigos", first.size() == 2 and second == 2)
	_expect(
		"arena: portas fechadas entre as levas", _all_open(screen, ChapterMap.Block.SHUTTER, false)
	)
	_player.invulnerable = true
	await _check_locked_out(screen)
	await _frames(200)
	var patches := 0
	for node: Node in FloorEffects.of(self).get_children():
		if node is FirePatch:
			patches += 1
	_expect("rastro: deixa fogo no chão", patches > 0)
	_player.invulnerable = false
	await _kill_room(screen)
	await _frames(40)
	var cleared := _chapter.rooms.enemies_alive(room) == 0
	_expect(
		"arena: portas abrem depois da última leva",
		cleared and _all_open(screen, ChapterMap.Block.SHUTTER)
	)


## Quem entra pulando numa arena com buraco pode cair e voltar para o lado de
## fora das portas, que já fecharam.
func _check_locked_out(screen: Vector2i) -> void:
	await _place(_spot(screen, Vector2(-1, 4)))
	_expect(
		"arena: do lado de fora, as portas abrem de novo",
		_all_open(screen, ChapterMap.Block.SHUTTER)
	)
	await _place(_spot(screen, Vector2(9, 4)))
	_expect(
		"arena: entrando outra vez, elas fecham", _all_open(screen, ChapterMap.Block.SHUTTER, false)
	)


func _check_ice() -> void:
	var screen := Vector2i(4, 0)
	await _place(_spot(screen, Vector2(1, 3)))
	Input.action_press(&"move_right")
	await _frames(10)
	var slow_start := _player.velocity.x < _player.walk_speed * 0.5
	await _frames(30)
	Input.action_release(&"move_right")
	var from := _player.global_position.x
	await _frames(90)
	var slid := _player.global_position.x - from
	print("  gelo: escorrega %d pixels depois de soltar o botão" % roundi(slid))
	_expect("gelo: demora a pegar velocidade", slow_start)
	_expect("gelo: escorrega depois de soltar o botão", slid > 40.0 and _player.on_ice)
	await _place(_spot(screen, Vector2(2, 7)))
	await _hold(&"move_right", 20)
	from = _player.global_position.x
	await _frames(20)
	_expect("fora do gelo: para na hora", absf(_player.global_position.x - from) < 4.0)


func _check_wind() -> void:
	var screen := Vector2i(4, 0)
	_expect(
		"vento: barreira azul fechada antes", _all_open(screen, ChapterMap.Block.BARRIER, false)
	)
	# No canal, diante do ventilador, solta a bomba e sai de lado.
	await _place(_spot(screen, Vector2(12, 1)), Vector2.ZERO, 1)
	_player.facing = Vector2.DOWN
	await _hold(&"item_x", 2)
	await _follow(screen, [Vector2(9, 1)])
	await _frames(150)
	_expect(
		"vento: carrega a bomba até o guizo, que abre a barreira",
		_all_open(screen, ChapterMap.Block.BARRIER)
	)
	await _place(_spot(screen, Vector2(12, 1)), Vector2.ZERO, 1)
	var from := _player.global_position.y
	await _frames(6)
	_expect("vento: empurra o personagem", _player.global_position.y > from + 10.0)


## Apertado pelo tatu contra a parede de baixo, e depois de empurrá-lo de volta, o
## Giorgino ainda anda ao longo da parede. Antes ele ficava colado nela.
func _check_cornered() -> void:
	var spot := _center(Vector2i(6, 8)) + Vector2(0.0, 7.5)
	await _place(spot)
	_player.invulnerable = true
	var beast := (load("res://enemies/armadillo.tscn") as PackedScene).instantiate() as Enemy
	beast.position = spot - Vector2(0.0, 40.0)
	_chapter.add_child(beast)
	await _hold(&"move_down", 60)
	await _hold(&"move_up", 20)
	var from := _player.global_position
	await _hold(&"move_left", 30)
	var walked := from.x - _player.global_position.x
	print("  encurralado: anda %.1f px em 30 ticks" % walked)
	_expect("encurralado: ele anda ao longo da parede", walked > 60.0)
	beast.queue_free()
	_player.invulnerable = false


## No ar, o desenho não é ampliado: cada tamanho por que o Giorgino passa tem o seu, no
## pulo da mola comum e no da forte. Mudou a altura do pulo, a folha precisa ser refeita.
func _check_leap() -> void:
	var sheet := PlayerArt.LEAP_SHEET
	var clip := sheet.clip_for(&"clean", _player.facing)
	var first: int = sheet.clips[clip][0]
	var farthest := 0.0
	for strong: bool in [false, true]:
		_player.leap.jump(strong)
		await _frames(1)
		while _player.leap.is_airborne():
			var size := _player.art.scale.x
			var index := sheet.sized_frame(clip, _player.leap.progress(), size) - first
			farthest = maxf(farthest, absf(sheet.sizes[clip][index].y - size))
			await _frames(1)
	print("  pulo: o desenho fica no máximo a %.3f do tamanho certo" % farthest)
	_expect("pulo: cada tamanho tem desenho", farthest < 0.05)


## Com a espada carregada e o botão dela apertado, ele anda 30% mais depressa, e solta o giro
## ao largar o botão. A carga incompleta não muda nada, e o pulo a desfaz, na velocidade dele.
func _check_charged_pace() -> void:
	var start := _spot(Vector2i(1, 0), Vector2(1, 4))
	var whole := GameMath.ticks(_player.sword.charge_time) + 4
	await _place(start)
	Input.action_press(&"move_right")
	Input.action_press(&"attack")
	await _frames(whole - 10)
	_expect("carga: antes de completa, ele anda como sempre", _goes_at(_player.walk_speed))
	await _frames(10)
	_expect("carga: completa, ele anda 30% mais depressa", _goes_at(_player.walk_speed * 1.3))
	Input.action_release(&"attack")
	await _frames(2)
	_expect("carga: solto o botão, sai o giro", _player.sword.is_spinning())
	await _frames(GameMath.ticks(_player.sword.charged_time()) + 2)
	_expect("carga: e depois dele, ele anda como sempre", _goes_at(_player.walk_speed))
	_release_all()
	await _place(start)
	Input.action_press(&"move_right")
	Input.action_press(&"attack")
	await _frames(whole)
	_player.leap.jump(false)
	await _frames(2)
	_expect("carga: no pulo, a velocidade é a do pulo", _goes_at(_player.air_speed))
	while _player.is_airborne():
		await _frames(1)
	await _frames(2)
	_expect("carga: e o pulo a desfaz", _goes_at(_player.walk_speed))
	_release_all()


func _goes_at(speed: float) -> bool:
	return is_equal_approx(_player.velocity.length(), speed)
