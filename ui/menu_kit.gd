class_name MenuKit
## Peças das telas de menu, montadas em código para manter as cenas simples:
## painel, botões com relevo e moldura dourada no foco (ui/frames.gd) e as
## fontes de pixel do jogo (ui/fonts.gd).

const TEXT := Color("f4f1ea")
const FOCUS := Color("f7c53a")
const DISABLED := Color("8290ac")

## Largura mínima dos botões grandes, para uma coluna deles ficar alinhada.
const MIN_WIDTH := 228.0
## Altura do título dentro de um painel, com a folga até o primeiro botão.
const INNER_TITLE_HEIGHT := 34.0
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


static func label(text: String, font: Font = Fonts.SMALL, color := TEXT) -> Label:
	var result := Label.new()
	result.text = text
	result.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	result.add_theme_font_override("font", font)
	result.add_theme_font_size_override("font_size", Fonts.size_of(font))
	result.add_theme_color_override("font_color", color)
	return result


## O título de uma tela, na letra dos títulos e em ouro.
static func title(text: String) -> Label:
	return label(text, Fonts.TITLE, FOCUS)


## Botão de menu, com relevo. Com small, usa a fonte pequena, para os painéis
## estreitos.
static func button(text: String, action: Callable, small := false) -> Button:
	var result := bare_button(text, action, Fonts.SMALL if small else Fonts.BIG)
	if not small:
		result.custom_minimum_size.x = MIN_WIDTH
		result.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	var padding := Vector2(7.0, 2.0) if small else Vector2(16.0, 4.0)
	for state: StringName in BOXES:
		result.add_theme_stylebox_override(state, Frames.make(BOXES[state], padding))
	return result


## Uma opção só de letra, sem caixa, que fica em ouro quando escolhida. Soa ao confirmar
## e ao receber o foco pelo direcional. O foco inicial da tela fica em silêncio.
static func bare_button(text: String, action: Callable, font: Font, color := TEXT) -> Button:
	var result := Button.new()
	result.text = text
	result.add_theme_font_override("font", font)
	result.add_theme_font_size_override("font_size", Fonts.size_of(font))
	for state: StringName in COLORS:
		result.add_theme_color_override(state, COLORS[state] if COLORS[state] != TEXT else color)
	for state: StringName in BOXES:
		result.add_theme_stylebox_override(state, StyleBoxEmpty.new())
	result.pressed.connect(Sfx.play.bind(&"menu_confirm"))
	result.pressed.connect(action)
	result.focus_entered.connect(_on_focus)
	result.gui_input.connect(_on_mouse.bind(result))
	# O mouse pode ficar parado em cima de um botão com o foco em outro.
	var paint := result.add_theme_color_override
	result.focus_entered.connect(paint.bind(&"font_hover_color", FOCUS))
	result.focus_exited.connect(paint.bind(&"font_hover_color", color))
	return result


## Um botão que pergunta antes de agir desiste quando o cursor sai dele ou com o cancelar, que
## então não passa adiante e não fecha a tela.
static func let_give_up(button: Button, is_asking: Callable, give_up: Callable) -> void:
	button.focus_exited.connect(give_up)
	button.gui_input.connect(
		func(event: InputEvent) -> void:
			if event.is_action_pressed(&"ui_cancel") and is_asking.call():
				button.accept_event()
				Sfx.play(&"menu_close")
				give_up.call()
	)


static func _on_mouse(event: InputEvent, under: Button) -> void:
	if event is InputEventMouseMotion and not under.disabled and not under.has_focus():
		under.grab_focus()


static func _on_focus() -> void:
	for action: StringName in [&"ui_up", &"ui_down", &"ui_left", &"ui_right"]:
		if Input.is_action_pressed(action):
			Sfx.play(&"menu_move")
			return


## Um menu só abre com o jogo correndo e o Giorgino de pé.
static func can_open(tree: SceneTree) -> bool:
	var player := Player.find(tree)
	return not tree.paused and (player == null or not player.is_dead())


## Fundo de cor e, no meio da tela, o título e um painel com a coluna de itens do menu.
## Com inside, o título fica dentro do painel, para quando o jogo aparece no fundo.
static func centered_column(
	parent: Node, background: Color, heading: String, inside := false
) -> VBoxContainer:
	var fill := ColorRect.new()
	fill.color = background
	fill.set_anchors_preset(Control.PRESET_FULL_RECT)
	fill.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(fill)
	var center := CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	parent.add_child(center)
	if not inside:
		return panel_column(titled_block(center, title(heading)))
	var column := panel_column(center)
	var inner := title(heading)
	inner.custom_minimum_size.y = INNER_TITLE_HEIGHT
	column.add_child(inner)
	return column


## O título de uma tela e o que vem embaixo dele, para quem escolhe o lugar dos dois.
static func titled_block(parent: Node, heading: Label) -> VBoxContainer:
	var block := VBoxContainer.new()
	block.add_theme_constant_override("separation", 8)
	parent.add_child(block)
	block.add_child(heading)
	return block


## Painel com a coluna de itens, no meio de quem o recebe. Embaixo de um título mais largo que
## ele, cresce até a largura do título.
static func panel_column(parent: Node, padding := Vector2(24.0, 16.0)) -> VBoxContainer:
	var panel := PanelContainer.new()
	panel.add_theme_stylebox_override("panel", Frames.make(&"panel", padding))
	parent.add_child(panel)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 8)
	panel.add_child(column)
	return column


## Contorno escuro em volta da letra pequena de uma opção sem caixa, para ela se ler
## sobre a pintura. A dos títulos já o traz no desenho. Serve também a um texto solto.
static func outline(option: Control) -> void:
	var edge := Control.new()
	edge.show_behind_parent = true
	edge.mouse_filter = Control.MOUSE_FILTER_IGNORE
	edge.set_anchors_preset(Control.PRESET_FULL_RECT)
	edge.draw.connect(_draw_outline.bind(edge, str(option.get(&"text"))))
	option.add_child(edge)


static func _draw_outline(edge: Control, text: String) -> void:
	var font := Fonts.SMALL
	var written := Vector2(Fonts.width_of(font, text), font.get_height(Fonts.SMALL_SIZE))
	var corner := (edge.size - written) / 2.0 + Vector2(0.0, font.get_ascent(Fonts.SMALL_SIZE))
	for x: int in range(-1, 2):
		for y: int in range(-1, 2):
			var at := corner + Vector2(x, y) * ArtTexture.PIXEL
			edge.draw_string(
				font, at, text, HORIZONTAL_ALIGNMENT_LEFT, -1, Fonts.SMALL_SIZE, MapPainter.INK
			)


## Faz um painel chegar deslizando ao lugar dele, vindo de shift de distância.
static func slide_in(panel: Control, at: Vector2, shift: Vector2, time := 0.34) -> void:
	panel.position = at + shift
	panel.visible = true
	var tween := panel.create_tween().set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tween.tween_property(panel, "position", at, time)
