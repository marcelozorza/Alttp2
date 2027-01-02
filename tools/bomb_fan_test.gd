extends PlayTest
## Medidas da bomba levada pelo sopro da ventarola, para desenhar as salas de "empurrar a
## bomba com o leque" (pedido de Marcelo em 2026-12-26). Rodado pelo Godot sem tela:
##
##     godot --headless --fixed-fps 60 --path . res://tools/bomb_fan_test.tscn
##
## Abre a bancada tools/bench/bomb_fan_bench_data.gd, põe a bomba no botão X e a ventarola
## no A e joga só pelos botões, como o jogador faria. As linhas com dois espaços são medidas,
## e a última diz quantas conferências falharam. Não muda nada no projeto.

const BENCH := "res://tools/bench/bomb_fan_bench_data.gd"
const BOMB_BUTTON := &"item_x"
const FAN_BUTTON := &"item_a"
## Quadros de espera que cobrem o descanso do sopro mais longo.
const RELOAD := 70

## O que aconteceu com a última bomba acompanhada: onde sumiu, em quantos ticks, e se caiu
## no buraco (sumiu antes do fim do pavio).
var _end := Vector2.ZERO
var _life := 0
var _fell := false


func _run() -> void:
	Loadout.assign(BOMB_BUTTON, Item.Id.BOMB)
	Loadout.assign(FAN_BUTTON, Item.Id.FAN)
	await _open_bench(BENCH)
	_expect("a bancada abre com a bomba e a ventarola", _player != null)
	_player.invulnerable = true
	_player.belt.max_bombs = 1
	await _check_reach()
	await _check_kick()
	await _check_turn()
	await _check_pit_and_railing()
	await _check_crosswind()
	await _check_bridge()
	await _check_ice()
	await _finish_checks("BOMBA NO SOPRO")


## Põe o personagem no meio de uma casa do mapa, virado para facing, com o sopro descansado.
func _stand(cell: Vector2i, facing: Vector2) -> void:
	await _place(_center(cell), facing, RELOAD)


## Solta a bomba e devolve ela.
func _drop() -> Bomb:
	while _player.belt.charges_left(Item.Id.BOMB) < 1:
		await _frames(1)
	await _hold(BOMB_BUTTON, 2)
	return get_tree().get_first_node_in_group("bombs") as Bomb


## Acompanha a bomba até ela sumir, apertando os botões de held enquanto ela existe, até
## hold_ticks quadros.
func _follow(bomb: Bomb, held: Array[StringName] = [], hold_ticks := 200) -> void:
	var fuse := GameMath.ticks(bomb.fuse_time)
	var born: int = bomb.get("_spawn_tick")
	for action: StringName in held:
		Input.action_press(action)
	var ticks := 0
	while is_instance_valid(bomb) and bomb.is_in_group("bombs"):
		_end = bomb.global_position
		await _frames(1)
		ticks += 1
		if ticks == hold_ticks:
			_release_all()
	_release_all()
	_life = Clock.tick - born
	_fell = _life < fuse - 1
	await _frames(20)


func _tiles(from: Vector2, to: Vector2) -> float:
	return snappedf(from.distance_to(to) / TILE, 0.1)


## Até onde o sopro leva a bomba antes de ela estourar, no chão livre.
func _check_reach() -> void:
	await _stand(Vector2i(4, 4), Vector2.RIGHT)
	var bomb := await _drop()
	var from := bomb.global_position
	await _follow(bomb)
	print("  parada, sem sopro: a bomba anda %s casas" % _tiles(from, _end))
	await _stand(Vector2i(4, 4), Vector2.RIGHT)
	bomb = await _drop()
	from = bomb.global_position
	var player_from := _player.global_position
	await _follow(bomb, [FAN_BUTTON])
	var player_moved := _tiles(player_from, _player.global_position)
	var reach := _tiles(from, _end)
	print("  sopro parado: %s casas em %d ticks (Giorgino andou %s)" % [reach, _life, player_moved])
	_expect("sopro parado: a bomba vai mais de 4 casas antes de estourar", reach > 4.0)
	await _stand(Vector2i(4, 6), Vector2.RIGHT)
	bomb = await _drop()
	from = bomb.global_position
	await _follow(bomb, [FAN_BUTTON, &"move_right"])
	reach = _tiles(from, _end)
	print("  sopro andando atrás: %s casas em %d ticks" % [reach, _life])
	_expect("sopro andando atrás: a bomba vai mais de 6 casas", reach > 6.0)


## O chute da espada, para comparar.
func _check_kick() -> void:
	await _stand(Vector2i(4, 2), Vector2.RIGHT)
	var bomb := await _drop()
	var from := bomb.global_position
	await _frames(6)
	await _hold(&"attack", 2)
	await _follow(bomb)
	print("  chute da espada: %s casas" % _tiles(from, _end))


## Solta a bomba virado para cima e a chuta com a espada.
func _kick_from(cell: Vector2i) -> void:
	await _stand(cell, Vector2.UP)
	var bomb := await _drop()
	await _frames(6)
	await _hold(&"attack", 2)
	await _follow(bomb)


## Dois sopros em curva: para a direita, depois para cima, com o descanso no meio.
func _check_turn() -> void:
	await _stand(Vector2i(4, 7), Vector2.RIGHT)
	var bomb := await _drop()
	var from := bomb.global_position
	var born := Clock.tick
	await _hold(FAN_BUTTON, 20)
	# Corre para baixo da bomba e vira para cima.
	var under := Vector2.ZERO
	var ticks := 0
	while is_instance_valid(bomb) and ticks < 40:
		under = bomb.global_position + Vector2(0.0, 30.0)
		if _player.global_position.distance_to(under) < 6.0:
			break
		_head_to(under)
		await _frames(1)
		ticks += 1
	_release_all()
	await _hold(&"move_up", 1)
	var turn_at := bomb.global_position if is_instance_valid(bomb) else _end
	print(
		(
			"  curva: o Giorgino chega embaixo da bomba %d ticks depois de soltá-la"
			% (Clock.tick - born)
		)
	)
	if not is_instance_valid(bomb):
		_expect("curva: a bomba ainda está lá", false)
		return
	await _follow(bomb, [FAN_BUTTON])
	var first := _tiles(from, turn_at)
	var second := snappedf((turn_at.y - _end.y) / TILE, 0.1)
	print("  curva: %s casas para a direita e %s para cima" % [first, second])
	_expect("curva: dois sopros levam a bomba pelo canto", second > 1.5)


## A bomba soprada cai no buraco e para no gradil. A explosão passa por cima de uma casa de
## gradil, não de duas.
func _check_pit_and_railing() -> void:
	await _stand(Vector2i(26, 2), Vector2.RIGHT)
	var bomb := await _drop()
	await _follow(bomb, [FAN_BUTTON])
	print("  buraco: a bomba some em %d ticks, em %s" % [_life, ChapterMap.cell_of(_end)])
	_expect(
		"buraco: a bomba soprada cai e não passa", _fell and _end.x < _center(Vector2i(31, 2)).x
	)
	await _stand(Vector2i(29, 6), Vector2.RIGHT)
	bomb = await _drop()
	await _follow(bomb)
	_expect(
		"gradil de uma casa: a bomba solta à mão, encostada, abre a parede",
		_chapter.block_cleared("1")
	)
	await _stand(Vector2i(25, 8), Vector2.RIGHT)
	bomb = await _drop()
	await _follow(bomb, [FAN_BUTTON])
	print("  gradil: a bomba soprada para em x=%d (gradil começa em %d)" % [_end.x, 29 * TILE])
	_expect("gradil: a bomba soprada para antes dele", _end.x < 29 * TILE)
	_expect(
		"gradil de duas casas: a explosão não alcança a parede", not _chapter.block_cleared("2")
	)


## Vento de três fileiras correndo ao pé da parede rachada. A bomba solta em qualquer lugar de
## onde a explosão alcançaria a parede é levada. Fora do vento, a explosão não alcança.
func _check_crosswind() -> void:
	for spot: Array in [[Vector2i(51, 4), Vector2.UP], [Vector2i(51, 5), Vector2.RIGHT]]:
		# No vento ele é levado: solta a bomba logo depois de chegar.
		await _place(_center(spot[0]), spot[1], 2)
		var bomb := await _drop()
		var from := bomb.global_position
		await _follow(bomb)
		print(
			(
				"  vento de lado: solta na fileira %d, é levada %s casas"
				% [spot[0].y, _tiles(from, _end)]
			)
		)
	_expect("vento de lado: solta no vento, não abre", not _chapter.block_cleared("3"))
	await _stand(Vector2i(51, 7), Vector2.RIGHT)
	await _follow(await _drop())
	_expect(
		"vento de lado: solta fora do vento, a explosão não alcança",
		not _chapter.block_cleared("3")
	)
	await _kick_from(Vector2i(51, 7))
	print("  vento de lado: chutada, some em %s" % ChapterMap.cell_of(_end))
	_expect("vento de lado: chutada contra a parede, não abre", not _chapter.block_cleared("3"))
	await _stand(Vector2i(51, 7), Vector2.UP)
	var blown := await _drop()
	var start := blown.global_position
	await _follow(blown, [FAN_BUTTON])
	print("  vento de lado: soprada, a bomba vai de %s a %s" % [start, _end])
	_expect("vento de lado: o sopro vence o vento e abre a parede", _chapter.block_cleared("3"))


## A ponte de uma casa sobre o buraco, no vento de través.
func _check_bridge() -> void:
	await _stand(Vector2i(69, 5), Vector2.UP)
	var bomb := await _drop()
	await _follow(bomb)
	print("  ponte: solta no vento, some em %d ticks em %s" % [_life, ChapterMap.cell_of(_end)])
	_expect("ponte: solta no vento, cai no buraco", _fell)
	await _kick_from(Vector2i(69, 6))
	print("  ponte: chutada, some em %d ticks em %s" % [_life, ChapterMap.cell_of(_end)])
	_expect("ponte: chutada pela ponte, cai no vento", _fell and not _chapter.block_cleared("4"))
	await _stand(Vector2i(69, 6), Vector2.UP)
	bomb = await _drop()
	await _follow(bomb, [FAN_BUTTON])
	print("  ponte: soprada, some em %d ticks em %s" % [_life, ChapterMap.cell_of(_end)])
	_expect("ponte: soprada pela ponte, abre a parede do fim", _chapter.block_cleared("4"))


## No gelo o sopro empurra o Giorgino para trás. Com o buraco atrás, ele cai, menos de costas
## na coluna.
func _check_ice() -> void:
	await _stand(Vector2i(87, 6), Vector2.UP)
	var player_from := _player.global_position
	var bomb := await _drop()
	var fell := await _follow_falling(bomb)
	print("  gelo sem a coluna atrás: caiu=%s, abriu=%s" % [fell, _chapter.block_cleared("5")])
	_expect("gelo: soprando sem nada atrás, o Giorgino cai no buraco", fell)
	await _stand(Vector2i(90, 6), Vector2.UP)
	player_from = _player.global_position
	bomb = await _drop()
	var from := bomb.global_position
	fell = await _follow_falling(bomb)
	var slid := _tiles(player_from, _player.global_position)
	print(
		(
			"  gelo de costas na coluna: a bomba anda %s casas, o Giorgino recua %s, caiu=%s"
			% [_tiles(from, _end), slid, fell]
		)
	)
	_expect("gelo: de costas na coluna, não cai", not fell)
	_expect("gelo: de costas na coluna, a bomba abre a parede", _chapter.block_cleared("5"))


## Acompanha a bomba soprada e diz se o Giorgino caiu no buraco nesse tempo.
func _follow_falling(bomb: Bomb) -> bool:
	var fell := false
	Input.action_press(FAN_BUTTON)
	while is_instance_valid(bomb) and bomb.is_in_group("bombs"):
		_end = bomb.global_position
		fell = fell or _falling()
		await _frames(1)
	_release_all()
	for _i: int in 40:
		fell = fell or _falling()
		await _frames(1)
	return fell
