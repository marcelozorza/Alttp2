extends Node
## Teste da Mina Funda, a dungeon 7 (world/mine/mine_data.gd), rodado pelo
## Godot sem tela junto com o teste de fumaça (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/mine_test.tscn
##
## Abre o capítulo 7 (a dungeon de teste -11 até 2026-12-04) com a guia já na
## mão e confere, pelos botões, como o jogador faria, as quatro formas em que
## ela exige a guia e o chefe: o poço do vento (as orelhas não vencem o vento, a guia sim), o bloco
## encostado na parede, a corrida da grade verde, a escadaria de estacas e a
## toupeira de broca, arrancada da parede pela guia e ferida tonta. Confere
## também a lógica do jogo (progression/chapter_logic.gd): sem a guia, a mina
## não é vencível. Cada conferência imprime uma linha, e a última diz quantas
## falharam. Não muda nada no projeto.

const TILE := float(ChapterMap.TILE)
const MOVES: Array[StringName] = [&"move_left", &"move_right", &"move_up", &"move_down"]
const LEASH_SLOT := &"item_a"
const EARS_SLOT := &"item_y"
const REST := 24
const LEASH_LIMIT := 240

var _chapter: Chapter
var _player: Player
var _checks := 0
var _failures := 0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_run.call_deferred()


func _run() -> void:
	RunSettings.chapter = 7
	var data := ChapterData.load_number(7)
	_check_logic(data)
	var tools: Array = data.starting_tools.duplicate()
	tools.append(Item.Id.LEASH)
	data.starting_tools = tools
	_chapter = (load(Flow.CHAPTER_SCENE) as PackedScene).instantiate() as Chapter
	_chapter.data = data
	get_tree().root.add_child(_chapter)
	get_tree().current_scene = _chapter
	await _frames(20)
	_player = _chapter.player()
	_expect("a mina abre com a guia", _player != null and _player.has_tool(Item.Id.LEASH))
	_player.invulnerable = true
	# Os inimigos comuns ficam de fora: um morcego no caminho para o puxão.
	for enemy: Node in _in_chapter(Enemy):
		for list: Array in _chapter.rooms.actors.values():
			list.erase(enemy)
		enemy.queue_free()
	Loadout.assign(LEASH_SLOT, Item.Id.LEASH)
	Loadout.assign(EARS_SLOT, Item.Id.EARS)
	await _check_windy_pit()
	await _check_block()
	await _check_race()
	await _check_stairs()
	await _check_boss()
	print("MINA: %d conferências, %d falhas" % [_checks, _failures])
	Loadout.reset()
	get_tree().root.get_node("Music").get("_player").stop()
	for voice: Node in get_tree().root.get_node("Sfx").get_children():
		(voice as AudioStreamPlayer).stop()
	await _frames(10)
	get_tree().quit()


func _frames(n: int) -> void:
	for _i: int in n:
		await get_tree().physics_frame


func _expect(what: String, passed: bool) -> void:
	_checks += 1
	if not passed:
		_failures += 1
	print("%s: %s" % ["ok" if passed else "FALHOU", what])


func _center(cell: Vector2i) -> Vector2:
	return (Vector2(cell) + Vector2(0.5, 0.5)) * TILE


func _release_all() -> void:
	for action: StringName in MOVES:
		Input.action_release(action)
	Input.action_release(&"attack")


func _go(cell: Vector2i, facing: Vector2, rest := REST) -> void:
	_release_all()
	_player.global_position = _center(cell)
	_player.velocity = Vector2.ZERO
	_player.facing = facing
	await _frames(rest)


func _go_point(point: Vector2, facing: Vector2) -> void:
	_release_all()
	_player.global_position = point
	_player.velocity = Vector2.ZERO
	_player.facing = facing
	await _frames(2)


## Lança a guia pelo botão e espera ela voltar ou acabar o puxão.
func _throw() -> int:
	Input.action_press(LEASH_SLOT)
	await _frames(2)
	Input.action_release(LEASH_SLOT)
	if not Leash.is_out(_player):
		return -1
	for frame: int in LEASH_LIMIT:
		if not Leash.is_out(_player):
			return frame
		await _frames(1)
	return -1


func _near(cell: Vector2i) -> bool:
	return _player.global_position.distance_to(_center(cell)) < 6.0


func _check_logic(data: ChapterData) -> void:
	var tools := 0
	for id: int in data.starting_tools:
		tools |= Item.bit(id)
	var logic := ChapterLogic.new(data)
	var without: Dictionary = data.items.duplicate()
	without["L"] = Item.Id.HEART
	# A lógica do jogo ainda não conhece a grade verde: a corrida fica de
	# fora, então só o sem-guia é conferido aqui.
	_expect(
		"lógica do jogo: sem a guia, a mina não é vencível", not logic.is_beatable(without, tools)
	)


## O poço do vento (3,2): o ventilador em (71, 25) sopra para oeste sobre os
## buracos de (67, 26) a (70, 26). Voando com as orelhas, o Giorgino não
## passa. A guia, lançada de (66, 26), o puxa até (71, 26), diante da estaca.
func _check_windy_pit() -> void:
	# No vento, o Giorgino parado é empurrado para oeste: o teste lança logo
	# depois de chegar, como o jogador que segue segurando a direção.
	await _go(Vector2i(66, 26), Vector2.RIGHT, 2)
	var best := _player.global_position.x
	var flew := false
	Input.action_press(&"move_right")
	for beat: int in 8:
		Input.action_press(EARS_SLOT)
		await _frames(2)
		Input.action_release(EARS_SLOT)
		for _i: int in 28:
			best = maxf(best, _player.global_position.x)
			flew = flew or _player.is_floating()
			await _frames(1)
	Input.action_release(&"move_right")
	await _frames(60)
	print("  vento: as orelhas chegaram até x=%.0f" % best)
	_expect(
		"vento: as orelhas voam, mas não atravessam o poço",
		flew and best < _center(Vector2i(68, 26)).x
	)
	await _go(Vector2i(66, 26), Vector2.RIGHT, 2)
	var frames := await _throw()
	print("  vento: %d ticks com a guia fora, em %s" % [frames, _player.global_position / TILE])
	_expect("vento: a guia puxa o Giorgino contra o vento até a estaca", _near(Vector2i(71, 26)))


## O bloco encostado (4,3): o bloco em (98, 34), colado na parede, o
## interruptor em (89, 34) e a grade em (81, 34). A guia o puxa uma casa, e
## aí ele se empurra até o interruptor.
func _check_block() -> void:
	var gate := _chapter.obstacle_at("g") as SwitchDoor
	var block: HeavyBlock = null
	for node: Node in _in_chapter(HeavyBlock):
		if (node as HeavyBlock).global_position.x > 80.0 * TILE:
			block = node
	await _go(Vector2i(93, 34), Vector2.RIGHT)
	await _throw()
	await _frames(HeavyBlock.TUMBLE_TICKS + 10)
	var cell := ChapterMap.cell_of(block.global_position - Vector2(0.0, HeavyBlock.CENTER_HEIGHT))
	print("  bloco: na casa %s" % cell)
	_expect("bloco: a guia o tira de perto da parede", cell == Vector2i(97, 34))
	await _go(Vector2i(98, 34), Vector2.LEFT)
	Input.action_press(&"move_left")
	for _i: int in 900:
		if block.locked:
			break
		await _frames(1)
	Input.action_release(&"move_left")
	await _frames(30)
	_expect("bloco: empurrado até o interruptor, a grade abre", block.locked and gate.open)


## A corrida (1,2): placa em (35, 27), grade verde em (29, 25), estaca em
## (24, 25). Pisa-se na placa e lança-se a guia de (31, 25).
func _check_race() -> void:
	await _go(Vector2i(35, 27), Vector2.LEFT, 12)
	var door := _chapter.obstacle_at("k") as MechDoor
	_expect("corrida: a placa abre a grade verde", door != null and door.open)
	await _go(Vector2i(31, 25), Vector2.LEFT, 4)
	await _throw()
	_expect("corrida: a guia passa pela grade aberta até a estaca", _near(Vector2i(25, 25)))


## A escadaria de estacas (0,1): de (9, 17) para oeste até (4, 17), e de
## (2, 13) para leste até (7, 13).
func _check_stairs() -> void:
	await _go(Vector2i(9, 17), Vector2.LEFT, 2)
	await _throw()
	_expect("escadaria: o primeiro puxão chega à ilha", _near(Vector2i(4, 17)))
	await _go(Vector2i(2, 13), Vector2.RIGHT, 2)
	var frames := await _throw()
	print("  escadaria: %d ticks com a guia fora, em %s" % [frames, _player.global_position / TILE])
	_expect("escadaria: o segundo puxão chega ao outro lado", _near(Vector2i(7, 13)))


## A toupeira (2,0): espera ela se agarrar à parede, lança a guia alinhado
## com ela, confere que ela fica tonta no meio da sala e que só então a
## espada fere. Repete até vencer, em no máximo 5 ciclos.
func _check_boss() -> void:
	await _go(Vector2i(49, 7), Vector2.UP, 30)
	var mole: DrillMole = null
	for node: Node in _in_chapter(DrillMole):
		mole = node
	_expect("chefe: a toupeira está na sala", mole != null)
	if not mole:
		return
	var cycles := 0
	var immune_checked := false
	while not mole.is_queued_for_deletion() and mole.health > 0 and cycles < 5:
		cycles += 1
		for _i: int in 1200:
			if mole.is_clinging():
				break
			await _frames(1)
		if not mole.is_clinging():
			_expect("chefe: ela se agarra à parede", false)
			return
		var before := mole.health
		if not immune_checked:
			mole.take_hit(3, Vector2.UP)
			_expect("chefe: agarrada, a espada não fere", mole.health == before)
		var spot := mole.global_position
		var floor_point := Vector2(spot.x, mole.arena.position.y + TILE * 1.5)
		var facing := Vector2.UP
		if spot.x < mole.arena.position.x + TILE:
			floor_point = Vector2(mole.arena.position.x + TILE * 1.5, spot.y)
			facing = Vector2.LEFT
		elif spot.x > mole.arena.end.x - TILE:
			floor_point = Vector2(mole.arena.end.x - TILE * 1.5, spot.y)
			facing = Vector2.RIGHT
		await _go_point(floor_point, facing)
		await _throw()
		for _i: int in 60:
			if mole.is_dizzy():
				break
			await _frames(1)
		_expect("chefe: a guia a arranca da parede e ela fica tonta", mole.is_dizzy())
		if not mole.is_dizzy():
			return
		if not immune_checked:
			_expect("chefe: o Giorgino não sai do lugar", _player.global_position == floor_point)
			immune_checked = true
		await _go_point(mole.global_position + Vector2(0.0, 30.0), Vector2.UP)
		for _i: int in 12:
			if not mole.is_dizzy():
				break
			Input.action_press(&"attack")
			await _frames(3)
			Input.action_release(&"attack")
			await _frames(9)
		print("  chefe: ciclo %d, vida %d" % [cycles, mole.health])
		_expect("chefe: tonta, a espada fere", mole.health < before)
		await _go_point(_center(Vector2i(49, 7)), Vector2.UP)
	print("  chefe: vencido em %d ciclos" % cycles)
	_expect("chefe: vencido em 3 a 4 ciclos", mole.health <= 0 and cycles >= 3 and cycles <= 4)


func _in_chapter(script: Script, node: Node = _chapter) -> Array:
	var found: Array = []
	for child: Node in node.get_children():
		if is_instance_of(child, script):
			found.append(child)
		found.append_array(_in_chapter(script, child))
	return found
