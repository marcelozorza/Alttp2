extends PlayTest
## Teste da perseguição dos inimigos comuns (enemies/pursuit.gd), rodado pelo Godot sem
## tela, junto com o teste de fumaça (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/pursuit_test.tscn
##
## Na bancada (tools/bench/pursuit_bench_data.gd), o Giorgino fica parado e cada inimigo
## tem de chegar a ele: em volta da parede, em volta do buraco, pela passagem em que o
## corpo dele cabe, por cima do buraco se voa, e pela cerca quando ela abre. Quem não tem
## caminho não se joga no buraco: volta ao lugar dele e fica olhando. E ninguém prepara o
## bote com uma parede ou um buraco no meio. A planta de espinhos dá o bote a três casas, chega
## até lá, tira o que tira um golpe pesado, volta ao lugar dela e não cai em buraco. Cada
## conferência imprime uma linha, as linhas com dois espaços são medidas, e a última diz quantas
## falharam. Não muda nada no projeto.

const BENCH := "res://tools/bench/pursuit_bench_data.gd"
## Ticks para o mais lento, a morsa, dar a volta mais longa.
const LIMIT := 900
## Ticks em que quem não tem caminho é observado.
const WATCH := 300
## Ticks em que quem estava preso tem de perceber que a cerca abriu.
const NOTICE := 60
## Distância do lugar dele, em pixels, em que um inimigo conta como de volta.
const AT_HOME := 8.0

## Distância até a qual um inimigo parado conta como quem não sai do lugar.
const STILL := 1.0
## Pontos do golpe pesado, o do ugly, da morsa e do tatu, antes da escala da dungeon.
const HEAVY := 2.0


func _run() -> void:
	await _open_bench(BENCH)
	await _check_arrival("o minion dá a volta na parede", Vector2i(13, 4), Vector2i(8, 4))
	await _check_through_wall()
	await _check_arrival("o ugly dá a volta no buraco", Vector2i(35, 4), Vector2i(25, 4))
	await _check_arrival("a morsa vai pela passagem larga", Vector2i(50, 2), Vector2i(50, 7))
	await _check_island()
	await _check_arrival("o morcego passa por cima do buraco", Vector2i(76, 4), Vector2i(63, 4))
	await _check_fence()
	await _check_snake()
	await _finish_checks("PERSEGUIÇÃO")


## O inimigo que nasce numa casa.
func _born_at(cell: Vector2i) -> Enemy:
	for enemy: Enemy in _in_chapter(Enemy):
		if ChapterMap.cell_of(enemy.home()) == cell:
			return enemy
	return null


## Um tick com o Giorgino preso no lugar, sem apanhar de verdade.
func _stand(point: Vector2) -> void:
	_player.global_position = point
	_player.velocity = Vector2.ZERO
	_player.health = _player.max_health
	await _frames(1)


## Se dá para ir de um ponto a outro em linha reta só por chão liso, conferido pelo mapa.
func _is_open_line(from: Vector2, to: Vector2) -> bool:
	var steps := ceili(from.distance_to(to) / 4.0)
	return range(steps + 1).all(
		func(step: int) -> bool:
			var cell := ChapterMap.cell_of(from.lerp(to, float(step) / steps))
			return _chapter.map.is_plain(cell)
	)


## Espera o inimigo preparar o bote, com o Giorgino parado numa casa. Devolve quantos ticks
## levou, ou -1 se ele caiu ou não chegou.
func _arrival(enemy: Enemy, stand: Vector2i) -> int:
	for tick: int in LIMIT:
		await _stand(_center(stand))
		if enemy.is_dead():
			return -1
		if enemy.get("_state") == Enemy.State.WINDUP:
			return tick
	return -1


func _check_arrival(what: String, born: Vector2i, stand: Vector2i) -> void:
	await _go(stand, Vector2.ZERO, 1)
	var enemy := _born_at(born)
	var ticks := await _arrival(enemy, stand)
	print("  %s: %d ticks" % [what, ticks])
	_expect("%s e chega ao Giorgino" % what, ticks > 0)


## Lado a lado com a parede no meio, o minion está ao alcance do bote e não o dá.
func _check_through_wall() -> void:
	var minion := _born_at(Vector2i(13, 4))
	minion.reset()
	minion.global_position = _center(Vector2i(11, 4))
	var stand := Vector2i(9, 4)
	await _stand(_center(stand))
	var near := minion.global_position.distance_to(_player.global_position) < minion.attack_range
	_expect("parede: o minion começa ao alcance do bote", near)
	var ticks := await _arrival(minion, stand)
	var open := _is_open_line(minion.global_position, _center(stand))
	_expect("parede: ele só prepara o bote do lado de cá", ticks > 0 and open)


## Sem caminho, quem está fora do lugar dele volta, e fica lá olhando para o Giorgino.
func _check_island() -> void:
	var stand := Vector2i(63, 4)
	await _go(stand, Vector2.ZERO, 1)
	var minion := _born_at(Vector2i(69, 4))
	minion.global_position += Vector2(1.0, 1.0) * TILE
	var attacked := false
	for _i: int in WATCH:
		await _stand(_center(stand))
		attacked = attacked or minion.get("_state") == Enemy.State.WINDUP
	_expect("ilha: o minion não se joga no buraco", not minion.is_dead())
	_expect("ilha: nem dá o bote por cima dele", not attacked)
	var away := minion.global_position.distance_to(minion.home())
	_expect("ilha: ele volta ao lugar dele", away < AT_HOME)
	_expect("ilha: e fica olhando", minion.get("_look_direction") == Vector2.LEFT)


## A cerca fechada segura o minion no lugar. Aberta pelo guizo, ele vem por ela, também
## com o Giorgino fora da linha dela, em que só o caminho pelas casas serve.
func _check_fence() -> void:
	var stand := Vector2i(86, 2)
	await _go(stand, Vector2.ZERO, 1)
	var minion := _born_at(Vector2i(93, 4))
	for _i: int in WATCH:
		await _stand(_center(stand))
	var away := minion.global_position.distance_to(minion.home())
	_expect("cerca: fechada, o minion não sai do lugar", away < STILL)
	var bell: JingleBell = _in_screen(Vector2i(4, 0), JingleBell)[0]
	bell.take_hit(1, Vector2.UP, Hit.Kind.SWORD)
	var noticed := 0
	while noticed < WATCH and minion.global_position.distance_to(minion.home()) < STILL:
		await _stand(_center(stand))
		noticed += 1
	_expect("cerca: ele logo percebe que ela abriu", noticed < NOTICE)
	var ticks := await _arrival(minion, stand)
	print("  cerca aberta: percebe em %d ticks e chega em mais %d" % [noticed, ticks])
	_expect("cerca: aberta, ele vem por ela", ticks > 0)


## A planta de espinhos, a cobra, dá o bote a três casas e o alcança a três casas, de qualquer
## lado (pedido de Marcelo em 2026-12-27). Em 2027-01-02 ele pediu que ela machucasse mais, e o
## bote passou de golpe leve a pesado.
func _check_snake() -> void:
	var cell := Vector2i(128, 5)
	await _go(cell + Vector2i(-5, 0), Vector2.ZERO, 1)
	var snake := _born_at(cell)
	var far := await _bite(snake, Vector2(-4.0, 0.0) * TILE)
	_expect("cobra: a quatro casas, só olha", far.is_empty())
	var heavy := ceili(HEAVY * _player.damage_scale)
	for angle: int in [180, 205, 235, 270, 300]:
		var bite := await _bite(snake, Vector2.from_angle(deg_to_rad(angle)) * 3.0 * TILE)
		var what := "cobra: a três casas, em %d graus" % angle
		_expect("%s, dá o bote e acerta" % what, bite.get("hit", false))
		_expect("%s, e tira um golpe pesado" % what, bite.get("cost", 0) == heavy)
		_expect("%s, e volta ao lugar antes do seguinte" % what, bite.get("back", false))
	var missed := await _bite(snake, Vector2(-3.0, 0.0) * TILE, Vector2(-3.0, -2.0) * TILE)
	print("  a cobra vai a %d pixels do lugar dela" % missed["length"])
	_expect("cobra: o bote vai até três casas", absf(missed["length"] - 3.0 * TILE) < 8.0)
	_expect("cobra: quem sai no aviso escapa", not missed["hit"] and missed["back"])
	var brink := await _bite(snake, Vector2(2.0, 0.0) * TILE, Vector2(2.0, -3.0) * TILE)
	_expect("cobra: ela para antes do buraco", not snake.is_dead() and brink["back"])
	var across := await _bite(snake, Vector2(5.2, 0.0) * TILE)
	_expect("cobra: não dá o bote por cima dele", across.is_empty())


## Um bote da cobra com o Giorgino parado a from dela, ou que sai para dodge no aviso. Diz se
## acertou, quanto tirou, até onde ela foi e se voltou ao lugar antes de poder dar outro. Vazio,
## não deu bote.
func _bite(snake: Enemy, from: Vector2, dodge := Vector2.INF) -> Dictionary:
	var ticks := 0
	while snake.get("_state") != Enemy.State.WINDUP:
		await _stand(snake.home() + from)
		ticks += 1
		if ticks > WATCH:
			return {}
	var length := 0.0
	var hit := false
	var cost := 0
	while snake.get("_state") != Enemy.State.APPROACH and not snake.is_dead():
		await _stand(snake.home() + (from if dodge == Vector2.INF else dodge))
		cost = maxi(cost, _player.max_health - _player.health)
		length = maxf(length, snake.global_position.distance_to(snake.home()))
		if snake.get("_state") != Enemy.State.WINDUP:
			hit = hit or snake.get("_lunge_landed")
	var back := snake.global_position.distance_to(snake.home()) < AT_HOME
	return {"hit": hit, "cost": cost, "length": length, "back": back}
