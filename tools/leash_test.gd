extends PlayTest
## Teste da guia retrátil (items/leash.gd), rodado pelo Godot sem tela junto
## com o teste de fumaça (tools/run_smoke_test.sh), no modelo de
## tools/mechanics_test.gd:
##
##     godot --headless --fixed-fps 60 --path . res://tools/leash_test.tscn
##
## Abre a bancada da guia (tools/bench/leash_bench_data.gd), que não faz parte
## do jogo, e lança a guia pelo botão, como o jogador faria. Cada conferência
## imprime uma linha, e a última diz quantas falharam. Não muda nada no
## projeto.

const BENCH := "res://tools/bench/leash_bench_data.gd"
## Botão em que o teste põe a guia.
const SLOT := &"item_a"
## Quadros de espera pela volta da guia antes de desistir.
const LEASH_LIMIT := 180

## Maior floating_sources visto durante o último lançamento.
var _most_floating := 0


func _run() -> void:
	await _open_bench(BENCH)
	_expect("a bancada da guia abre", _player != null and _player.has_tool(Item.Id.LEASH))
	Loadout.assign(SLOT, Item.Id.LEASH)
	await _check_stake()
	await _check_miss()
	await _check_bone()
	await _check_block()
	await _check_crush()
	await _check_timed_gate()
	await _finish_checks("GUIA")


## Lança a guia pelo botão e espera ela voltar. Devolve os quadros que ela
## ficou fora, ou -1 se não voltou.
func _throw() -> int:
	_most_floating = 0
	Input.action_press(SLOT)
	await _frames(2)
	Input.action_release(SLOT)
	if not Leash.is_out(_player):
		return -1
	for frame: int in LEASH_LIMIT:
		_most_floating = maxi(_most_floating, _player.floating_sources)
		if not Leash.is_out(_player):
			return frame
		await _frames(1)
	return -1


func _gate_open(cell: Vector2i) -> bool:
	var door := _chapter.obstacle_at(_chapter.map.tile(cell)) as MechDoor
	return door != null and door.open


## A estaca fica em (15, 3). Lançada de 6 casas, a guia prende e puxa o
## Giorgino até a casa ao lado, flutuando só durante o puxão.
func _check_stake() -> void:
	await _go(Vector2i(9, 3), Vector2.RIGHT)
	var frames := await _throw()
	var arrived := _player.global_position.distance_to(_center(Vector2i(14, 3)))
	print("  estaca: %d ticks com a guia fora, a %.1f px da casa" % [frames, arrived])
	_expect("estaca: o Giorgino chega à casa ao lado dela", frames > 0 and arrived < 1.0)
	_expect("estaca: flutua durante o puxão", _most_floating == 1)
	_expect("estaca: floating_sources volta a 0 no fim", _player.floating_sources == 0)


## No corredor vazio, a guia vai até o alcance e volta, e nada muda.
func _check_miss() -> void:
	await _go(Vector2i(4, 7), Vector2.RIGHT)
	var block: HeavyBlock = _in_chapter(HeavyBlock)[0]
	var block_from := block.global_position
	var from := _player.global_position
	var frames := await _throw()
	print("  sem alvo: %d ticks com a guia fora" % frames)
	_expect("sem alvo: a guia volta", frames >= Leash.OUT_TICKS * 2 - 2)
	_expect(
		"sem alvo: nada muda",
		(
			_player.global_position.distance_to(from) < 0.5
			and block.global_position == block_from
			and _player.floating_sources == 0
		)
	)
	await _go(Vector2i(4, 7), Vector2.RIGHT)
	var moved := _player.global_position
	Input.action_press(SLOT)
	await _frames(2)
	Input.action_release(SLOT)
	Input.action_press(&"move_down")
	await _frames(10)
	var still := Leash.is_out(_player) and _player.global_position.distance_to(moved) < 0.5
	Input.action_release(&"move_down")
	await _frames(40)
	_expect("com a guia fora, o Giorgino não anda", still)


## Um ossinho solto a 4 casas vem com a guia, e o Giorgino o pega.
func _check_bone() -> void:
	await _go(Vector2i(4, 8), Vector2.RIGHT)
	_player.health = 1
	var bone := BoneDrop.new()
	bone.position = _center(Vector2i(8, 8))
	FloorEffects.of(self).add_child(bone)
	await _frames(30)
	await _throw()
	await _frames(2)
	_expect("ossinho: trazido pela guia", not is_instance_valid(bone) and _player.health > 1)
	_player.health = _player.max_health


## O bloco pesado em (29, 2), no trilho até o interruptor em (23, 2). Puxado
## de 3 casas, tomba uma casa para o Giorgino.
func _check_block() -> void:
	await _go(Vector2i(26, 2), Vector2.RIGHT)
	var block: HeavyBlock = _in_chapter(HeavyBlock)[0]
	var before := _block_cell(block)
	await _throw()
	await _frames(HeavyBlock.TUMBLE_TICKS + 10)
	print("  bloco: de %s para %s" % [before, _block_cell(block)])
	_expect(
		"bloco: a guia puxa o bloco pesado uma casa",
		before == Vector2i(29, 2) and _block_cell(block) == Vector2i(28, 2)
	)


## O bloco, agora em (28, 2), não tomba para cima do Giorgino com a parede de (30, 2)
## atrás dele: ele ficaria dentro dela para sempre. Com lugar atrás, o bloco vem e o
## empurra.
func _check_crush() -> void:
	var block: HeavyBlock = _in_chapter(HeavyBlock)[0]
	await _go(Vector2i(29, 2), Vector2.LEFT)
	await _throw()
	await _frames(HeavyBlock.TUMBLE_TICKS + 10)
	_expect("bloco: não esmaga quem puxa contra a parede", _block_cell(block) == Vector2i(28, 2))
	await _go(Vector2i(27, 2), Vector2.RIGHT)
	await _throw()
	await _frames(HeavyBlock.TUMBLE_TICKS + 10)
	_expect(
		"bloco: com lugar atrás, vem e empurra quem puxa",
		_block_cell(block) == Vector2i(27, 2) and _here() == Vector2i(26, 2)
	)


## A grade verde em (50, 4), a placa em (46, 6), do lado de quem lança, e a
## estaca em (55, 4). Com a grade aberta, a guia lançada de 7 casas puxa o
## Giorgino por ela. Com a grade fechada, a guia bate nela e volta.
func _check_timed_gate() -> void:
	await _go(Vector2i(46, 6), Vector2.RIGHT)
	_expect("grade: a placa abre a grade verde", _gate_open(Vector2i(50, 4)))
	await _go(Vector2i(48, 4), Vector2.RIGHT)
	var frames := await _throw()
	var arrived := _player.global_position.distance_to(_center(Vector2i(54, 4)))
	print("  grade: %d ticks com a guia fora, a %.1f px da casa" % [frames, arrived])
	_expect("grade: o puxão passa pela grade de tempo aberta", frames > 0 and arrived < 1.0)
	_expect("grade: floating_sources volta a 0", _player.floating_sources == 0)
	await _go(Vector2i(48, 4), Vector2.RIGHT)
	await _frames(GameMath.ticks(4.5))
	var closed := not _gate_open(Vector2i(50, 4))
	await _throw()
	var stayed := _player.global_position.distance_to(_center(Vector2i(48, 4))) < 0.5
	_expect("grade: fechada, a guia bate nela e volta", closed and stayed)


func _block_cell(block: HeavyBlock) -> Vector2i:
	return ChapterMap.cell_of(block.global_position - Vector2(0.0, HeavyBlock.CENTER_HEIGHT))
