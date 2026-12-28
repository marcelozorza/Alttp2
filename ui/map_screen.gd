class_name MapScreen
extends CanvasLayer
## Tela do mapa da dungeon (pedido de Marcelo em 2026-11-07). Abre com o botão
## de mapa (M no teclado. No controle o mapa fica no Start, com a pausa) e para
## o jogo enquanto está aberta. O mesmo botão, ou o de pausa, fecha.
##
## O botão de pausa abre a mesma tela como pausa (pedido de Marcelo em
## 2026-11-08): o mapa à esquerda e, no painel da direita, o título "Pausa", o modo de
## jogo, a semente, o tempo jogado, os botões do menu de pausa e a legenda. Aberta pelo
## botão de mapa, o painel mostra só o título "Mapa", o modo e a legenda.
##
## O mapa é um pergaminho aberto sobre o piso da dungeon. As salas em que o
## personagem já esteve aparecem com as cores que têm no jogo, e as outras são
## só um rascunho a lápis (ui/map_painter.gd). O chefe tem uma caveira desde o
## começo, como no Link to the Past, a sala atual tem uma moldura dourada e a
## cabeça do Giorgino pula onde ele está. A legenda só traz o que já apareceu
## no mapa, em três grupos separados por um fio: quem e o que buscar, o que fecha o
## caminho e, em tom mais baixo, o chão.

const PAPER: Texture2D = preload("res://art/map_paper.res")
const PAPER_CORNER := Vector2(8.0, 8.0)
## A etiqueta com o nome de um andar.
const LABEL := Color(0.07, 0.05, 0.09, 0.86)
const LABEL_TEXT := Color("fff4b8")
const LABEL_BASE := Vector2(0.0, 11.5)
## Folga entre a borda do pergaminho e o mapa.
const PAPER_MARGIN := 16.0
## Painel da direita e a folga dos lados dele.
const PANEL := Rect2(464.0, 2.0, 174.0, 356.0)
const PANEL_MARGIN := 18.0
const LEGEND_MARGIN := 10.0
## O mínimo entre um nome da segunda coluna e a borda do painel.
const LEGEND_EDGE := 8.0
## Pixels de arte por casa, no mínimo e no máximo.
const MIN_SCALE := 3
const MAX_SCALE := 12

## O piso por baixo do pergaminho fica na penumbra.
const DIM := Color(0.40, 0.38, 0.50)
const SHADOW := Color(0.05, 0.03, 0.08, 0.45)
const PAPER_DROP := Vector2(4.0, 6.0)
const ROOM_DROP := Vector2(2.0, 2.0)

## Altura de cada linha embaixo do título: o capítulo, a semente e o tempo jogado.
const SUBTITLE_LINE := 14.0
const LEGEND_LINE := 15.0
## Na pausa a legenda divide o painel com os botões e o volume. Com linhas mais baixas que
## isto, em que uma letra encosta na outra, o chão sai dela e fica só na tela de mapa. Se
## ainda não couber, o que fecha o caminho também vai de dois em dois, de nome curto.
const LEGEND_TIGHT := 12.0
## O vão entre dois grupos da legenda, com o fio no meio, e o tom do último.
const LEGEND_GAP := 5.0
const LEGEND_THREAD := Color("3e486a")
const FLOOR_TEXT := Color("97abc9")
## O "p" de "Mapa" desce abaixo da linha: o que vem sob ele desce junto. Na
## pausa, o título não tem perna e a altura é toda dos botões.
const MAP_DROP := 4.0
## Lado da amostra da legenda, em pixels de arte.
const LEGEND_SAMPLE := 15
## Da amostra ao nome e à linha dele. O nome mais comprido, o da porta do cata-vento, acaba
## onde acaba o fio.
const LEGEND_NAME := Vector2(17.0, 10.0)
## Onde começa a segunda coluna dos sinais, que têm nome curto e vão de dois em dois.
const LEGEND_HALF := 80.0
## Nome de cada coisa do mapa, na ordem da legenda: os sinais, pela sequência
## na folha deles, e os bloqueios, pelo tipo. O do herói é o do jogo, em project.godot.
const NAMES := {
	&"hero": "",
	&"echo": "Acima e abaixo dele",
	&"skull": "Chefe",
	&"exit": "Saída",
	&"chest": "Baú",
	&"open_chest": "Baú aberto",
	ChapterMap.Block.LOCKED: "Porta trancada",
	ChapterMap.Block.BOSS_DOOR: "Porta do chefe",
	ChapterMap.Block.CRACKED: "Parede rachada",
	ChapterMap.Block.BOARDED: "Parede de tábua",
	ChapterMap.Block.ICE: "Gelo",
	ChapterMap.Block.THICK_ICE: "Gelo grosso",
	ChapterMap.Block.ETERNAL_ICE: "Gelo eterno",
	ChapterMap.Block.IRON_WALL: "Muralha de ferro",
	ChapterMap.Block.FIRE_WALL: "Parede de fogo",
	ChapterMap.Block.GATE: "Grade",
	ChapterMap.Block.SHUTTER: "Porta da arena",
	ChapterMap.Block.BARRIER: "Barreira azul",
	ChapterMap.Block.BARRIER_ALT: "Barreira laranja",
	ChapterMap.Block.TORCH_DOOR: "Porta das tochas",
	ChapterMap.Block.TIMED_GATE: "Porta do botão",
	ChapterMap.Block.EYE_DOOR: "Porta do guizo",
	ChapterMap.Block.PINWHEEL_DOOR: "Porta do cata-vento",
	ChapterMap.Block.LEDGE: "Degrau",
	ChapterMap.Block.TALL_LEDGE: "Degrau duplo",
	&"high": "Chão alto",
	&"stairway": "Escadaria",
	&"stairwell": "Escada",
	&"drop": "Queda",
}

const SHORT_NAMES := {
	ChapterMap.Block.LOCKED: "Cadeado",
	ChapterMap.Block.BOSS_DOOR: "Do chefe",
	ChapterMap.Block.CRACKED: "Rachada",
	ChapterMap.Block.BOARDED: "Tábua",
	ChapterMap.Block.THICK_ICE: "Grosso",
	ChapterMap.Block.ETERNAL_ICE: "Eterno",
	ChapterMap.Block.IRON_WALL: "Muralha",
	ChapterMap.Block.FIRE_WALL: "Fogo",
	ChapterMap.Block.SHUTTER: "Arena",
	ChapterMap.Block.BARRIER: "Azul",
	ChapterMap.Block.BARRIER_ALT: "Laranja",
	ChapterMap.Block.TORCH_DOOR: "Tochas",
	ChapterMap.Block.TIMED_GATE: "Botão",
	ChapterMap.Block.EYE_DOOR: "Guizo",
	ChapterMap.Block.PINWHEEL_DOOR: "Cata-vento",
}

var _canvas := Control.new()
## Aberto pelo botão de pausa: o painel mostra os botões do menu.
var _as_pause := false
## Menu de pausa da cena, dono da ação de sair.
var _pause_menu: PauseMenu
var _buttons := VBoxContainer.new()
## O mapa pintado ao abrir, o lugar dele na tela e o tamanho de uma casa.
var _map: MapPainter
var _origin := Vector2.ZERO
var _cell := 1.0
## Tema da sala atual, para o piso debaixo do pergaminho.
var _theme: DungeonTheme
## Itens da legenda, por chave de NAMES, o nome, a coluna e a linha de cada um, quantos fios
## separam os grupos e as amostras de cor, uma embaixo da outra.
var _legend: Array = []
var _names: Array[String] = []
var _cells: Array[Vector2i] = []
var _threads := 0
var _samples: ArtTexture
var _legend_top := 0.0
## Fase do pisca do último desenho.
var _was_lit := false


func _ready() -> void:
	layer = 11
	process_mode = Node.PROCESS_MODE_ALWAYS
	visible = false
	_canvas.set_anchors_preset(Control.PRESET_FULL_RECT)
	_canvas.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_canvas.draw.connect(_draw_screen)
	add_child(_canvas)
	_buttons.add_theme_constant_override("separation", 4)
	_buttons.position.x = PANEL.position.x + PANEL_MARGIN
	_buttons.size.x = PANEL.size.x - 2.0 * PANEL_MARGIN
	add_child(_buttons)


func _process(_delta: float) -> void:
	if visible and Minimap.blink_on() != _was_lit:
		_canvas.queue_redraw()


func _unhandled_input(event: InputEvent) -> void:
	if visible:
		if event.is_action_pressed("map") or event.is_action_pressed("pause"):
			Sfx.play(&"menu_close")
			close()
			get_viewport().set_input_as_handled()
	elif event.is_action_pressed("map") and MenuKit.can_open(get_tree()):
		open()
		get_viewport().set_input_as_handled()


## Abre o mapa e para o jogo. Com pause_menu, é a tela de pausa: o painel
## ganha os botões do menu de pausa.
func open(pause_menu: PauseMenu = null) -> void:
	_as_pause = pause_menu != null
	_pause_menu = pause_menu
	if not get_tree().paused:
		get_tree().paused = true
		Music.set_paused(true)
	_build_buttons()
	_paint_map()
	visible = true
	_canvas.queue_redraw()
	Sfx.play(&"menu_confirm")


func close() -> void:
	visible = false
	_as_pause = false
	_pause_menu = null
	Music.set_paused(false)
	get_tree().paused = false


## Botões do painel, refeitos a cada abertura: só na pausa.
func _build_buttons() -> void:
	for child: Node in _buttons.get_children():
		_buttons.remove_child(child)
		child.queue_free()
	_legend_top = 40.0 + SUBTITLE_LINE * _subtitles().size()
	if not _as_pause:
		_legend_top += MAP_DROP
		return
	_buttons.position.y = _legend_top
	var resume := MenuKit.button("Continuar", close, true)
	_buttons.add_child(resume)
	if Progress.active:
		_buttons.add_child(SaveButton.make(true))
	_buttons.add_child(MenuKit.button(Flow.leave_text(), _on_exit, true))
	for row: Button in VolumeRow.both():
		_buttons.add_child(row)
	_buttons.add_child(KeysButton.make())
	if ResetButton.ON and Progress.active:
		_buttons.add_child(ResetButton.make())
	_legend_top += _buttons.get_combined_minimum_size().y + 7.0
	resume.grab_focus()


func _seed_text() -> String:
	return "Semente %06d" % Progress.seed if Progress.is_randomized() else ""


## A dungeon e a semente, na mesma linha quando os dois cabem no painel, e, na pausa, o
## tempo jogado.
func _subtitles() -> PackedStringArray:
	var mode := Chapter.find(get_tree()).mode_text()
	var lines: PackedStringArray = [mode]
	if _seed_text():
		var both := mode + "  " + _seed_text()
		var fits := Fonts.width_of(Fonts.SMALL, both) <= PANEL.size.x - LEGEND_MARGIN
		lines = [both] if fits else [mode, _seed_text()]
	if _as_pause:
		lines.append(PauseMenu.played_text(get_tree()))
	return lines


func _on_exit() -> void:
	var menu := _pause_menu
	visible = false
	_as_pause = false
	_pause_menu = null
	menu.leave()


## Área do mapa: o pergaminho sem a margem dele.
static func map_area() -> Rect2:
	return Rect2(PAPER_CORNER, PAPER.get_size()).grow(-PAPER_MARGIN)


## Pixels de arte por casa: o maior inteiro com que o mapa inteiro cabe na
## área dele.
static func scale_for(map: ChapterMap) -> int:
	var area := map_area().size * ArtTexture.DENSITY
	var fit := minf(area.x / maxi(map.width, 1), area.y / maxi(map.height, 1))
	return clampi(floori(fit), MIN_SCALE, MAX_SCALE)


func _paint_map() -> void:
	var chapter := Chapter.find(get_tree())
	_map = null
	if chapter == null:
		return
	var side := scale_for(chapter.map)
	_cell = side / ArtTexture.DENSITY
	_map = MapPainter.new(chapter, side)
	_origin = ArtTexture.snap(map_area().get_center() - _map.rooms.get_size() / 2.0)
	_theme = chapter.theme_of(chapter.rooms.current.position)
	_lay_legend(NAMES.keys().filter(func(key: Variant) -> bool: return _map.kinds.has(key)))
	if _as_pause and _legend_line() < LEGEND_TIGHT:
		_lay_legend(_legend.filter(func(key: Variant) -> bool: return _group_of(key) != 2))
	if _as_pause and _legend_line() < LEGEND_TIGHT:
		_lay_legend(_legend, true)
	_samples = MapPainter.samples(_legend, _theme, LEGEND_SAMPLE)


func _draw_screen() -> void:
	_was_lit = Minimap.blink_on()
	if _map:
		var ground := Rect2(Vector2(TileAtlas.FLOORS[0]) * TileAtlas.TILE, Stage.SCREEN)
		_canvas.draw_texture_rect_region(
			_theme.atlas, Rect2(Vector2.ZERO, Stage.SCREEN), ground, DIM
		)
		_draw_map()
	Frames.draw(_canvas, &"panel", PANEL)
	_center(Fonts.TITLE, "Pausa" if _as_pause else "Mapa", 31.0, MenuKit.FOCUS)
	if _map:
		var drop := 0.0 if _as_pause else MAP_DROP
		var lines := _subtitles()
		for i: int in lines.size():
			_center(Fonts.SMALL, lines[i], 47.0 + drop + SUBTITLE_LINE * i)
		_draw_legend()


func _draw_map() -> void:
	var chapter := Chapter.find(get_tree())
	_canvas.draw_texture(PAPER, PAPER_CORNER + PAPER_DROP, SHADOW)
	_canvas.draw_texture(PAPER, PAPER_CORNER)
	_canvas.draw_texture(_map.sketch, _origin)
	_canvas.draw_texture(_map.rooms, _origin + ROOM_DROP, SHADOW)
	_canvas.draw_texture(_map.rooms, _origin)
	var room := Rect2(chapter.rooms.current)
	_frame(Rect2(_origin + room.position * _cell, room.size * _cell))
	for mark: Array in _map.marks:
		_mark(mark[0], _origin + mark[1])
	for label: Array in _map.labels:
		_draw_label(label[0], Rect2(_origin + label[1].position, label[1].size))
	var player := chapter.player()
	if player:
		var hop := Vector2(0.0, -2.0 if _was_lit else 0.0)
		_mark(&"hero", _origin + player.global_position / ChapterMap.TILE * _cell + hop)


## Moldura dourada em volta da sala atual, com contorno.
func _frame(room: Rect2) -> void:
	_canvas.draw_rect(room.grow(ArtTexture.PIXEL), MapPainter.INK, false, 4.0 * ArtTexture.PIXEL)
	_canvas.draw_rect(room.grow(ArtTexture.PIXEL), MenuKit.FOCUS, false, 2.0 * ArtTexture.PIXEL)


func _draw_label(text: String, place: Rect2) -> void:
	_canvas.draw_rect(place, LABEL)
	_canvas.draw_string(
		Fonts.SMALL,
		ArtTexture.pixel(place.position + LABEL_BASE),
		text,
		HORIZONTAL_ALIGNMENT_CENTER,
		place.size.x,
		Fonts.SMALL_SIZE,
		LABEL_TEXT
	)


## Um sinal da folha, com o meio num ponto da tela.
func _mark(clip: StringName, middle: Vector2) -> void:
	var sheet := MapPainter.MARKS
	sheet.draw(_canvas, sheet.frame(clip, 0), ArtTexture.pixel(middle))


## Texto no meio do painel, com a base em y.
func _center(font: Font, text: String, y: float, color := MenuKit.TEXT) -> void:
	_canvas.draw_string(
		font,
		Vector2(PANEL.position.x, y),
		text,
		HORIZONTAL_ALIGNMENT_CENTER,
		PANEL.size.x,
		Fonts.size_of(font),
		color
	)


## O grupo de um item da legenda: quem e o que buscar, o que fecha e o chão.
static func _group_of(key: Variant) -> int:
	if key is int:
		return 2 if MapPainter.LEDGES.has(key) else 1
	return 0 if MapPainter.MARKS.clips.has(key) else 2


static func _name_of(key: Variant, short: bool) -> String:
	if is_same(key, &"hero"):
		return ProjectSettings.get_setting("application/config/name")
	return SHORT_NAMES.get(key, NAMES[key]) if short else NAMES[key]


## Põe os itens na legenda, um por linha. Os sinais vão de dois em dois, menos o de nome
## comprido, que não cabe na segunda coluna. Com short, o resto também, de nome curto.
func _lay_legend(items: Array, short := false) -> void:
	_legend = items
	_names.clear()
	_cells.clear()
	_threads = 0
	var half := PANEL.size.x - LEGEND_MARGIN - LEGEND_EDGE - LEGEND_HALF - LEGEND_NAME.x
	var cell := Vector2i(1, -1)
	var group := 0
	var reach := 0.0
	for key: Variant in items:
		if _group_of(key) != group:
			group = _group_of(key)
			_threads += 1
			cell.x = 1
		_names.append(_name_of(key, short))
		var width := Fonts.width_of(Fonts.SMALL, _names.back())
		var fits := width <= half and reach < LEGEND_HALF
		var beside := cell.x == 0 and fits and (short or group == 0)
		reach = LEGEND_NAME.x + width
		cell = Vector2i(1, cell.y) if beside else Vector2i(0, cell.y + 1)
		_cells.append(cell)


## Altura de cada linha da legenda, no espaço que sobra no painel.
func _legend_line() -> float:
	var room := PANEL.end.y - 6.0 - _legend_top
	return minf(LEGEND_LINE, (room - _threads * LEGEND_GAP) / (_cells.back().y + 1))


## Legenda no painel, abaixo dos botões. Com muitos itens, as linhas se aproximam para
## caber. As amostras vêm antes dos sinais, e os textos por último, para cada textura ir
## para a tela num pedido só.
func _draw_legend() -> void:
	var line := _legend_line()
	var corner := Vector2(PANEL.position.x + LEGEND_MARGIN, _legend_top)
	var side := Vector2.ONE * LEGEND_SAMPLE / ArtTexture.DENSITY
	var spots: Array[Vector2] = []
	for i: int in _legend.size():
		var cell := Vector2(_cells[i]) * Vector2(LEGEND_HALF, line)
		if i and _group_of(_legend[i]) != _group_of(_legend[i - 1]):
			var thread := ArtTexture.pixel(corner + cell)
			var reach := Vector2(PANEL.size.x - 2.0 * LEGEND_MARGIN, ArtTexture.PIXEL)
			_canvas.draw_rect(Rect2(thread, reach), LEGEND_THREAD)
			corner.y += LEGEND_GAP
		spots.append(ArtTexture.pixel(corner + cell))
		var sample := Rect2(Vector2(0.0, side.y * i), side)
		_canvas.draw_texture_rect_region(_samples, Rect2(spots[i], side), sample)
	for i: int in _legend.size():
		var clip: StringName = MapPainter.mark_of(_legend[i])
		if clip:
			_mark(clip, spots[i] + side / 2.0)
	for i: int in _legend.size():
		var at := spots[i] + LEGEND_NAME
		var color := FLOOR_TEXT if _group_of(_legend[i]) == 2 else MenuKit.TEXT
		_canvas.draw_string(
			Fonts.SMALL, at, _names[i], HORIZONTAL_ALIGNMENT_LEFT, -1, Fonts.SMALL_SIZE, color
		)
