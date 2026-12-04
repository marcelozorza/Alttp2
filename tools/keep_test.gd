extends Node
## Teste do Castelo final, a dungeon 8 (world/keep/keep_data.gd), rodado pelo
## Godot sem tela junto com o teste de fumaça (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/keep_test.tscn
##
## Abre o capítulo 8 com a coleira de fusão já ganha e confere,
## pelos botões, como o jogador faria: o pátio das estacas da primeira metade
## (a guia vai e volta sobre o poço no vento), as três saídas da sala da
## coleira (a bazuca abre a muralha de ferro, o lança-chamas derrete o gelo
## eterno e o voo planado cruza a faixa de abismo, em que as orelhas caem), os
## voos da ponte quebrada e da passarela, e o Rei de Ferro: de armadura nada o
## fere, o foguete da bazuca parte a armadura e só então a espada fere.
## Confere também a lógica do jogo (progression/chapter_logic.gd): sem a
## coleira, o castelo não é vencível. Cada conferência imprime uma linha, e a
## última diz quantas falharam. Não muda nada no projeto.

const CHAPTER := 8
const TILE := float(ChapterMap.TILE)
const MOVES: Array[StringName] = [&"move_left", &"move_right", &"move_up", &"move_down"]
## Quadros de espera que cobrem a recarga da chama e da bomba.
const RELOAD := 200
const LEASH_LIMIT := 240

var _chapter: Chapter
var _player: Player
var _checks := 0
var _failures := 0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_run.call_deferred()


func _run() -> void:
	RunSettings.chapter = CHAPTER
	var data := ChapterData.load_number(CHAPTER)
	_check_logic(data)
	var tools: Array = data.starting_tools.duplicate()
	tools.append(Item.Id.FUSION)
	data.starting_tools = tools
	_chapter = (load(Flow.CHAPTER_SCENE) as PackedScene).instantiate() as Chapter
	_chapter.data = data
	get_tree().root.add_child(_chapter)
	get_tree().current_scene = _chapter
	await _frames(20)
	_player = _chapter.player()
	_expect("o castelo abre com a coleira", _player != null and _player.has_tool(Item.Id.FUSION))
	_expect("tema do castelo final", _chapter.get("_map_view").theme.name == "keep")
	_expect("o tema vale para o capítulo 8", DungeonTheme.for_chapter(8).name == "keep")
	_player.invulnerable = true
	# Os inimigos comuns ficam de fora: um deles no caminho para o voo.
	for enemy: Node in _in_chapter(Enemy):
		for list: Array in _chapter.rooms.actors.values():
			list.erase(enemy)
		enemy.queue_free()
	await _check_stakes()
	await _check_bazooka()
	await _check_flamethrower()
	await _check_glide()
	await _check_bridges()
	await _check_boss()
	print("CASTELO: %d conferências, %d falhas" % [_checks, _failures])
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


func _cell() -> Vector2i:
	return ChapterMap.cell_of(_player.global_position)


func _release_all() -> void:
	for action: StringName in MOVES:
		Input.action_release(action)
	for action: StringName in Loadout.SLOTS:
		Input.action_release(action)
	Input.action_release(&"attack")


func _go(cell: Vector2i, facing: Vector2, rest := 24) -> void:
	await _go_point(_center(cell), facing, rest)


func _go_point(point: Vector2, facing: Vector2, rest := 2) -> void:
	_release_all()
	_player.global_position = point
	_player.velocity = Vector2.ZERO
	_player.health = _player.max_health
	_player.facing = facing
	await _frames(rest)


func _tap(actions: Array[StringName], frames := 2) -> void:
	for action: StringName in actions:
		Input.action_press(action)
	await _frames(frames)
	for action: StringName in actions:
		Input.action_release(action)


func _falling() -> bool:
	return _player.get("_state") == Player.State.FALL


func _near(cell: Vector2i) -> bool:
	return _player.global_position.distance_to(_center(cell)) < 6.0


func _check_logic(data: ChapterData) -> void:
	var tools := 0
	for id: int in data.starting_tools:
		tools |= Item.bit(id)
	var logic := ChapterLogic.new(data)
	_expect("lógica do jogo: com a coleira no baú, vence", logic.is_beatable(data.items, tools))
	var without: Dictionary = data.items.duplicate()
	without["F"] = Item.Id.HEART
	_expect(
		"lógica do jogo: sem a coleira, o castelo não é vencível",
		not logic.is_beatable(without, tools)
	)
	var no_leash := tools & ~Item.bit(Item.Id.LEASH)
	_expect(
		"lógica do jogo: sem a guia, a primeira metade fecha",
		not logic.is_beatable(data.items, no_leash)
	)


## Lança a guia pelo botão e espera ela voltar ou acabar o puxão.
func _throw() -> void:
	await _tap([&"item_a"])
	for _i: int in LEASH_LIMIT:
		if not Leash.is_out(_player):
			return
		await _frames(1)


## O pátio das estacas (0,4): o ventilador em (8, 45) sopra para leste sobre
## os buracos de (9, 46) a (12, 46), com uma estaca de cada lado. A guia puxa
## de (13, 46) até (8, 46), contra o vento, e de volta.
func _check_stakes() -> void:
	Loadout.assign(&"item_a", Item.Id.LEASH)
	# No vento, o Giorgino parado é empurrado: o teste lança logo ao chegar.
	await _go(Vector2i(13, 46), Vector2.LEFT, 2)
	await _throw()
	print("  estacas: a guia deixou o Giorgino em %s" % (_player.global_position / TILE))
	_expect("estacas: a guia cruza o poço contra o vento", _near(Vector2i(8, 46)))
	await _go(Vector2i(8, 46), Vector2.RIGHT, 2)
	await _throw()
	_expect("estacas: a guia volta pela estaca do outro lado", _near(Vector2i(13, 46)))


## A sala da coleira (2,3), saída oeste: a muralha de ferro em (41, 34) e
## (41, 35). A bomba forte e a chama não abrem, e a bazuca abre.
func _check_bazooka() -> void:
	Loadout.assign(&"item_y", Item.Id.FIRE)
	Loadout.assign(&"item_x", Item.Id.BOMB)
	Loadout.assign(&"item_a", Item.Id.FAN)
	var wall := _chapter.obstacle_at("3") as IronWall
	_expect("muralha de ferro: está na sala da coleira", wall != null)
	if not wall:
		return
	wall.take_hit(1, Vector2.LEFT, Hit.Kind.STRONG_BLAST)
	wall.take_hit(1, Vector2.LEFT, Hit.Kind.STRONG_FIRE)
	_expect("muralha de ferro: a bomba forte e a chama forte não abrem", not wall.cleared)
	await _go(Vector2i(45, 34), Vector2.LEFT, RELOAD)
	Input.action_press(&"item_y")
	await _frames(3)
	Input.action_press(&"item_x")
	await _frames(2)
	_release_all()
	_expect("bazuca: o foguete sai", get_tree().get_nodes_in_group("rockets").size() == 1)
	await _frames(60)
	_expect("bazuca: a explosão abre a muralha de ferro", wall.cleared)


## A sala da coleira, saída leste: o gelo eterno de (57, 34) a (58, 35). A
## chama forte não derrete, e 1 s de lança-chamas derrete.
func _check_flamethrower() -> void:
	var ice := _chapter.obstacle_at("4") as EternalIce
	_expect("gelo eterno: está na sala da coleira", ice != null)
	if not ice:
		return
	ice.take_hit(1, Vector2.RIGHT, Hit.Kind.STRONG_FIRE)
	_expect("gelo eterno: a chama forte não derrete", not ice.cleared)
	await _go(Vector2i(54, 34), Vector2.RIGHT, RELOAD)
	await _tap([&"item_y", &"item_a"], GameMath.ticks(EternalIce.SCORCH_TIME) + 4)
	_expect("lança-chamas: 1 s derrete o gelo eterno", ice.cleared)
	await _frames(40)


## Dispara o voo planado e espera ele acabar.
func _glide() -> bool:
	await _tap([&"item_y", &"item_a"])
	await _frames(6)
	var gliding := Fusion.is_gliding(_player)
	for _i: int in 120:
		if not Fusion.is_gliding(_player):
			break
		await _frames(1)
	await _frames(12)
	return gliding


## A sala da coleira, saída norte: duas casas de abismo, de (43, 33) a
## (43, 32). As orelhas caem, e o voo planado desce em (43, 31).
func _check_glide() -> void:
	Loadout.assign(&"item_y", Item.Id.EARS)
	await _go(Vector2i(43, 34), Vector2.UP)
	await _tap([&"item_y"])
	await _frames(Fusion.WINDOW_TICKS + 2)
	var flying := _player.is_floating()
	Input.action_press(&"move_up")
	var fell := false
	for _i: int in 40:
		await _frames(1)
		if _falling():
			fell = true
			break
	_release_all()
	_expect("abismo: com as orelhas sozinhas, cai", flying and fell)
	await _frames(80)
	await _go(Vector2i(43, 34), Vector2.UP)
	var health := _player.health
	var gliding := await _glide()
	print("  voo planado: desce em %s" % _cell())
	_expect(
		"voo planado: cruza a faixa de abismo para o norte",
		gliding and _cell() == Vector2i(43, 31) and _player.health == health
	)
	await _go(Vector2i(43, 31), Vector2.DOWN)
	await _glide()
	_expect(
		"voo planado: volta para o sul sem cair",
		_cell().x == 43 and _cell().y >= 34 and not _falling() and _player.health == health
	)


## A ponte quebrada (1,2): de (29, 27) para o norte até (29, 22), e de
## (28, 21) para o oeste até (22, 21), a primeira casa firme depois do
## abismo, e a volta dos dois. A volta do coração H, de (37, 21) para o oeste,
## pousa em (31, 21), na plataforma do meio. A passarela (3,2): de (68, 27) para o
## oeste até (61, 27), e de (61, 21) para o leste, dez casas de abismo.
func _check_bridges() -> void:
	await _go(Vector2i(29, 27), Vector2.UP)
	var health := _player.health
	await _glide()
	_expect("ponte quebrada: o voo para o norte chega à plataforma", _cell() == Vector2i(29, 22))
	await _go(Vector2i(28, 21), Vector2.LEFT)
	await _glide()
	_expect("ponte quebrada: o voo para o oeste chega à saída", _cell() == Vector2i(22, 21))
	await _go(Vector2i(22, 21), Vector2.RIGHT)
	await _glide()
	_expect(
		"ponte quebrada: o voo de volta para o leste para na plataforma",
		_cell() == Vector2i(28, 21)
	)
	await _go(Vector2i(37, 21), Vector2.LEFT)
	await _glide()
	_expect("ponte quebrada: a volta do coração para na plataforma", _cell() == Vector2i(31, 21))
	await _go(Vector2i(68, 27), Vector2.LEFT)
	await _glide()
	_expect("passarela: o voo para o oeste chega à coluna", _cell() == Vector2i(61, 27))
	await _go(Vector2i(61, 21), Vector2.RIGHT)
	await _glide()
	print("  passarela: o voo longo desce em %s" % _cell())
	_expect(
		"passarela: o voo de dez casas chega ao outro lado",
		_cell().y == 21 and _cell().x >= 72 and _cell().x <= 78
	)
	_expect("pontes: nenhum voo custou vida", _player.health == health and not _falling())


## O Rei de Ferro, na sala do trono (2,0) e (2,1). De armadura, nada o fere.
## O foguete da bazuca, disparado pelos botões, parte a armadura, e só então
## a espada fere, até o limite da vez. Repete até vencer.
func _check_boss() -> void:
	Loadout.assign(&"item_y", Item.Id.FIRE)
	await _go(Vector2i(50, 14), Vector2.UP, 30)
	var king: IronKing = null
	for node: Node in _in_chapter(IronKing):
		king = node
	_expect("chefe: o Rei de Ferro está na sala do trono", king != null)
	if not king:
		return
	var cycles := 0
	var rage_seen := false
	while king.health > 0 and cycles < 6:
		cycles += 1
		await _go(Vector2i(44, 15), Vector2.UP, RELOAD)
		var before := king.health
		if cycles == 1:
			_expect("chefe: começa de armadura", king.is_armored())
			king.take_hit(3, Vector2.UP)
			king.take_hit(1, Vector2.UP, Hit.Kind.STRONG_FIRE)
			king.take_hit(1, Vector2.UP, Hit.Kind.STRONG_BLAST)
			_expect(
				"chefe: de armadura, espada, chama e bomba não ferem",
				king.health == before and king.is_armored()
			)
		# O foguete sai de cima ou de baixo dele, na mesma coluna.
		var broke := false
		for _try: int in 3:
			var side := _free_side(king)
			await _go_point(king.global_position + side * 110.0 + Vector2(0.0, -12.0), -side)
			Input.action_press(&"item_y")
			await _frames(3)
			Input.action_press(&"item_x")
			await _frames(2)
			_release_all()
			for _i: int in 60:
				if not king.is_armored():
					break
				await _frames(1)
			if not king.is_armored():
				broke = true
				break
			await _go(Vector2i(44, 15), Vector2.UP, RELOAD)
		_expect("chefe: o foguete da bazuca parte a armadura", broke and king.is_staggered())
		if not broke:
			return
		_expect("chefe: o foguete sozinho não tira vida", king.health == before)
		if cycles == 1:
			king.take_hit(1, Vector2.UP, Hit.Kind.STRONG_FIRE)
			_expect("chefe: sem a armadura, a chama não fere", king.health == before)
		var near := _free_side(king)
		await _go_point(king.global_position + near * 30.0 + Vector2(0.0, -12.0), -near)
		for _i: int in 14:
			if king.is_armored() or king.health <= 0:
				break
			Input.action_press(&"attack")
			await _frames(3)
			Input.action_release(&"attack")
			await _frames(9)
		print("  chefe: ciclo %d, vida %d" % [cycles, king.health])
		_expect("chefe: sem a armadura, a espada fere", king.health < before)
		if king.health > 0:
			_expect(
				"chefe: no limite de dano, a armadura se refaz",
				king.is_armored() and before - king.health == king.exposed_damage_cap
			)
			rage_seen = rage_seen or (king.is_enraged() and king.tall_waves)
	print("  chefe: vencido em %d ciclos" % cycles)
	_expect("chefe: com metade da vida, ele se enfurece", rage_seen)
	# 24 de vida e no máximo 6 por vez sem a armadura: 4 ciclos (balanceamento
	# de 2026-12-04; eram 18 de vida e 3 ciclos).
	var expected := ceili(float(king.max_health) / king.exposed_damage_cap)
	_expect("chefe: vencido em %d ciclos" % expected, king.health <= 0 and cycles == expected)


## Lado do rei com mais sala livre, para cima ou para baixo: o teste nunca
## põe o Giorgino dentro de uma parede.
func _free_side(king: IronKing) -> Vector2:
	return Vector2.DOWN if king.global_position.y < king.arena.get_center().y else Vector2.UP


func _in_chapter(script: Script, node: Node = _chapter) -> Array:
	var found: Array = []
	for child: Node in node.get_children():
		if is_instance_of(child, script):
			found.append(child)
		found.append_array(_in_chapter(script, child))
	return found
