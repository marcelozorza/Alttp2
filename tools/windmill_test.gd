extends Node
## Teste do moinho dos ventos (world/windmill/windmill_data.gd, a dungeon 5) e
## do chefe dele, o espantalho de palha em chamas (enemies/scarecrow.gd),
## rodado pelo Godot sem tela, junto com o teste de fumaça
## (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/windmill_test.tscn
##
## Confere a lógica do jogo (vencível com o que o personagem traz, e não sem o
## baú da ventarola), abre a dungeon e, na sala do chefe, apaga o anel de fogo
## só pelo botão da ventarola, como o jogador faria, e vence o espantalho em
## ciclos de soprar e bater. Cada conferência imprime uma linha, e a última
## diz quantas falharam. Não muda nada no projeto.

## O moinho é o capítulo 5 desde 2026-12-04 (era a dungeon de teste -9).
const NUMBER := 5
const TILE := float(ChapterMap.TILE)
const MOVES: Array[StringName] = [&"move_left", &"move_right", &"move_up", &"move_down"]
const FAN_BUTTON := &"item_a"
## Tela da sala do chefe.
const BOSS_SCREEN := Vector2i(2, 0)

var _chapter: Chapter
var _player: Player
var _checks := 0
var _failures := 0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_run.call_deferred()


func _run() -> void:
	_check_logic()
	Loadout.assign(FAN_BUTTON, Item.Id.FAN)
	RunSettings.chapter = NUMBER
	_chapter = (load(Flow.CHAPTER_SCENE) as PackedScene).instantiate() as Chapter
	get_tree().root.add_child(_chapter)
	get_tree().current_scene = _chapter
	await _frames(20)
	_player = _chapter.player()
	_expect(
		"o moinho abre com o tema do moinho", _chapter.get("_map_view").theme.name == "windmill"
	)
	_expect("sem a ventarola no início", not _player.has_tool(Item.Id.FAN))
	_player.give_item(Item.Id.FAN)
	await _check_boss()
	print("MOINHO: %d conferências, %d falhas" % [_checks, _failures])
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


## A lógica do jogo vence o moinho com as ferramentas de chegada, e sem o baú
## da ventarola não vence.
func _check_logic() -> void:
	var data := ChapterData.load_number(NUMBER)
	var logic := ChapterLogic.new(data)
	var tools := 0
	for id: int in data.starting_tools:
		tools |= Item.bit(id)
	var spheres: Array[String] = []
	for sphere: Array in logic.spheres(data.items, tools):
		spheres.append(",".join(PackedStringArray(sphere)))
	print("  esferas: %s" % " | ".join(spheres))
	_expect("vencível com as ferramentas de chegada", logic.is_beatable(data.items, tools))
	var without: Dictionary = data.items.duplicate()
	without.erase("F")
	_expect("sem o baú da ventarola não vence", not logic.is_beatable(without, tools))


## O espantalho, parado para o teste: nada o fere com o anel aceso, o sopro
## apaga o anel, a espada fere até o fim do ciclo e ele ateia fogo de novo, a
## chama acende o anel na hora, o anel volta sozinho e queima quem entra.
func _check_boss() -> void:
	var boss := _find_boss()
	_expect("o espantalho está na sala do chefe", boss != null)
	if not boss:
		return
	boss.walk_speed = 0.0
	boss.approach_time = 5.0
	boss.charge_speed = 0.0
	var start := boss.global_position
	await _go(start + Vector2(0.0, 3.0 * TILE), Vector2.UP)
	_expect("o espantalho acordou com o anel aceso", boss.visible and boss.ring_lit())
	boss.take_hit(1, Vector2.UP, Hit.Kind.SWORD)
	_expect("com o anel aceso a espada não fere", boss.health == boss.max_health)
	await _blow(20)
	_expect("um sopro curto não apaga o anel", boss.ring_lit())
	await _frames(40)
	await _blow(50)
	_expect("meio segundo de sopro apaga o anel", not boss.ring_lit())
	boss.take_hit(1, Vector2.UP, Hit.Kind.FIRE)
	_expect("a chama acende o anel de novo", boss.ring_lit() and boss.health == boss.max_health)
	await _frames(70)
	await _blow(50)
	_expect("apagado de novo", not boss.ring_lit())
	await _frames(GameMath.ticks(boss.shell_regrow_time) + 2)
	_expect("o anel volta sozinho", boss.ring_lit())
	_player.invulnerable = false
	_player.global_position = boss.global_position + Vector2(0.0, 10.0)
	var before := _player.health
	await _frames(2)
	_expect("o anel queima quem entra", _player.health < before)
	await _go(start + Vector2(0.0, 3.0 * TILE), Vector2.UP)
	var cycles := 0
	while boss.health > 0 and cycles < 8:
		await _frames(70)
		await _blow(50)
		if boss.ring_lit():
			break
		cycles += 1
		while not boss.ring_lit() and boss.health > 0:
			boss.take_hit(1, Vector2.UP, Hit.Kind.SWORD)
			await _frames(4)
	print("  ciclos: %d" % cycles)
	_expect("vencido em 3 ou 4 ciclos de soprar e bater", boss.health <= 0 and cycles in [3, 4])
	await _frames(10)
	_expect("vencido, ele some", not boss.visible)


## Personagem parado num ponto, invulnerável, olhando para facing, com a
## ventarola descansada.
func _go(point: Vector2, facing: Vector2) -> void:
	for action: StringName in MOVES:
		Input.action_release(action)
	Input.action_release(FAN_BUTTON)
	_player.global_position = point
	_player.velocity = Vector2.ZERO
	_player.health = _player.max_health
	_player.invulnerable = true
	_player.facing = facing
	await _frames(70)


func _blow(frames: int) -> void:
	Input.action_press(FAN_BUTTON)
	await _frames(frames)
	Input.action_release(FAN_BUTTON)
	await _frames(2)


func _find_boss() -> Scarecrow:
	for node: Node in _chapter.find_children("*", "", true, false):
		var boss := node as Scarecrow
		if (
			boss
			and ChapterMap.cell_of(boss.global_position) / ChapterRooms.ROOM_TILES == BOSS_SCREEN
		):
			return boss
	return null
