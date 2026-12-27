extends PlayTest
## Teste das corridas do botão verde com ventilador, rodado pelo Godot sem tela, junto com o
## teste de fumaça (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/plate_test.tscn
##
## Marcelo, em 2026-12-26: "tem que ser de forma que só com o ventilador ajudando a pessoa
## consegue". Em cada sala, o Giorgino pisa no botão e corre até a grade só pelos botões, duas
## vezes. Com o vento, pelo caminho reto de quem joga, ele passa e sobra tempo. Com os
## ventiladores parados, pelo caminho mais curto que existe, ele encontra a grade fechada. E o
## frisbee, lançado de adiante, não liga o botão, que assim não dá vantagem. No fim, acende as
## três piras da forja da II, a volta mais longa do jogo, e confere que sobra tempo para errar um
## pouco. Não muda nada no projeto.

## Quanto tem de sobrar com o vento e de faltar sem ele, em partes do tempo do botão.
const SPARE := 0.08
const SHORT := 0.08
## As corridas: a dungeon, a casa do botão, os caminhos com e sem vento, em casas com fração, e de
## onde e para onde se lança o frisbee. O primeiro caminho acaba do outro lado da grade, e o
## segundo, na casa dela.
const RACES := {
	"II gruta do vento":
	{
		"chapter": 2,
		"plate": Vector2i(13, 62),
		"windy":
		[Vector2(14.4, 61.9), Vector2(32.4, 61.9), Vector2(32.4, 56.2), Vector2(16.4, 56.2)],
		"calm":
		[
			Vector2(14.4, 61.9),
			Vector2(29.5, 61.9),
			Vector2(31.4, 60.0),
			Vector2(31.4, 57.6),
			Vector2(30.0, 56.2),
			Vector2(17.9, 56.2),
		],
		"throw": [Vector2i(19, 62), Vector2.LEFT],
	},
	"II galeria leste":
	{
		"chapter": 2,
		"plate": Vector2i(69, 44),
		"windy":
		[
			Vector2(70.3, 43.6),
			Vector2(70.3, 42.8),
			Vector2(69.8, 41.5),
			Vector2(69.8, 37.85),
			Vector2(84.4, 37.85),
			Vector2(84.4, 46.2),
		],
		"calm":
		[
			Vector2(70.4, 43.6),
			Vector2(70.5, 38.8),
			Vector2(71.4, 37.85),
			Vector2(82.8, 37.85),
			Vector2(83.6, 38.8),
			Vector2(83.6, 45.2),
		],
		"throw": [Vector2i(69, 38), Vector2.DOWN],
	},
	"V ala sul":
	{
		"chapter": 5,
		"plate": Vector2i(31, 53),
		"windy":
		[Vector2(30.4, 52.9), Vector2(12.0, 52.9), Vector2(11.4, 53.4), Vector2(6.4, 53.4)],
		"calm": [Vector2(30.4, 52.9), Vector2(12.0, 52.9), Vector2(11.4, 53.4), Vector2(7.9, 53.4)],
		"throw": [Vector2i(25, 53), Vector2.RIGHT],
	},
}

## A volta pelas piras da forja: os caminhos, em casas com fração, e para onde ele solta a chama no
## fim de cada um.
const FORGE := Vector2i(4, 21)
const PYRES := [
	[[], Vector2.UP],
	[[Vector2(6.4, 21.5)], Vector2.RIGHT],
	[[Vector2(8.0, 20.2), Vector2(16.5, 20.2), Vector2(17.5, 21.2)], Vector2.UP],
]
## Segundos que têm de sobrar entre a última pira e o fim da primeira, numa corrida sem erro nem
## inimigo. Com 4 s por pira sobrava 1,7, e Marcelo precisou de várias tentativas (2026-12-27).
const PYRE_SPARE := 2.5


func _run() -> void:
	var chapter := 0
	for title: String in RACES:
		var race: Dictionary = RACES[title]
		if chapter != race["chapter"]:
			chapter = race["chapter"]
			await _start(chapter)
		await _check(title, race)
	await _start(2)
	await _check_forge()
	await _finish_checks("PLACA")


func _start(chapter: int) -> void:
	if _chapter:
		_chapter.queue_free()
		await _frames(2)
	RunSettings.chapter = chapter
	await _open_chapter(ChapterData.load_number(chapter))
	_remove_enemies()
	_player.invulnerable = true
	_player.give_item(Item.Id.BOOMERANG)


func _check(title: String, race: Dictionary) -> void:
	var room := _room_of(race["plate"])
	var plate := _in_room(room, TimedPlate).filter(_is_at.bind(race["plate"]))[0] as TimedPlate
	var fans := _in_room(room, Fan)
	var time := GameMath.ticks(plate.hold_time)
	_expect("%s: tem ventilador" % title, not fans.is_empty())

	var spare := await _race(race["plate"], race["windy"], plate)
	print("  %s: %.1f s, com o vento sobram %.2f s" % [title, plate.hold_time, spare / 60.0])
	_expect("%s: com o vento, ele passa" % title, spare >= time * SPARE)

	for fan: Fan in fans:
		fan.set_active(false)
	spare = await _race(race["plate"], race["calm"], plate)
	print("  %s: sem o vento faltam %.2f s" % [title, -spare / 60.0])
	_expect("%s: sem o vento, a grade fecha antes" % title, spare <= -time * SHORT)

	await _go(race["throw"][0], race["throw"][1], time)
	Boomerang.throw_from(_player)
	var pressed := false
	for _i: int in 60:
		await _frames(1)
		pressed = pressed or plate.active
	_expect("%s: o frisbee não liga o botão de adiante" % title, not pressed)


func _is_at(node: Node2D, cell: Vector2i) -> bool:
	return ChapterMap.cell_of(node.global_position) == cell


## Corre da placa até o fim do caminho e devolve quantos ticks sobraram. O tempo do botão fica
## maior durante a corrida, para a grade não segurar quem chega tarde e a conta dizer quanto
## faltou.
func _race(from: Vector2i, points: Array, plate: TimedPlate) -> int:
	var seconds := plate.hold_time
	plate.hold_time += 4.0
	await _go(from, Vector2.ZERO, 12)
	await _run_through(points)
	var spent: int = Clock.tick - int(plate.get("_press_tick"))
	plate.hold_time = seconds
	return GameMath.ticks(seconds) - spent


func _check_forge() -> void:
	_player.give_item(Item.Id.FIRE)
	Loadout.assign(&"item_y", Item.Id.FIRE)
	var pyres := _in_room(_room_of(FORGE), TimedTorch)
	await _go(FORGE, Vector2.UP)
	for leg: Array in PYRES:
		await _run_through(leg[0])
		# Só uma bola de fogo voa por vez.
		while not get_tree().get_nodes_in_group("fireballs").is_empty():
			await _frames(1)
		_player.facing = leg[1]
		await _tap([&"item_y"])
	var caught := pyres.map(func(pyre: TimedTorch) -> int: return pyre.get("_caught_tick"))
	for _i: int in 60:
		if pyres.all(func(pyre: TimedTorch) -> bool: return pyre.held):
			break
		await _frames(1)
		caught = pyres.map(func(pyre: TimedTorch) -> int: return pyre.get("_caught_tick"))
	_expect(
		"II forja: as três piras acesas", pyres.all(func(one: TimedTorch) -> bool: return one.held)
	)
	var burns: float = (pyres[0] as TimedTorch).burn_time
	var spare: float = burns - (caught.max() - caught.min()) / 60.0
	print("  II forja: %.1f s por pira, sobram %.2f s" % [burns, spare])
	_expect("II forja: sobra tempo para errar um pouco", spare >= PYRE_SPARE)
