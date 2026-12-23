class_name MenuKit
## Peças das telas de menu, montadas em código para manter as cenas simples:
## painel, botões com relevo e moldura dourada no foco (ui/frames.gd) e as
## fontes de pixel do jogo (ui/fonts.gd).

const TEXT := Color("f4f1ea")
const FOCUS := Color("f7c53a")
const DISABLED := Color("8290ac")

## Largura mínima dos botões grandes, para uma coluna deles ficar alinhada.
const MIN_WIDTH := 228.0
## Moldura de cada estado do botão. A do foco é vazada e fica por cima. O mouse leva
## o foco ao botão em que se mexe, e só o foco marca a escolha.
const BOXES := {
	&"normal": &"button_normal",
	&"hover": &"button_normal",
	&"pressed": &"button_pressed",
	&"disabled": &"button_off",
	&"focus": &"focus",
}
const COLORS := {
	&"font_color": TEXT,
	&"font_hover_color": TEXT,
	&"font_pressed_color": FOCUS,
	&"font_disabled_color": DISABLED,
	&"font_focus_color": FOCUS,
}


static func label(text: String, font_size: int) -> Label:
	var result := Label.new()
	result.text = text
	result.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	result.add_theme_font_override("font", Fonts.for_size(font_size))
	result.add_theme_font_size_override("font_size", Fonts.real_size(font_size))
	result.add_theme_color_override("font_color", TEXT)
	return result


## Botão de menu. Soa ao confirmar e ao receber o foco pelo direcional. O foco
## inicial da tela fica em silêncio. Com small, usa a fonte pequena, para os
## painéis estreitos.
static func button(text: String, action: Callable, small := false) -> Button:
	var result := Button.new()
	result.text = text
	if not small:
		result.custom_minimum_size.x = MIN_WIDTH
		result.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	result.add_theme_font_override("font", Fonts.SMALL if small else Fonts.BIG)
	result.add_theme_font_size_override("font_size", Fonts.SMALL_SIZE if small else Fonts.BIG_SIZE)
	for state: StringName in COLORS:
		result.add_theme_color_override(state, COLORS[state])
	var padding := Vector2(12.0, 2.0) if small else Vector2(16.0, 4.0)
	for state: StringName in BOXES:
		result.add_theme_stylebox_override(state, Frames.make(BOXES[state], padding))
	result.pressed.connect(Sfx.play.bind(&"menu_confirm"))
	result.pressed.connect(action)
	result.focus_entered.connect(_on_focus)
	result.gui_input.connect(_on_mouse.bind(result))
	# O mouse pode ficar parado em cima de um botão com o foco em outro.
	var paint := result.add_theme_color_override
	result.focus_entered.connect(paint.bind(&"font_hover_color", FOCUS))
	result.focus_exited.connect(paint.bind(&"font_hover_color", TEXT))
	return result


static func _on_mouse(event: InputEvent, button: Button) -> void:
	if event is InputEventMouseMotion and not button.disabled and not button.has_focus():
		button.grab_focus()


static func _on_focus() -> void:
	for action: StringName in [&"ui_up", &"ui_down", &"ui_left", &"ui_right"]:
		if Input.is_action_pressed(action):
			Sfx.play(&"menu_move")
			return


## Um menu só abre com o jogo correndo e o Giorgino de pé.
static func can_open(tree: SceneTree) -> bool:
	var player := Player.find(tree)
	return not tree.paused and (player == null or not player.is_dead())


## Fundo de cor e, no meio da tela, um painel com a coluna de itens do menu.
static func centered_column(parent: Node, background: Color) -> VBoxContainer:
	var fill := ColorRect.new()
	fill.color = background
	fill.set_anchors_preset(Control.PRESET_FULL_RECT)
	fill.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(fill)
	var center := CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	parent.add_child(center)
	return panel_column(center)


## Painel com a coluna de itens, para quem escolhe o lugar dele. O painel é o
## pai da coluna.
static func panel_column(parent: Node) -> VBoxContainer:
	var panel := PanelContainer.new()
	panel.add_theme_stylebox_override("panel", Frames.make(&"panel", Vector2(24.0, 16.0)))
	parent.add_child(panel)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 8)
	panel.add_child(column)
	return column


## Faz um painel chegar deslizando ao lugar dele, vindo de shift de distância.
static func slide_in(panel: Control, at: Vector2, shift: Vector2, time := 0.34) -> void:
	panel.position = at + shift
	panel.visible = true
	var tween := panel.create_tween().set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tween.tween_property(panel, "position", at, time)
