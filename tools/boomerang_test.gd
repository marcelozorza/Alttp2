extends PlayTest
## Teste do frisbee (items/boomerang.gd), rodado pelo Godot sem tela,
## junto com o teste de fumaça (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/boomerang_test.tscn
##
## Abre a bancada do frisbee (tools/bench/boomerang_bench_data.gd), que não faz
## parte do jogo, e joga o frisbee pelo botão, como o jogador faria. Cada
## conferência imprime uma linha, e a última diz quantas falharam. Não muda
## nada no projeto.

const BENCH := "res://tools/bench/boomerang_bench_data.gd"
## Botão em que o teste põe o frisbee.
const BUTTON := &"item_a"
## Quadros de espera pelo frisbee antes de desistir.
const FLIGHT_LIMIT := 240


func _run() -> void:
	await _open_bench(BENCH)
	_expect("a bancada abre", _player != null)
	_expect("o Giorgino tem o frisbee", _player.has_tool(Item.Id.BOOMERANG))
	Loadout.assign(BUTTON, Item.Id.BOOMERANG)
	_player.invulnerable = true
	await _check_bell()
	await _check_barrier()
	await _check_door_bell()
	await _check_torches()
	await _check_stun()
	await _check_bone_drop()
	await _check_plate()
	await _finish_checks("BUMERANGUE")


## Joga o frisbee pelo botão. Devolve o frisbee, ou null se nenhum saiu.
func _throw() -> Boomerang:
	await _hold(BUTTON, 2)
	return _bone()


## Espera o frisbee voltar à mão. Devolve falso se o tempo acabar.
func _wait_return() -> bool:
	for _i: int in FLIGHT_LIMIT:
		if _bone() == null:
			return true
		await get_tree().physics_frame
	return false


## O guizo fica do outro lado do chão de gelo, a seis casas.
func _check_bell() -> void:
	var screen := Vector2i(0, 0)
	await _go(Vector2i(3, 4), Vector2.RIGHT)
	var bell: JingleBell = _in_screen(screen, JingleBell)[0]
	_expect(
		"guizo: barreira azul fechada no início", _all_open(screen, ChapterMap.Block.BARRIER, false)
	)
	var bone := await _throw()
	_expect("osso: sai pelo botão", bone != null)
	var second := await _throw()
	_expect("osso: só um de cada vez", second == bone)
	var returned := await _wait_return()
	_expect("osso: volta à mão", returned)
	_expect("guizo: o frisbee aciona de longe, por cima do gelo", bell.lit)
	_expect("guizo: troca uma vez só por lance", _all_open(screen, ChapterMap.Block.BARRIER))


## Com a barreira fechada, o frisbee bate nela e volta.
func _check_barrier() -> void:
	var screen := Vector2i(0, 0)
	var bell: JingleBell = _in_screen(screen, JingleBell)[0]
	bell.take_hit(1, Vector2.UP, Hit.Kind.SWORD)
	await _frames(40)
	_expect("barreira: fechada de novo", _all_open(screen, ChapterMap.Block.BARRIER, false))
	await _go(Vector2i(14, 4), Vector2.RIGHT)
	var bone := await _throw()
	var farthest := 0.0
	while is_instance_valid(bone):
		farthest = maxf(farthest, bone.global_position.x)
		await get_tree().physics_frame
	var face := 18.0 * TILE
	print("  barreira: o frisbee chega a x=%d, a barreira começa em x=%d" % [farthest, face])
	_expect("barreira: é sólida para o frisbee", farthest > 15.0 * TILE and farthest < face)


func _check_door_bell() -> void:
	var screen := Vector2i(1, 0)
	var bell: DoorBell = _in_screen(screen, DoorBell)[0]
	bell.take_hit(1, Vector2.RIGHT, Hit.Kind.FIRE)
	bell.take_hit(1, Vector2.RIGHT, Hit.Kind.BLAST)
	_expect("guizo roxo: a chama e a bomba não o tocam", not bell.held)
	_expect(
		"guizo roxo: a porta segue fechada", _all_open(screen, ChapterMap.Block.EYE_DOOR, false)
	)
	await _go(Vector2i(25, 2), Vector2.RIGHT)
	await _throw()
	await _wait_return()
	await _frames(30)
	_expect("guizo roxo: o frisbee o toca", bell.held)
	_expect("guizo roxo: a porta dele abre", _all_open(screen, ChapterMap.Block.EYE_DOOR))
	var other := DoorBell.new()
	bell.add_sibling(other)
	other.take_hit(1, Vector2.RIGHT)
	_expect("guizo roxo: a espada o toca", other.held)
	other.queue_free()


## O frisbee passa por cima da pira acesa sem pegar fogo: não acende a apagada, na mesma linha,
## nem o pavio de uma bomba.
func _check_torches() -> void:
	var screen := Vector2i(2, 0)
	var torches := _in_screen(screen, TimedTorch)
	torches.sort_custom(func(a: Node2D, b: Node2D) -> bool: return a.position.x < b.position.x)
	var first: TimedTorch = torches[0]
	var second: TimedTorch = torches[1]
	await _go(Vector2i(42, 4), Vector2.RIGHT)
	await _hold(&"item_y", 2)
	await _frames(20)
	_expect("tochas: a chama acende só a primeira", first.lit and not second.lit)
	var bomb := Bomb.new()
	_player.get_parent().add_child(bomb)
	bomb.global_position = _center(Vector2i(47, 4))
	var start := Clock.tick
	var bone := await _throw()
	var farthest := 0.0
	while is_instance_valid(bone):
		farthest = maxf(farthest, bone.global_position.x)
		await get_tree().physics_frame
	_expect("tochas: o frisbee passa por cima da acesa", farthest > first.global_position.x)
	_expect("tochas: e não leva o fogo à apagada", not second.lit)
	while is_instance_valid(bomb) and Clock.tick - start < 120:
		await get_tree().physics_frame
	var fuse := Clock.tick - start
	print("  bomba: explode %d ticks depois do lance" % fuse)
	_expect("bomba: nem ao pavio dela", fuse >= GameMath.ticks(1.4))


func _check_stun() -> void:
	var screen := Vector2i(3, 0)
	var enemy: Enemy = _in_screen(screen, Enemy)[0]
	await _go(Vector2i(63, 4), Vector2.RIGHT)
	await _throw()
	var stunned := false
	for _i: int in 60:
		if enemy.is_stunned():
			stunned = true
			break
		await get_tree().physics_frame
	_expect("atordoa: o frisbee para o inimigo", stunned)
	_expect("atordoa: sem dano", enemy.health == enemy.max_health)
	var from := enemy.global_position
	await _frames(60)
	_expect("atordoa: segue parado depois de 1 s", enemy.is_stunned())
	var moved := enemy.global_position.distance_to(from)
	print("  atordoa: o inimigo se move %d pixels em 1 s" % moved)
	_expect("atordoa: não anda", moved < 8.0)
	await _frames(50)
	_expect("atordoa: passa em 1,5 s", not enemy.is_stunned())
	await _wait_return()
	var guard := 0
	while not enemy.is_dead() and guard < 60:
		enemy.take_hit(5, Vector2.DOWN, Hit.Kind.BLAST)
		await _frames(2)
		guard += 1


## O frisbee traz o ossinho de vida que encostar.
func _check_bone_drop() -> void:
	for node: Node in get_tree().get_nodes_in_group("bone_drops"):
		node.queue_free()
	await _go(Vector2i(63, 4), Vector2.RIGHT)
	var drop := BoneDrop.new()
	FloorEffects.of(self).add_child(drop)
	drop.global_position = _center(Vector2i(68, 4))
	_player.health = _player.max_health - 2
	await _frames(2)
	await _throw()
	await _wait_return()
	await _frames(4)
	_expect("ossinho: o frisbee traz e o Giorgino pega", _player.health == _player.max_health)
	_expect("ossinho: some depois de pego", not is_instance_valid(drop))


## O frisbee passa por cima da placa da ilha e a liga de longe: a grade verde
## abre e fecha de novo depois do tempo da placa.
func _check_plate() -> void:
	var screen := Vector2i(3, 0)
	_expect(
		"placa: a grade verde começa fechada", _all_open(screen, ChapterMap.Block.TIMED_GATE, false)
	)
	await _go(Vector2i(63, 7), Vector2.RIGHT)
	await _throw()
	var opened := false
	for _i: int in 60:
		opened = opened or _all_open(screen, ChapterMap.Block.TIMED_GATE)
		await get_tree().physics_frame
	_expect("placa: o frisbee liga a placa da ilha", opened)
	await _wait_return()
	await _frames(240)
	_expect("placa: a grade fecha de novo", _all_open(screen, ChapterMap.Block.TIMED_GATE, false))
