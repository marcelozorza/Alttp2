class_name MapScreen
extends CanvasLayer
## Tela do mapa da dungeon (pedido de Marcelo em 2026-11-07). Abre com o botão
## de mapa (M no teclado. Select passou ao menu de itens em 2026-12-04, e no
## controle o mapa fica no Start, com a pausa) e para o jogo enquanto está
## aberta. O mesmo botão, ou o de pausa, fecha.
## O botão de pausa abre a mesma tela como pausa (pedido de Marcelo em
## 2026-11-08, "redesenhar o menu para caber junto na tela de pause com o
## mapa"): o mapa à esquerda e, no painel da direita, o título "Pausa", o modo
## de jogo, a seed, os botões Continuar e Sair e a legenda. Aberta pelo botão
## de mapa, o painel mostra só o título "Mapa", o modo e a legenda.
##
## O mapa inteiro é pintado casa por casa ao abrir (ui/map_painter.gd),
## ampliado o máximo que cabe na tela. Nas salas em que o personagem já esteve
## aparece o detalhe: o chão em três tons pela altura, as paredes, os baús
## fechados em dourado e os abertos escuros, as portas trancadas, a porta do
## chefe, as paredes rachadas, o gelo e o gelo grosso, os degraus e as grades,
## nas cores que têm no jogo. Um
## bloqueio já removido vira chão. As salas não vistas são blocos sombreados,
## sem nada dentro. O chefe aparece com uma caveira desde o começo, como no
## mapa do Link to the Past, e o personagem é um ponto que pisca. A legenda
## fica no painel.

## Margem em volta do mapa e largura do painel da direita, em pixels.
const MARGIN := 8.0
const PANEL_WIDTH := 176.0
const LEGEND_LINE := 15.0
const LEGEND_SAMPLE := 15
const SCREEN := Vector2(640.0, 360.0)
## Pixels de arte por casa, no mínimo e no máximo.
const MIN_SCALE := 3
const MAX_SCALE := 12

const BACKGROUND := Color("120d18")
const PLAYER_COLOR := Color("ffffff")
const PLAYER_EDGE := Color("120d18")
## Itens da legenda: texto e o que a amostra mostra.
const LEGEND := [
	["Baú", "chest"],
	["Baú aberto", "open_chest"],
	["Porta trancada", "locked"],
	["Porta do chefe", "boss_door"],
	["Chefe", "skull"],
	["Parede rachada", "cracked"],
	["Gelo", "ice"],
	["Gelo grosso", "thick_ice"],
	["Degrau", "ledge"],
	["Grade", "gate"],
	["Chão alto", "high"],
	["Giorgino", "player"],
]

var _canvas: Control
## Aberto pelo botão de pausa: o painel mostra os botões do menu.
var _as_pause := false
## Menu de pausa da cena, dono da ação de sair.
var _pause_menu: PauseMenu
var _buttons: VBoxContainer
var _seed_label: Label
## O mapa pintado ao abrir, o lugar dele na tela e os pixels por casa.
var _map_image: ArtTexture
var _map_origin := Vector2.ZERO
var _map_scale := MIN_SCALE
var _samples := {}
## Fase do pisca do último desenho.
var _was_lit := false
## Onde a legenda começa, abaixo do texto e dos botões do painel.
var _legend_top := 0.0


func _ready() -> void:
	layer = 11
	process_mode = Node.PROCESS_MODE_ALWAYS
	visible = false
	var fill := ColorRect.new()
	fill.color = BACKGROUND
	fill.set_anchors_preset(Control.PRESET_FULL_RECT)
	fill.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(fill)
	_canvas = Control.new()
	_canvas.set_anchors_preset(Control.PRESET_FULL_RECT)
	_canvas.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_canvas.draw.connect(_draw_map)
	add_child(_canvas)
	_buttons = VBoxContainer.new()
	_buttons.add_theme_constant_override("separation", 6)
	_buttons.position = Vector2(SCREEN.x - PANEL_WIDTH + 2.0 * MARGIN, 76.0)
	_buttons.size = Vector2(PANEL_WIDTH - 4.0 * MARGIN, 0.0)
	add_child(_buttons)
	_seed_label = MenuKit.label("", Fonts.SMALL_SIZE)
	_seed_label.position = Vector2(SCREEN.x - PANEL_WIDTH, 52.0)
	_seed_label.size = Vector2(PANEL_WIDTH, 20.0)
	add_child(_seed_label)


func _process(_delta: float) -> void:
	if visible and Minimap.blink_on() != _was_lit:
		_canvas.queue_redraw()


func _unhandled_input(event: InputEvent) -> void:
	if visible:
		if event.is_action_pressed("map") or event.is_action_pressed("pause"):
			close()
			get_viewport().set_input_as_handled()
	elif event.is_action_pressed("map") and not get_tree().paused and not _player_is_dead():
		open()
		get_viewport().set_input_as_handled()


## Abre o mapa e para o jogo. Com pause_menu, é a tela de pausa: o painel
## ganha os botões Continuar e o de sair do menu de pausa.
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
	_seed_label.text = ""
	if Progress.active and Progress.seed != 0:
		_seed_label.text = "Semente %06d" % Progress.seed
	var top := 74.0 if _seed_label.text != "" else 60.0
	_buttons.position.y = top
	_legend_top = top
	if not _as_pause:
		return
	var resume := MenuKit.button("Continuar", close, true)
	_buttons.add_child(resume)
	_buttons.add_child(MenuKit.button(_pause_menu.exit_text, _on_exit, true))
	_legend_top = top + _buttons.get_combined_minimum_size().y + 10.0
	resume.grab_focus()


func _on_exit() -> void:
	var menu := _pause_menu
	visible = false
	_as_pause = false
	_pause_menu = null
	menu.leave()


func _player_is_dead() -> bool:
	var player := get_tree().get_first_node_in_group("player") as Player
	return player != null and player.is_dead()


func _chapter() -> Chapter:
	return get_tree().get_first_node_in_group("chapter") as Chapter


## Área do mapa: a tela à esquerda do painel, com margem.
static func map_area() -> Rect2:
	return Rect2(
		Vector2(MARGIN, MARGIN), SCREEN - Vector2(PANEL_WIDTH + 2.0 * MARGIN, 2.0 * MARGIN)
	)


## Pixels de arte por casa: o maior inteiro com que o mapa inteiro cabe na
## área à esquerda do painel.
static func scale_for(map: ChapterMap) -> int:
	var area := map_area().size * ArtTexture.DENSITY
	var fit := minf(area.x / maxi(map.width, 1), area.y / maxi(map.height, 1))
	return clampi(floori(fit), MIN_SCALE, MAX_SCALE)


func _paint_map() -> void:
	var chapter := _chapter()
	_map_image = null
	if chapter == null:
		return
	_map_scale = scale_for(chapter.map)
	_map_image = MapPainter.paint(chapter, _map_scale)
	var area := map_area()
	_map_origin = ArtTexture.snap(area.position + (area.size - _map_image.get_size()) / 2.0)


func _draw_map() -> void:
	_was_lit = Minimap.blink_on()
	var panel := Rect2(SCREEN.x - PANEL_WIDTH, 2.0, PANEL_WIDTH - 2.0, SCREEN.y - 4.0)
	Frames.draw(_canvas, &"panel", panel)
	_center(Fonts.BIG, Fonts.BIG_SIZE, "Pausa" if _as_pause else "Mapa", 32.0)
	var chapter := _chapter()
	if chapter == null or _map_image == null:
		return
	_center(Fonts.SMALL, Fonts.SMALL_SIZE, chapter.mode_text(), 50.0)
	_canvas.draw_texture(_map_image, _map_origin)
	var player := get_tree().get_first_node_in_group("player") as Node2D
	if player and _was_lit:
		var cell := (player.global_position / float(ChapterMap.TILE)).floor()
		var side := _map_scale / ArtTexture.DENSITY
		var pixel := 1.0 / ArtTexture.DENSITY
		var dot := Rect2(_map_origin + cell * side, Vector2.ONE * side).grow(2.0 * pixel)
		_canvas.draw_rect(dot, PLAYER_EDGE)
		_canvas.draw_rect(dot.grow(-pixel), PLAYER_COLOR)
	_draw_legend()


## Texto no meio do painel, com a base em y.
func _center(font: Font, font_size: int, text: String, y: float) -> void:
	_canvas.draw_string(
		font,
		Vector2(SCREEN.x - PANEL_WIDTH, y),
		text,
		HORIZONTAL_ALIGNMENT_CENTER,
		PANEL_WIDTH,
		font_size,
		MenuKit.TEXT
	)


## Legenda no painel da direita, um item por linha, abaixo dos botões.
func _draw_legend() -> void:
	var x := SCREEN.x - PANEL_WIDTH + 2.0 * MARGIN
	for i: int in LEGEND.size():
		var kind: String = LEGEND[i][1]
		if not _samples.has(kind):
			_samples[kind] = MapPainter.sample(kind, LEGEND_SAMPLE)
		var y := roundf(_legend_top / 2.0) * 2.0 + i * LEGEND_LINE
		_canvas.draw_texture(_samples[kind], ArtTexture.pixel(Vector2(x, y)))
		_canvas.draw_string(
			Fonts.SMALL,
			Vector2(x + 18.0, y + 9.0),
			LEGEND[i][0],
			HORIZONTAL_ALIGNMENT_LEFT,
			-1,
			Fonts.SMALL_SIZE,
			MenuKit.TEXT
		)
