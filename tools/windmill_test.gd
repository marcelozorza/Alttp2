extends PlayTest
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
const FAN_BUTTON := &"item_a"
## Quadros de espera que cobrem o descanso do sopro.
const RELOAD := 70
## Primeira casa da sala do chefe.
const LAIR := Vector2i(0, 16)


func _run() -> void:
	_check_logic()
	Loadout.assign(FAN_BUTTON, Item.Id.FAN)
	RunSettings.chapter = NUMBER
	await _open_chapter(ChapterData.load_number(NUMBER))
	_expect(
		"o moinho abre com o tema do moinho", _chapter.get("_map_view").theme.name == "windmill"
	)
	_expect("sem a ventarola no início", not _player.has_tool(Item.Id.FAN))
	_player.give_item(Item.Id.FAN)
	_player.invulnerable = true
	await _check_boss()
	await _finish_checks("MOINHO")


## A lógica do jogo vence o moinho com as ferramentas de chegada, e sem o baú
## da ventarola não vence.
func _check_logic() -> void:
	var data := ChapterData.load_number(NUMBER)
	var logic := ChapterLogic.new(data)
	var tools := Item.bits(data.starting_tools)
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
	var found := _in_room(_room_of(LAIR), Scarecrow)
	_expect("o espantalho está na sala do chefe", not found.is_empty())
	if found.is_empty():
		return
	var boss: Scarecrow = found[0]
	boss.walk_speed = 0.0
	boss.approach_time = 5.0
	boss.charge_speed = 0.0
	var start := boss.global_position
	await _place(start + Vector2(0.0, 3.0 * TILE), Vector2.UP, RELOAD)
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
	await _frames(20)
	_expect("o anel que reacende dá tempo de sair", _player.health == before)
	await _frames(Scarecrow.RELIGHT_TICKS - 20)
	_expect("crescido, o anel queima quem ficou", _player.health < before)
	await _check_cornered(boss)
	boss.global_position = start
	# Sem atacar, para a onda não jogar o Giorgino para longe no meio do sopro.
	boss.approach_time = 600.0
	var cycles := 0
	while boss.health > 0 and cycles < 8:
		await _place(start + Vector2(0.0, 3.0 * TILE), Vector2.UP, RELOAD)
		if cycles == 1:
			await _blow(45)
			_expect("no segundo ciclo, o sopro do primeiro já não basta", boss.ring_lit())
			await _frames(40)
		await _blow(80)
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


## Encurralado entre o anel e a parede de baixo, o Giorgino se queima, mas sai andando.
## Antes o anel o jogava contra ela a cada quadro, e ele não tinha controle.
func _check_cornered(boss: Scarecrow) -> void:
	var foot := float(ChapterMap.TILE * (LAIR.y + 9))
	await _place(Vector2((LAIR.x + 4.5) * TILE, foot - 8.5), Vector2.UP)
	boss.global_position = _player.global_position + Vector2(0.0, -9.0)
	await _frames(4)
	var from := _player.global_position
	await _hold(&"move_left", 30)
	var walked := from.x - _player.global_position.x
	print("  encurralado: anda %.1f px em 30 ticks" % walked)
	_expect("encurralado pelo anel, ele sai andando", walked > 60.0)


func _blow(frames: int) -> void:
	Input.action_press(FAN_BUTTON)
	await _frames(frames)
	Input.action_release(FAN_BUTTON)
	await _frames(2)
