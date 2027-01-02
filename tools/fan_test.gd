extends PlayTest
## Teste da ventarola (items/hand_fan.gd) e dos bloqueios dela, rodado pelo
## Godot sem tela, junto com o teste de fumaça (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/fan_test.tscn
##
## Abre a bancada da ventarola (tools/bench/fan_bench_data.gd), que não faz
## parte do jogo, põe a ventarola no botão A e sopra só pelo botão, como o
## jogador faria. Cada conferência imprime uma linha, as linhas com dois
## espaços são medidas, e a última linha diz quantas falharam. Não muda nada
## no projeto.

const BENCH := "res://tools/bench/fan_bench_data.gd"
const FAN_BUTTON := &"item_a"
## Quadros de espera que cobrem o descanso do sopro mais longo.
const RELOAD := 70


func _run() -> void:
	Loadout.assign(FAN_BUTTON, Item.Id.FAN)
	await _open_bench(BENCH)
	_expect("a bancada abre com a ventarola", _player != null and _player.has_tool(Item.Id.FAN))
	_player.invulnerable = true
	await _check_fire_wall()
	await _check_bomb()
	await _check_fire_patch()
	await _check_walk()
	await _check_limit()
	await _check_pinwheel()
	await _check_ice()
	await _check_enemies()
	await _finish_checks("VENTAROLA")


## Leva o personagem a uma casa de uma tela e espera o descanso do sopro
## passar.
func _stand(screen: Vector2i, cell: Vector2, facing: Vector2) -> void:
	await _place(_spot(screen, cell), facing, RELOAD)


## A parede de fogo fere quem encosta e só apaga com meio segundo de sopro.
func _check_fire_wall() -> void:
	var screen := Vector2i(0, 0)
	var wall := _chapter.obstacle_at("1") as FireWall
	_expect("parede de fogo: está no mapa", wall != null)
	if not wall:
		return
	await _stand(screen, Vector2(16.0, 3.5), Vector2.RIGHT)
	_player.invulnerable = false
	var health := _player.health
	await _hold(&"move_right", 20)
	_expect(
		"parede de fogo: fere e empurra quem encosta",
		_player.health == health - 1 and _player.global_position.x < _spot(screen, Vector2(16, 0)).x
	)
	await _stand(screen, Vector2(13.0, 3.5), Vector2.RIGHT)
	await _hold(&"item_y", 2)
	await _frames(40)
	wall.take_hit(1, Vector2.RIGHT, Hit.Kind.SWORD)
	wall.take_hit(1, Vector2.RIGHT, Hit.Kind.STRONG_FIRE)
	_expect("parede de fogo: a chama e a espada não apagam", not wall.cleared)
	await _hold(FAN_BUTTON, 20)
	_expect("parede de fogo: um sopro curto não apaga", not wall.cleared)
	await _frames(RELOAD)
	await _hold(FAN_BUTTON, 40)
	_expect("parede de fogo: meio segundo de sopro apaga", wall.cleared)
	await _frames(30)
	_expect("parede de fogo: apagada, abre a passagem", _chapter.block_cleared("1"))


func _check_bomb() -> void:
	await _stand(Vector2i(0, 0), Vector2(3.0, 6.0), Vector2.RIGHT)
	await _hold(&"item_x", 2)
	var bomb := get_tree().get_first_node_in_group("bombs") as Bomb
	_expect("bomba: solta", bomb != null)
	if not bomb:
		return
	var from := bomb.global_position.x
	await _hold(FAN_BUTTON, 30)
	var moved := bomb.global_position.x - from
	print("  bomba: %d pixels com meio segundo de sopro" % roundi(moved))
	_expect("bomba: o sopro leva a bomba", moved > 30.0)
	await _frames(90)


func _check_fire_patch() -> void:
	await _stand(Vector2i(0, 0), Vector2(3.0, 2.0), Vector2.RIGHT)
	var patch := FirePatch.new()
	patch.global_position = _player.global_position + Vector2(60.0, 0.0)
	FloorEffects.of(self).add_child(patch)
	await _frames(2)
	await _hold(FAN_BUTTON, 4)
	await _frames(1)
	_expect("fogo no chão: o sopro apaga", not is_instance_valid(patch))


## Soprando, anda à metade da velocidade e a frente fica travada.
func _check_walk() -> void:
	await _stand(Vector2i(0, 0), Vector2(2.0, 7.0), Vector2.RIGHT)
	Input.action_press(FAN_BUTTON)
	await _frames(2)
	Input.action_press(&"move_up")
	await _frames(10)
	var speed := _player.velocity.length()
	var facing := _player.facing
	Input.action_release(&"move_up")
	Input.action_release(FAN_BUTTON)
	print("  andando e soprando: %d px/s" % roundi(speed))
	_expect("soprando: anda à metade da velocidade", is_equal_approx(speed, _player.walk_speed / 2))
	_expect("soprando: a frente fica travada", facing == Vector2.RIGHT)


## O sopro dura até 2 s, e depois o botão é negado no descanso.
func _check_limit() -> void:
	await _stand(Vector2i(0, 0), Vector2(2.0, 7.0), Vector2.RIGHT)
	Input.action_press(FAN_BUTTON)
	await _frames(GameMath.ticks(HandFan.BLOW_TIME) - 5)
	var blowing := HandFan.holds(_player)
	await _frames(10)
	var stopped := not HandFan.holds(_player)
	Input.action_release(FAN_BUTTON)
	await _frames(2)
	await _hold(FAN_BUTTON, 2)
	_expect("sopro: para sozinho depois de 2 s", blowing and stopped)
	_expect(
		"sopro: descansando, o botão é negado",
		not HandFan.holds(_player) and _player.belt.denied_item == Item.Id.FAN
	)


func _check_pinwheel() -> void:
	var screen := Vector2i(1, 0)
	var pinwheel := _in_screen(screen, Pinwheel)[0] as Pinwheel
	_expect("cata-vento: está no mapa", pinwheel != null)
	if not pinwheel:
		return
	await _stand(screen, Vector2(9.0, 4.0), Vector2.UP)
	_expect(
		"cata-vento: porta fechada antes", not _all_open(screen, ChapterMap.Block.PINWHEEL_DOOR)
	)
	_expect("cata-vento: a brisa o gira devagar", await _turned(pinwheel, 30) in range(8, 14))
	await _hold(FAN_BUTTON, 40)
	_expect(
		"cata-vento: sopro curto não abre",
		not pinwheel.held and not _all_open(screen, ChapterMap.Block.PINWHEEL_DOOR)
	)
	await _frames(RELOAD)
	await _hold(FAN_BUTTON, 70)
	await _frames(20)
	_expect(
		"cata-vento: 1 s de sopro trava e abre a porta de vez",
		pinwheel.held and _all_open(screen, ChapterMap.Block.PINWHEEL_DOOR)
	)
	await _frames(RELOAD)
	Input.action_press(FAN_BUTTON)
	_expect("cata-vento: travado, o sopro não o move", await _turned(pinwheel, 40) == 0)
	Input.action_release(FAN_BUTTON)


## Quantos quadros do desenho dele a volta anda em tantos ticks.
func _turned(pinwheel: Pinwheel, ticks: int) -> int:
	var from: float = pinwheel.get("_turn")
	await _frames(ticks)
	return roundi(pinwheel.get("_turn") as float - from)


func _check_ice() -> void:
	var screen := Vector2i(2, 0)
	await _stand(screen, Vector2(6.0, 3.0), Vector2.RIGHT)
	var from := _player.global_position.x
	await _hold(FAN_BUTTON, 40)
	await _frames(20)
	var moved := from - _player.global_position.x
	print("  gelo: o sopro leva o Giorgino %d pixels para trás" % roundi(moved))
	_expect("gelo: soprar empurra o Giorgino para trás", _player.on_ice and moved > 20.0)
	await _stand(screen, Vector2(14.0, 6.0), Vector2.RIGHT)
	from = _player.global_position.x
	await _hold(FAN_BUTTON, 40)
	_expect(
		"fora do gelo: soprar não move o Giorgino", absf(_player.global_position.x - from) < 1.0
	)


## O minion sai do lugar com o sopro e a morsa não. A cabeça deles fica
## desligada, para só o sopro movê-los.
func _check_enemies() -> void:
	var screen := Vector2i(3, 0)
	await _stand(screen, Vector2(12.0, 4.0), Vector2.RIGHT)
	var minion: Enemy
	var walrus: Enemy
	for actor: Node in _chapter.rooms.actors.get(_room_at(screen), []):
		var enemy := actor as Enemy
		if not enemy:
			continue
		enemy.set_physics_process(false)
		if enemy.scene_file_path.ends_with("minion.tscn"):
			minion = enemy
		elif enemy.scene_file_path.ends_with("walrus.tscn"):
			walrus = enemy
	_player.global_position = _spot(screen, Vector2(12.0, 2.0))
	minion.global_position = _player.global_position + Vector2(64.0, 0.0)
	walrus.global_position = _spot(screen, Vector2(14.0, 6.0))
	await _frames(2)
	var minion_from := minion.global_position.x
	await _hold(FAN_BUTTON, 30)
	_expect("minion: o sopro empurra", minion.global_position.x > minion_from + 20.0)
	_player.global_position = _spot(screen, Vector2(12.0, 6.0))
	await _frames(RELOAD)
	var walrus_from := walrus.global_position.x
	await _hold(FAN_BUTTON, 30)
	_expect("morsa: o sopro não empurra", absf(walrus.global_position.x - walrus_from) < 1.0)
