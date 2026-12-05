extends Node
## Teste da coleira de fusão e das três combinações (items/fusion.gd), rodado
## pelo Godot sem tela, junto com o teste de fumaça (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/fusion_test.tscn
##
## Abre a bancada da coleira (tools/bench/fusion_bench_data.gd), que não faz
## parte do jogo, e usa os itens só pelos botões, como o jogador faria. Cada
## conferência imprime uma linha, as linhas com dois espaços são medidas, e a
## última linha diz quantas falharam. Não muda nada no projeto.

const BENCH := "res://tools/bench/fusion_bench_data.gd"
const TILE := float(ChapterMap.TILE)
const MOVES: Array[StringName] = [&"move_left", &"move_right", &"move_up", &"move_down"]
## Quadros de espera que cobrem a recarga da chama e da bomba.
const REST := 200

var _chapter: Chapter
var _player: Player
var _checks := 0
var _failures := 0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_run.call_deferred()


func _run() -> void:
	_chapter = (load(Flow.CHAPTER_SCENE) as PackedScene).instantiate() as Chapter
	_chapter.data = ChapterData.from_source(load(BENCH) as Script, ChapterData.TUTORIAL)
	get_tree().root.add_child(_chapter)
	get_tree().current_scene = _chapter
	await _frames(20)
	_player = _chapter.player()
	_player.invulnerable = true
	_expect("a bancada abre sem a coleira", not _player.has_tool(Item.Id.FUSION))
	_check_logic()
	await _check_without_collar()
	_player.give_item(Item.Id.FUSION)
	await _check_single_press()
	await _check_bazooka()
	await _check_flamethrower()
	await _check_glide()
	print("FUSÃO: %d conferências, %d falhas" % [_checks, _failures])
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
	for action: StringName in Loadout.SLOTS:
		Input.action_release(action)


## Leva o personagem a uma casa, parado, olhando para facing, e espera as
## cargas voltarem.
func _go(cell: Vector2i, facing: Vector2, frames := REST) -> void:
	_release_all()
	_player.global_position = _center(cell)
	_player.velocity = Vector2.ZERO
	_player.health = _player.max_health
	_player.facing = facing
	await _frames(frames)


func _tap(actions: Array[StringName], frames := 2) -> void:
	for action: StringName in actions:
		Input.action_press(action)
	await _frames(frames)
	for action: StringName in actions:
		Input.action_release(action)


func _count(group: StringName) -> int:
	return get_tree().get_nodes_in_group(group).size()


func _falling() -> bool:
	return _player.get("_state") == Player.State.FALL


func _check_logic() -> void:
	var data := ChapterData.from_source(load(BENCH) as Script, ChapterData.TUTORIAL)
	var logic := ChapterLogic.new(data)
	var start := 0
	for id: int in data.starting_tools:
		start |= Item.bit(id)
	_expect("lógica: com a coleira no baú, vence", logic.is_beatable(data.items, start))
	_expect("lógica: sem a coleira, a muralha fecha", not logic.is_beatable({}, start))
	var no_fan := start & ~Item.bit(Item.Id.FAN)
	_expect(
		"lógica: sem a ventarola, o gelo eterno e o abismo fecham",
		not logic.is_beatable(data.items, no_fan)
	)


## Sem a coleira, chama e bomba juntas saem as duas, cada uma por si.
func _check_without_collar() -> void:
	Loadout.assign(&"item_y", Item.Id.FIRE)
	Loadout.assign(&"item_x", Item.Id.BOMB)
	await _go(Vector2i(8, 6), Vector2.UP, 30)
	await _tap([&"item_y", &"item_x"])
	var fireballs := _count(&"fireballs")
	var bombs := _count(&"bombs")
	_expect(
		"sem a coleira: chama e bomba juntas saem separadas",
		fireballs == 1 and bombs == 1 and _count(&"rockets") == 0
	)
	# A bola de fogo sai por cima da bomba que acabou de cair: o pavio não
	# acende, e a bomba não explode aos pés do Giorgino (2026-12-04).
	var bomb := get_tree().get_first_node_in_group(&"bombs") as Bomb
	var health := _player.health
	await _frames(30)
	_expect(
		"sem a coleira: a bola de fogo não acende a bomba aos pés",
		is_instance_valid(bomb) and int(bomb.get("_blast_tick")) < 0 and _player.health == health
	)
	await _frames(90)


## Com a coleira, um botão só espera WINDOW_TICKS ticks e então usa o item.
func _check_single_press() -> void:
	await _go(Vector2i(8, 6), Vector2.UP)
	Input.action_press(&"item_y")
	await _frames(3)
	var waiting := _count(&"fireballs") == 0
	await _frames(Fusion.WINDOW_TICKS + 2)
	Input.action_release(&"item_y")
	_expect("com a coleira: um botão só espera pelo outro", waiting)
	_expect("com a coleira: depois da espera, a chama sai sozinha", _count(&"fireballs") == 1)
	await _frames(60)
	await _tap([&"item_x"])
	await _frames(Fusion.WINDOW_TICKS + 2)
	_expect("com a coleira: a bomba sozinha também sai", _count(&"bombs") == 1)
	await _frames(120)


## A bomba comum só faz a muralha tremer, e a bazuca a abre.
func _check_bazooka() -> void:
	var wall := _chapter.obstacle_at("1") as IronWall
	_expect("muralha de ferro: está no mapa", wall != null)
	if not wall:
		return
	await _go(Vector2i(17, 4), Vector2.RIGHT)
	await _tap([&"item_x"])
	await _frames(Fusion.WINDOW_TICKS + 2)
	_player.global_position = _center(Vector2i(12, 4))
	await _frames(120)
	wall.take_hit(1, Vector2.RIGHT, Hit.Kind.STRONG_BLAST)
	wall.take_hit(1, Vector2.RIGHT, Hit.Kind.STRONG_FIRE)
	_expect("muralha de ferro: a bomba, a bomba forte e a chama não abrem", not wall.cleared)
	await _go(Vector2i(10, 4), Vector2.RIGHT)
	Input.action_press(&"item_y")
	await _frames(3)
	Input.action_press(&"item_x")
	await _frames(2)
	_release_all()
	var rocket := _count(&"rockets") == 1
	var fire_left := _player.charges_left(Item.Id.FIRE)
	var bombs_left := _player.charges_left(Item.Id.BOMB)
	print("  bazuca: sobram %d chamas e %d bombas" % [fire_left, bombs_left])
	_expect("bazuca: a bomba sai voando, sem bola de fogo", rocket and _count(&"fireballs") == 0)
	_expect(
		"bazuca: gasta 1 bomba e 3 chamas",
		fire_left == _player.fire_charges - 3 and bombs_left == _player.bomb_charges - 1
	)
	await _frames(60)
	_expect("bazuca: a explosão abre a muralha de ferro", wall.cleared)
	await _tap([&"item_y", &"item_x"])
	_expect(
		"bazuca: sem 3 chamas, é negada",
		_count(&"rockets") == 0 and _player.denied_tool == Item.Id.FIRE
	)
	await _frames(40)
	_expect("muralha de ferro: aberta, abre a passagem", _chapter.block_cleared("1"))


func _torches() -> Array[TimedTorch]:
	var found: Array[TimedTorch] = []
	for node: Node in _chapter.find_children("*", "StaticBody2D", true, false):
		if node is TimedTorch:
			found.append(node as TimedTorch)
	return found


## O lança-chamas acende as 4 tochas de uma vez, derrete o gelo grosso na hora
## e o gelo eterno com 1 s, que a chama sozinha não derrete.
func _check_flamethrower() -> void:
	Loadout.assign(&"item_a", Item.Id.FAN)
	var ice := _chapter.obstacle_at("2") as EternalIce
	_expect("gelo eterno: está no mapa", ice != null)
	if not ice:
		return
	await _go(Vector2i(33, 4), Vector2.RIGHT)
	await _tap([&"item_y"])
	await _frames(40)
	ice.take_hit(1, Vector2.RIGHT, Hit.Kind.STRONG_FIRE)
	_expect("gelo eterno: a chama e a chama forte não derretem", not ice.cleared)
	var torches := _torches()
	await _go(Vector2i(23, 4), Vector2.RIGHT)
	Input.action_press(&"item_y")
	Input.action_press(&"item_a")
	await _frames(2)
	var lit := 0
	for torch: TimedTorch in torches:
		if torch.lit:
			lit += 1
	var flaming := Fusion.holds(_player) and not HandFan.holds(_player)
	await _frames(10)
	_release_all()
	print("  lança-chamas: %d de %d tochas acesas no primeiro tick" % [lit, torches.size()])
	_expect("lança-chamas: sai com os dois botões, sem o sopro", flaming)
	_expect("lança-chamas: acende as 4 tochas de uma vez", torches.size() == 4 and lit == 4)
	await _frames(5)
	_expect("lança-chamas: para ao soltar os botões", not Fusion.holds(_player))
	var thick := _chapter.obstacle_at("3") as ThickIce
	await _go(Vector2i(31, 5), Vector2.DOWN)
	await _tap([&"item_y", &"item_a"])
	_expect("lança-chamas: derrete o gelo grosso na hora", thick != null and thick.cleared)
	await _go(Vector2i(34, 4), Vector2.RIGHT)
	await _tap([&"item_y", &"item_a"], 30)
	_expect("gelo eterno: meio segundo de lança-chamas não basta", not ice.cleared)
	await _go(Vector2i(34, 4), Vector2.RIGHT)
	await _tap([&"item_y", &"item_a"], GameMath.ticks(EternalIce.SCORCH_TIME) + 4)
	_expect("gelo eterno: 1 s de lança-chamas derrete", ice.cleared)
	await _frames(60)
	_expect("gelo eterno: derretido, abre a passagem", _chapter.block_cleared("2"))


## As orelhas sozinhas caem no abismo, e o voo planado atravessa as 8 casas
## e pousa na primeira casa firme depois delas.
func _check_glide() -> void:
	Loadout.assign(&"item_y", Item.Id.EARS)
	await _go(Vector2i(44, 4), Vector2.RIGHT, 30)
	await _tap([&"item_y"])
	await _frames(Fusion.WINDOW_TICKS + 2)
	var flying := _player.is_floating()
	Input.action_press(&"move_right")
	var fell := false
	for _i: int in 40:
		await get_tree().physics_frame
		if _falling():
			fell = true
			break
	_release_all()
	_expect("abismo: as orelhas sobem do chão", flying)
	_expect("abismo: com as orelhas, cai", fell)
	await _frames(80)
	await _go(Vector2i(44, 4), Vector2.RIGHT, 30)
	var health := _player.health
	await _tap([&"item_y", &"item_a"])
	await _frames(20)
	var gliding := Fusion.is_gliding(_player) and _player.is_floating()
	await _frames(70)
	var cell := ChapterMap.cell_of(_player.global_position)
	print("  voo planado: desce em %s" % cell)
	_expect("voo planado: flutua no voo", gliding)
	_expect("voo planado: atravessa 8 casas de abismo", cell == Vector2i(53, 4))
	_expect(
		"voo planado: desce sem cair",
		not _falling() and not Fusion.is_gliding(_player) and _player.health == health
	)
	await _go(Vector2i(53, 4), Vector2.LEFT, 30)
	await _tap([&"item_y", &"item_a"])
	await _frames(90)
	_expect(
		"voo planado: volta pelo mesmo abismo",
		ChapterMap.cell_of(_player.global_position) == Vector2i(44, 4)
	)
