extends PlayTest
## Teste das Orelhas x2, do Fogo x3 e da Bomba x3, as três melhorias do castelo final, rodado
## pelo Godot sem tela, junto com o teste de fumaça (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/upgrades_test.tscn
##
## Abre a bancada delas (tools/bench/upgrades_bench_data.gd), que não faz parte do jogo, e usa
## os itens só pelos botões, como o jogador faria. Cada conferência imprime uma linha, as linhas
## com dois espaços são medidas, e a última linha diz quantas falharam. Não muda nada no
## projeto.

const BENCH := "res://tools/bench/upgrades_bench_data.gd"
## Quadros de espera que cobrem a recarga da chama e da bomba.
const RELOAD := 200
## As duas beiras do buraco negro.
const WEST := Vector2i(44, 4)
const EAST := Vector2i(53, 4)


func _run() -> void:
	await _open_bench(BENCH)
	_check_logic()
	_check_grades()
	await _check_two_buttons()
	await _check_palm()
	await _check_old_ways()
	await _check_suction()
	for id: int in [Item.Id.STRONG_EARS, Item.Id.FIERCE_FIRE, Item.Id.HEAVY_BOMB]:
		_player.give_item(id)
	await _check_rocket()
	await _check_rocket_harm()
	await _check_fierce_fire()
	await _check_crossing()
	await _finish_checks("MELHORIAS")


func _count(group: StringName) -> int:
	return get_tree().get_nodes_in_group(group).size()


func _check_logic() -> void:
	var data := _bench_data(BENCH)
	var logic := ChapterLogic.new(data)
	var start := Item.bits(data.starting_tools)
	_expect("lógica: com os três itens nos baús, vence", logic.is_beatable(data.items, start))
	for location: String in data.items:
		var without: Dictionary = data.items.duplicate()
		without[location] = Item.Id.HEART
		var id: int = data.items[location]
		_expect(
			"lógica: sem %s, não vence" % Item.Id.keys()[id], not logic.is_beatable(without, start)
		)


## Os graus vêm em ordem, seja qual for o baú que o Giorgino abre primeiro.
func _check_grades() -> void:
	for base: int in Item.GRADES:
		var grades: Array = Item.GRADES[base]
		var tools := 0
		var shown: Array = []
		for i: int in grades.size():
			tools = Item.collect(tools, grades[-1 - i])
			shown.append(Item.shown(tools, base))
		_expect("graus: %s melhora em ordem" % Item.Id.keys()[base], shown == grades)


## Chama e bomba no mesmo tick saem as duas, cada uma por si. A bola de fogo sai por cima da
## bomba que acabou de cair: o pavio não acende, e ela não explode aos pés dele (2026-12-04).
func _check_two_buttons() -> void:
	Loadout.assign(&"item_y", Item.Id.FIRE)
	Loadout.assign(&"item_x", Item.Id.BOMB)
	await _go(Vector2i(8, 6), Vector2.UP, 30)
	await _tap([&"item_y", &"item_x"])
	_expect("dois botões: a chama e a bomba saem", _count(&"fireballs") + _count(&"bombs") == 2)
	var bomb := get_tree().get_first_node_in_group(&"bombs") as Bomb
	var health := _player.health
	await _frames(30)
	_expect(
		"dois botões: a bola de fogo não acende a bomba aos pés",
		is_instance_valid(bomb) and _player.health == health
	)
	_player.global_position = _center(Vector2i(14, 7))
	await _frames(90)


## A chama sai da palma da pata livre nas quatro direções, também colado à parede. Quem sai dali
## é o desenho: a bola nasce na linha da frente dele, à distância de sempre.
func _check_palm() -> void:
	var walls := {
		Vector2.DOWN: Vector2i(8, 8),
		Vector2.RIGHT: Vector2i(18, 2),
		Vector2.UP: Vector2i(8, 1),
		Vector2.LEFT: Vector2i(1, 7),
	}
	var balls: Array[Array] = []
	var watch := func(node: Node) -> void:
		var ball := node as Fireball
		if ball:
			var drawn := ball.position + ball.from - Vector2(0.0, Fireball.DRAW_HEIGHT)
			balls.append([ball.position - _player.position, drawn - _player.position])
	get_tree().node_added.connect(watch)
	var right := 0
	for way: Vector2 in walls:
		# Encostado: os pés dele têm 24 por 16 pixels, e a casa, 32.
		await _place(_center(walls[way]) + way * Vector2(4.0, 8.0), way, RELOAD)
		balls.clear()
		await _tap([&"item_y"])
		if balls.size() == 1:
			var born: Vector2 = balls[0][0]
			var drawn: Vector2 = balls[0][1]
			if (born - way * 18.0).length() + (drawn - PlayerArt.palm(way)).length() < 0.1:
				right += 1
	get_tree().node_added.disconnect(watch)
	_expect("colado à parede: a chama sai da palma nas quatro direções", right == 4)


## O que a bomba forte e a chama forte não abrem.
func _check_old_ways() -> void:
	var wall := _chapter.obstacle_at("1") as IronWall
	wall.take_hit(1, Vector2.RIGHT, Hit.Kind.STRONG_BLAST)
	wall.take_hit(1, Vector2.RIGHT, Hit.Kind.FIERCE_FIRE)
	_expect("muralha de ferro: a bomba forte e o fogo não abrem", not wall.cleared)
	var ice := _chapter.obstacle_at("2") as EternalIce
	await _go(Vector2i(33, 4), Vector2.RIGHT, RELOAD)
	await _tap([&"item_y"])
	await _frames(90)
	ice.take_hit(1, Vector2.RIGHT, Hit.Kind.HEAVY_BLAST)
	await _frames(EternalIce.HEAT_TICKS + 2)
	_expect("gelo eterno: a chama forte e a explosão não derretem", not ice.cleared)


## O buraco negro suga quem voa com as orelhas comuns e quem pula.
func _check_suction() -> void:
	for way: Array in [["as orelhas comuns", Item.Id.EARS], ["a mola", Item.Id.SPRING]]:
		Loadout.assign(&"item_a", way[1])
		await _go(WEST, Vector2.RIGHT, 30)
		await _tap([&"item_a"])
		_expect("buraco negro: com %s, ele sai do chão" % way[0], _player.is_floating())
		_expect("buraco negro: com %s, é sugado" % way[0], await _falls_east())
		await _frames(80)


## Segura para a direita até ele cair ou chegar ao outro lado.
func _falls_east() -> bool:
	Input.action_press(&"move_right")
	var fell := false
	for _i: int in GameMath.ticks(4.5):
		await _frames(1)
		fell = _falling()
		if fell or _player.global_position.x >= _center(EAST).x:
			break
	_release_all()
	return fell


## A Bomba x3 é a bazuca, no botão da bomba: nada fica no chão, e cada foguete gasta uma carga.
func _check_rocket() -> void:
	var wall := _chapter.obstacle_at("1") as IronWall
	await _go(Vector2i(11, 4), Vector2.RIGHT, RELOAD)
	var health := _player.health
	await _tap([&"item_x"])
	var belt := _player.belt
	_expect("bazuca: o foguete sai voando", _count(&"rockets") == 1 and _count(&"bombs") == 0)
	_expect("bazuca: gasta uma bomba", belt.charges_left(Item.Id.BOMB) == belt.bomb_charges - 1)
	await _frames(60)
	_expect("bazuca: abre a muralha de ferro", wall.cleared)
	_expect("bazuca: a seis casas, ele não se fere", _player.health == health)
	await _go(Vector2i(8, 6), Vector2.UP, 2)
	await _tap([&"item_x"])
	await _frames(50)
	await _tap([&"item_x"])
	_expect(
		"bazuca: sem carga, é negada", _count(&"rockets") == 0 and belt.denied_item == Item.Id.BOMB
	)
	_expect("muralha de ferro: aberta, abre a passagem", _chapter.block_cleared("1"))
	await _frames(100)
	var rubble := wall.get_children().back() as Debris
	_expect(
		"muralha de ferro: o entulho fica no chão e se aquieta",
		rubble != null and not rubble.is_physics_processing()
	)


## Quanto o tiro fere quem o deu, da parede para trás.
func _check_rocket_harm() -> void:
	for gap: int in 4:
		_player.health = _player.max_health
		await _go(Vector2i(8, 1 + gap), Vector2.UP, RELOAD)
		await _tap([&"item_x"])
		await _frames(60)
		var harm := _player.max_health - _player.health
		print("  bazuca: a %d casas da parede, perde %d" % [gap, harm])
		_expect("bazuca: a %d casas da parede" % gap, harm == (1 if gap < 2 else 0))


## O Fogo x3 derrete o gelo grosso na hora e o gelo eterno depois de o esquentar.
func _check_fierce_fire() -> void:
	var thick := _chapter.obstacle_at("3") as ThickIce
	await _go(Vector2i(31, 5), Vector2.DOWN, RELOAD)
	await _tap([&"item_y"])
	await _frames(20)
	_expect("Fogo x3: derrete o gelo grosso", thick.cleared)
	var ice := _chapter.obstacle_at("2") as EternalIce
	await _go(Vector2i(33, 4), Vector2.RIGHT, RELOAD)
	await _tap([&"item_y"])
	await _frames(20)
	_expect("gelo eterno: primeiro esquenta", not ice.cleared)
	await _frames(EternalIce.HEAT_TICKS + EternalIce.ETERNAL_MELT_TICKS)
	_expect("gelo eterno: o Fogo x3 derrete", ice.cleared and _chapter.block_cleared("2"))


## As Orelhas x2 cruzam as oito casas, a maior travessia que o conferidor aceita, nos dois
## sentidos, mais devagar e com sobra de voo.
func _check_crossing() -> void:
	Loadout.assign(&"item_a", Item.Id.EARS)
	await _go(WEST, Vector2.RIGHT, 30)
	var health := _player.health
	await _tap([&"item_a"])
	await _frames(20)
	var ears := _player.belt.ears
	_expect("Orelhas x2: ele voa mais alto", ears._lift > ears.lift_height)
	var started := Clock.tick
	var fell := await _falls_east()
	var seconds := (Clock.tick - started) / 60.0
	var spare := ears.ticks_left() / 60.0
	print("  Orelhas x2: oito casas em %.1f s, com %.1f s de voo de sobra" % [seconds, spare])
	_expect("Orelhas x2: cruzam o buraco negro", not fell and _here() == EAST and spare > 0.3)
	_expect("Orelhas x2: em cima dele, vão mais devagar", seconds > 9.0 * TILE / 144.0 * 1.3)
	await _tap([&"item_a"])
	await _frames(30)
	_expect("Orelhas x2: pousa sem cair", not _falling() and _player.health == health)
