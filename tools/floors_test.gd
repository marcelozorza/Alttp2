extends PlayTest
## Teste das passagens que não são porta, rodado pelo Godot sem tela, junto com o teste
## de fumaça (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/floors_test.tscn
##
## Na bancada tools/bench/floors_data.gd, sobe a escadaria sem a mola, desce pela escada
## entre andares e volta, pelas duas casas dela e voando, e cai pelo buraco que leva ao andar
## de baixo, só pelos botões.
## Confere também quem cai de novo ao pousar, quem o vento leva para o buraco e o frisbee no
## ar durante a troca de andar.
## Solta a chama por cima do buraco, que não é parede.
## No fim, sobe e desce cada escada das dungeons e confere em que lugar da tela ele reaparece.

const BENCH := "res://tools/bench/floors_data.gd"
const UPSTAIRS := Rect2i(0, 0, 24, 12)
const DOWNSTAIRS := Rect2i(26, 0, 20, 10)
## As duas casas ao pé de cada ponta da escada: a do buraco, em cima, e a da que sobe.
const HOLE_FOOT: Array[Vector2i] = [Vector2i(17, 8), Vector2i(18, 8)]
const CLIMB_FOOT: Array[Vector2i] = [Vector2i(32, 3), Vector2i(33, 3)]
## Quadros para escurecer, mudar de andar e clarear.
const PASSAGE := 60
## Quadros para andar quatro casas. Uma a mais, e quem desce a escadaria cai no buraco.
const CLIMB := 36
## Quanto a saída de uma escada pode ficar da entrada, em partes da tela, quando as duas não estão
## do mesmo lado do meio dela. É a regra de tools/check_chapter.py, aqui com a câmera do jogo.
const SAME_REGION := 1.0 / 3.0


func _run() -> void:
	await _open_bench(BENCH)
	_check_layout()
	await _check_stairway()
	await _check_stairwell()
	await _check_flown_stairs()
	await _check_fall()
	await _check_second_fall()
	await _check_windy_fall()
	await _check_bone()
	await _check_fire_over_hole()
	_chapter.queue_free()
	for number: int in range(1, ChapterData.count() + 1):
		await _check_same_region(ChapterData.load_number(number))
	await _finish_checks("ANDARES")


func _check_layout() -> void:
	_expect("sala: a atual tem o tamanho dos dados", _chapter.rooms.current == UPSTAIRS)
	_expect("degrau: um caractere serve a duas faces", _in_chapter(Ledge).size() == 2)
	_expect("escadaria: um lance", _in_chapter(Stairway).size() == 1)
	var wells := _in_chapter(Stairwell)
	var ups := wells.filter(func(well: Stairwell) -> bool: return well.goes_up)
	_expect("escada: duas pontas, e uma sobe", wells.size() == 2 and ups.size() == 1)
	var logic := ChapterLogic.new(_bench_data(BENCH))
	_expect("lógica: baú e alvo sem ferramenta", logic.guaranteed({}, 0) == ["A"])
	_expect("lógica: vencível", logic.is_beatable({}, 0))


func _check_stairway() -> void:
	await _go(Vector2i(11, 6))
	await _hold(&"move_up", CLIMB)
	_expect("escadaria: sobe andando, sem a mola", _here().y <= 3)
	await _go(Vector2i(5, 6))
	await _hold(&"move_up", CLIMB)
	_expect("degrau: ao lado dela, a face segura", _here().y == 5)
	await _go(Vector2i(11, 2))
	await _hold(&"move_down", CLIMB)
	_expect("escadaria: desce andando", _here().y >= 5)


func _check_stairwell() -> void:
	var rooms := _chapter.rooms
	# De lado, na altura do meio dela, e por trás, a guarda segura.
	await _place(_center(HOLE_FOOT[0] + Vector2i(-3, -1)) + Vector2(0.0, -12.0))
	await _hold(&"move_right", CLIMB)
	_expect("escada: de lado, a guarda segura, %s" % _here(), _here() == Vector2i(16, 7))
	await _go(HOLE_FOOT[0] + Vector2i(0, -4))
	await _hold(&"move_down", CLIMB)
	var kept_out := _here().y < HOLE_FOOT[0].y - 2 or _here().x < HOLE_FOOT[0].x
	_expect("escada: por trás também, %s" % _here(), kept_out and rooms.current == UPSTAIRS)
	for side: int in 2:
		await _go(HOLE_FOOT[side])
		Input.action_press(&"move_up")
		await _frames(PASSAGE)
		_release_all()
		_expect("escada: chega ao pé da outra ponta, %s" % _here(), _here() == CLIMB_FOOT[side])
	await _go(HOLE_FOOT[0])
	Input.action_press(&"move_up")
	await _frames(PASSAGE)
	_expect("escada: a sala é a de baixo", rooms.current == DOWNSTAIRS)
	_expect("escada: o jogo volta a correr", not get_tree().paused)
	await _frames(PASSAGE)
	_expect("escada: com o botão segurado, não volta", rooms.current == DOWNSTAIRS)
	_release_all()
	await _frames(4)
	await _hold(&"move_up", 8)
	await _frames(PASSAGE)
	_expect("escada: apertando de novo, volta, %s" % _here(), _here() == HOLE_FOOT[0])
	_expect("escada: sai virado para o sul", _player.facing == Vector2.DOWN)


## Quem chega à escada voando entra nela, e sai na outra ponta com as patas no chão. Quem pula
## contra ela, não.
func _check_flown_stairs() -> void:
	_player.give_item(Item.Id.EARS)
	Loadout.assign(&"item_a", Item.Id.EARS)
	await _go(HOLE_FOOT[0])
	await _hold(&"item_a", 2)
	_expect("escada, voando: ele voa ao pé dela", _player.belt.is_flying())
	Input.action_press(&"move_up")
	await _frames(PASSAGE)
	_release_all()
	_expect("escada, voando: leva à outra ponta, %s" % _here(), _here() == CLIMB_FOOT[0])
	await _frames(CLIMB)
	_expect("escada, voando: chega de patas no chão", not _player.is_floating())


func _check_fall() -> void:
	await _go(Vector2i(9, 8))
	_player.invulnerable = false
	var health := _player.health
	Input.action_press(&"move_right")
	for _i: int in PASSAGE:
		await _frames(1)
		if _falling():
			break
	_release_all()
	_expect("queda: o buraco engole", _falling())
	await _frames(Player.FALL_TICKS + PASSAGE)
	_expect("queda: cai no andar de baixo", _chapter.rooms.current == DOWNSTAIRS)
	_expect("queda: embaixo do buraco", _here() == Vector2i(33, 4))
	_expect("queda: sem perder vida", _player.health == health)
	_expect("queda: volta a andar", _player.state == Player.State.WALK)
	_expect("queda: pousa", not _player.is_airborne())


## Quem pousa andando para dentro de um buraco comum volta para onde pousou, e não para o
## andar de cima.
func _check_second_fall() -> void:
	await _go(Vector2i(13, 6))
	Input.action_press(&"move_down")
	for _i: int in PASSAGE:
		await _frames(1)
		if _falling():
			break
	_release_all()
	Input.action_press(&"move_right")
	var falls := 1
	for _i: int in 4 * PASSAGE:
		var was := _falling()
		await _frames(1)
		if _falling() and not was:
			falls += 1
			_release_all()
	_expect("queda dupla: cai de novo ao pousar", falls == 2)
	_expect("queda dupla: volta ao andar de baixo, %s" % _here(), _here() == Vector2i(35, 3))


## Quem o vento leva para o buraco volta para fora da faixa. Na última casa em que pisou,
## ele seria levado de novo, sem parar, até perder a vida toda. Durante a queda, nem o
## vento o arrasta nem um golpe o tira dela.
func _check_windy_fall() -> void:
	await _go(Vector2i(31, 5))
	_player.invulnerable = false
	var health := _player.health
	await _hold(&"move_down", 18)
	for _i: int in PASSAGE:
		await _frames(1)
		if _falling():
			break
	_expect("vento: leva o Giorgino para o buraco", _falling())
	var at := _player.global_position
	await _frames(4)
	_player.take_hit(2, Vector2.LEFT)
	_expect("queda: o vento não o arrasta", _player.global_position == at)
	_expect("queda: o golpe não o tira dela", _falling() and _player.health == health)
	await _frames(Player.FALL_TICKS)
	_expect("vento: volta para fora da faixa, %s" % _here(), _here() == Vector2i(31, 6))
	_expect("vento: só a queda custa vida", _player.health == health - _player.hole_damage)
	_player.invulnerable = true


func _check_bone() -> void:
	await _go(HOLE_FOOT[0], Vector2.RIGHT)
	Boomerang.throw_from(_player)
	_expect("frisbee: no ar", _bone() != null)
	Input.action_press(&"move_up")
	await _frames(PASSAGE)
	_release_all()
	_expect("frisbee: mudou de andar", _chapter.rooms.current == DOWNSTAIRS)
	_expect("frisbee: chega na mão", _bone() == null)


func _check_fire_over_hole() -> void:
	await _go(Vector2i(9, 7), Vector2.RIGHT)
	_player.give_item(Item.Id.FIRE)
	await _hold(&"item_y", 2)
	var fires := get_tree().get_nodes_in_group("fireballs")
	_expect("fogo: a bola sai", fires.size() == 1)
	var reached := 0.0
	while not get_tree().get_nodes_in_group("fireballs").is_empty():
		reached = (get_tree().get_nodes_in_group("fireballs")[0] as Node2D).global_position.x
		await _frames(1)
	var far := ChapterMap.cell_of(Vector2(reached, 0.0)).x
	_expect("fogo: passa por cima do buraco, até a casa %d" % far, far > 13)


## Quem entra numa escada pela direita da tela sai pela direita, para não se procurar do outro
## lado (Marcelo, 2026-12-27). Vale para as duas pontas de cada uma.
func _check_same_region(data: ChapterData) -> void:
	if data.ways_down.is_empty():
		return
	await _open_chapter(data)
	_player.invulnerable = true
	_remove_enemies()
	for well: Stairwell in _in_chapter(Stairwell):
		await _place(
			well.global_position + Vector2(0.0, ChapterMap.TILE / 2.0), Vector2.UP, PASSAGE
		)
		var from := _on_screen()
		Input.action_press(&"move_up")
		await _frames(PASSAGE)
		_release_all()
		var to := _on_screen()
		var other_side := (from - Vector2(0.5, 0.5)) * (to - Vector2(0.5, 0.5))
		var away := (to - from).abs()
		var same := (
			(other_side.x >= 0.0 or away.x <= SAME_REGION)
			and (other_side.y >= 0.0 or away.y <= SAME_REGION)
		)
		var name_of := ChapterData.name_of(data.number)
		var spots := "%.2v e %.2v" % [from, to]
		_expect("%s: a escada não muda de lado na tela, %s" % [name_of, spots], same)
	_chapter.queue_free()


## Onde ele está na tela, de 0 a 1, com duas casas decimais.
func _on_screen() -> Vector2:
	var camera := get_viewport().get_camera_2d().get_screen_center_position()
	var spot := (_player.global_position - camera) / Stage.SCREEN + Vector2(0.5, 0.5)
	return spot.snapped(Vector2(0.01, 0.01))
