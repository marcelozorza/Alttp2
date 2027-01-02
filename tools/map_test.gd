extends PlayTest
## Teste do que os dois mapas dizem das salas (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/map_test.tscn
##
## Nas oito dungeons, com todas as salas visitadas, nenhuma etiqueta do mapa da pausa tapa um
## sinal, e toda parte do HUD, o minimapa entre elas, recebe os valores que o desenho dela pede.
## Na v0.13.4 o minimapa sumiu porque recebia um a menos, e o Godot não acusa.
## Na torre, confere o nome dos andares e o alinhamento entre eles, pelos buracos e pelas escadas.
## No mapa da pausa, as dungeons de escada têm um andar por página, que o L e o R trocam, e as
## outras, uma página só (ui/map_floors.gd).

## Os andares do mapa da pausa de cada dungeon que os tem: o nome e quantas salas.
const PAGES := {
	1: {"Subsolo": 2, "Térreo": 10},
	5: {"Térreo": 11, "1º andar": 2},
	6: {"Térreo": 1, "1º andar": 1, "2º andar": 3, "3º andar": 2, "4º andar": 3},
	7: {"Subsolo": 1, "Térreo": 10},
}

const TOWER := 6


func _run() -> void:
	for number: int in range(1, ChapterData.count() + 1):
		await _check_drawn(number)
		_check_pages(number)
		_check_bells(number)
		_check_legend(number)
		_check_stack(number)
		_check_minimap(number)
	await _check_floors()
	await _check_turning()
	await _finish_checks("MAPA")


func _open_dungeon(number: int) -> void:
	if _chapter:
		_chapter.free()
	get_tree().paused = false
	RunSettings.chapter = number
	await _open_chapter(ChapterData.load_number(number))
	_player.invulnerable = true


func _check_drawn(number: int) -> void:
	await _open_dungeon(number)
	for room: Rect2i in _chapter.rooms.all_of(_chapter.map):
		_chapter.rooms.visited[room] = true
	var painter := MapPainter.new(_chapter, MapScreen.scale_for(_chapter.map))
	var covered: Array[Vector2] = []
	for label: Array in painter.labels:
		for mark: Array in painter.marks:
			if (label[1] as Rect2).has_point(mark[1]):
				covered.append(mark[1])
	_expect("%d: nada tapa nada, %s" % [number, covered], covered.is_empty())
	var nameless := painter.kinds.keys().filter(
		func(key: Variant) -> bool: return not MapScreen.NAMES.has(key)
	)
	_expect("%d: tudo tem nome na legenda, %s" % [number, nameless], nameless.is_empty())
	var blank := _blank_panels()
	_expect("%d: toda parte do HUD se desenha, %s" % [number, blank], blank.is_empty())


## As partes do HUD cujo desenho não tem os valores que pede.
func _blank_panels() -> PackedStringArray:
	var blank := PackedStringArray()
	for panel: HudPanel in _in_chapter(HudPanel):
		var paint: Callable = panel.get("_paint")
		var shown: Array = panel.get("_shown")
		if shown and paint.get_argument_count() != shown.size() + 1:
			blank.append(paint.get_method())
	return blank


func _check_floors() -> void:
	await _open_dungeon(TOWER)
	var floors := _chapter.floors
	_expect(
		"torre: na entrada, %s" % _chapter.mode_text(), _chapter.mode_text() == "VI Torre  Térreo"
	)
	var nameless := _chapter.rooms.all_of(_chapter.map).filter(
		func(room: Rect2i) -> bool: return floors.name_of(room).is_empty()
	)
	_expect("torre: toda sala tem andar, %s" % [nameless], nameless.is_empty())
	var landings := _chapter.rooms.drop_landings(_chapter.map, _chapter.data.drops)
	var astray := landings.keys().filter(
		func(hole: Vector2i) -> bool: return not _is_under(hole, landings[hole])
	)
	_expect("torre: quem cai pousa no lugar de baixo, %s" % [astray], astray.is_empty())
	for stairs: String in MapLegend.STAIRWELLS:
		var ends := _chapter.map.slot_groups(stairs)
		if ends.size() == 2:
			var aligned := _is_under(ends[0].position, ends[1].position)
			_expect("torre: a escada %s sai no lugar de cima, %s" % [stairs, ends], aligned)
	await _open_dungeon(1)
	_expect("castelo: sem andares, só o nome", _chapter.mode_text() == ChapterData.name_of(1))


## Todo guizo que troca as barreiras está no mapa, na cor em que ele está na sala. Um golpe muda
## a dos que trocam com ele. Fica trocado, para a legenda de depois ter as duas cores.
func _check_bells(number: int) -> void:
	var bells := _in_chapter(JingleBell)
	var placed := _chapter.map.find_all(MapLegend.BELL).size()
	_expect("%d: os %d guizos azuis no mapa" % [number, placed], _bells_shown() == [placed, 0])
	if bells.is_empty():
		return
	(bells[0] as JingleBell).take_hit(1, Vector2.RIGHT)
	var turned := bells.filter(func(bell: JingleBell) -> bool: return bell.lit).size()
	var shown := _bells_shown()
	_expect(
		"%d: um golpe deixa %d deles laranja no mapa, %s" % [number, turned, shown],
		turned > 0 and shown == [placed - turned, turned]
	)


## Quantos guizos o mapa mostra de azul e de laranja.
func _bells_shown() -> Array[int]:
	var painter := MapPainter.new(_chapter, MapScreen.scale_for(_chapter.map))
	var shown: Array[int] = [0, 0]
	for mark: Array in painter.marks:
		shown[0] += int(mark[0] == &"blue_bell")
		shown[1] += int(mark[0] == &"orange_bell")
	return shown


## Na pausa, com todas as salas vistas, as linhas da legenda não se encavalam, e o botão
## Opções troca os botões pelos volumes e o teclado, e Voltar traz os de antes.
func _check_legend(number: int) -> void:
	var screen: MapScreen = get_tree().get_first_node_in_group("map_screen")
	var pause := _chapter.find_children("*", "PauseMenu", true, false)[0] as PauseMenu
	# A partida põe o Salvar no painel, e a semente, mais uma linha em cima dele.
	for kind: String in ["partida", "semente"]:
		if kind == "semente":
			Progress.seed = 20
		Progress.active = true
		screen.open(pause)
		var line: float = screen.call("_legend_line")
		var fits := line >= MapScreen.LEGEND_TIGHT
		_expect("%d: a legenda da pausa cabe na %s, %.1f" % [number, kind, line], fits)
		Progress.seed = 0
		Progress.active = false
	if number == 1:
		_button(OptionsRows.TEXT, screen).pressed.emit()
		_expect("Opções mostra a Música", _button("Música", screen) != null)
		_button("Voltar", screen).pressed.emit()
		var focused := screen.get_viewport().gui_get_focus_owner() as Button
		_expect("e Voltar devolve o foco a Opções", focused and focused.text == OptionsRows.TEXT)
	screen.close()


## A pilha dos andares fica no canto do pergaminho, e em andar nenhum uma sala passa por baixo.
func _check_stack(number: int) -> void:
	var screen: MapScreen = get_tree().get_first_node_in_group("map_screen")
	screen.open()
	var floors: MapFloors = screen.get("_floors")
	if floors.has_many():
		var stack: Rect2 = screen.call("_stack_floor", floors.levels[-1])
		stack = stack.merge(screen.call("_stack_floor", floors.levels[0]))
		stack.size.x += 2.0 + MapScreen.STACK_KEY
		var under: Array[String] = []
		for level: int in floors.levels:
			screen.set("_level", level)
			screen.call("_paint_map")
			var cell: float = screen.get("_cell")
			var origin: Vector2 = screen.get("_origin")
			for room: Rect2i in floors.rooms_on(level):
				var place := Rect2(origin + room.position * cell, room.size * cell)
				if place.intersects(stack):
					under.append("%s %s" % [MapFloors.name_of(level), place])
		_expect("%d: nada embaixo da pilha %s, %s" % [number, stack, under], under.is_empty())
	screen.close()


## O minimapa do HUD só mostra o andar em que o Giorgino está, e todas as salas dele cabem no papel.
func _check_minimap(number: int) -> void:
	var floors := MapFloors.of(_chapter)
	var rooms := _chapter.rooms
	var start := rooms.current
	for level: int in floors.levels:
		rooms.current = floors.rooms_on(level)[0]
		var minimap := Minimap.new(_chapter)
		var paper := Rect2i(Vector2i.ZERO, Vector2i(minimap.size * ArtTexture.DENSITY))
		var astray: Array[Rect2i] = []
		for room: Rect2i in floors.rooms_on(level):
			if not paper.encloses(minimap.call("_block", room)):
				astray.append(room)
		var told := [number, MapFloors.name_of(level), paper.size, astray]
		_expect("%d: o %s cabe no minimapa de %s, %s" % told, astray.is_empty())
	rooms.current = start


func _check_pages(number: int) -> void:
	var floors := MapFloors.new(_chapter)
	var found := {}
	for level: int in floors.levels:
		found[MapFloors.name_of(level)] = floors.rooms_on(level).size()
	if not floors.has_many():
		found = {}
	_expect("%d: andares do mapa %s" % [number, found], found == PAGES.get(number, {}))
	var entrance := floors.level_of(_chapter.rooms.of_cell(_chapter.exit_cell))
	_expect("%d: a entrada fica no térreo" % number, entrance == 0)


## Na pausa, o mapa abre no andar do Giorgino, o L desce, o R sobe, e nada passa das pontas.
func _check_turning() -> void:
	await _open_dungeon(1)
	var screen: MapScreen = get_tree().get_first_node_in_group("map_screen")
	screen.open()
	_expect("castelo: abre no térreo", screen.shown_level() == 0)
	screen.turn_floor(1)
	_expect("castelo: R no andar de cima não sai do térreo", screen.shown_level() == 0)
	screen.turn_floor(-1)
	_expect("castelo: L desce ao subsolo", screen.shown_level() == -1)
	screen.turn_floor(-1)
	_expect("castelo: L no subsolo fica nele", screen.shown_level() == -1)
	screen.close()
	screen.open()
	_expect("castelo: ao abrir de novo, volta ao andar dele", screen.shown_level() == 0)
	screen.close()


## Se as duas casas ficam no mesmo lugar, em andares diferentes.
func _is_under(one: Vector2i, other: Vector2i) -> bool:
	return (
		Vector2(other) + Vector2.ONE / 2.0
		in _chapter.floors.above_and_below(Vector2(one) + Vector2.ONE / 2.0)
	)
