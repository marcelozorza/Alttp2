class_name KeysScreen
extends CanvasLayer
## A tela do teclado (pedido de Marcelo em 2026-12-28): cada ação, com a tecla dela, numa
## linha que se escolhe. Confirmar numa linha faz ela pedir a tecla nova, e a próxima
## tecla apertada fica com a ação (ui/key_bindings.gd). Esc desiste. Embaixo, Padrão volta
## às teclas de fábrica e Voltar fecha a tela.
##
## Abre por cima de quem a chama, na tela de título e na pausa, e devolve o cursor ao botão
## que a abriu.

const SHADE := Color(0.03, 0.03, 0.05, 0.88)
const LAYER := 30
## Largura de uma linha e a folga da tecla até a borda direita dela.
const ROW_WIDTH := 236.0
const KEY_GAP := 10.0
const ROW_GAP := 3
const COLUMN_GAP := 14
const WAITING := "Aperte a tecla"
const NOTE := (
	"Escolha uma ação e aperte a tecla nova. Esc desiste.\n"
	+ "Uma tecla que já tem dono troca de lugar com a antiga."
)
const KEY_COLOR := Color("97abc9")
## Os botões que mexeriam na tela de baixo: no mapa da pausa, o L e o R trocam de andar.
const UNDERNEATH: Array[StringName] = [&"map", &"item_menu", &"item_l", &"item_r"]

## A ação que espera a tecla nova, e a linha e o nome da tecla de cada ação.
var _waiting := &""
var _rows := {}
var _keys := {}
var _back_to: Control
var _defaults: Button


## Abre a tela por cima de parent. Ao fechar, o cursor volta a back_to.
static func open(parent: Node, back_to: Control) -> KeysScreen:
	var screen := KeysScreen.new()
	screen._back_to = back_to
	parent.add_child(screen)
	return screen


func _ready() -> void:
	layer = LAYER
	process_mode = Node.PROCESS_MODE_ALWAYS
	var column := MenuKit.centered_column(self, SHADE, "Teclado", true)
	column.add_theme_constant_override("separation", 6)
	var columns := HBoxContainer.new()
	columns.add_theme_constant_override("separation", COLUMN_GAP)
	column.add_child(columns)
	for actions: Array in KeyBindings.COLUMNS:
		var rows := VBoxContainer.new()
		rows.add_theme_constant_override("separation", ROW_GAP)
		columns.add_child(rows)
		for action: StringName in actions:
			rows.add_child(_make_row(action))
	column.add_child(MenuKit.label(NOTE, Fonts.SMALL, KEY_COLOR))
	var buttons := HBoxContainer.new()
	buttons.alignment = BoxContainer.ALIGNMENT_CENTER
	buttons.add_theme_constant_override("separation", COLUMN_GAP)
	column.add_child(buttons)
	_defaults = MenuKit.button("Padrão", _on_defaults, true)
	buttons.add_child(_defaults)
	var back := MenuKit.button("Voltar", close, true)
	buttons.add_child(back)
	# Para o lado, fora da fila de baixo, o foco subia para a linha de cima.
	back.focus_neighbor_right = NodePath(".")
	_defaults.focus_neighbor_left = NodePath(".")
	_refresh()
	Sfx.play(&"menu_confirm")
	(_rows[KeyBindings.COLUMNS[0][0]] as Button).grab_focus.call_deferred()


func _make_row(action: StringName) -> Button:
	var row := MenuKit.button(KeyBindings.NAMES[action], _listen.bind(action), true)
	row.alignment = HORIZONTAL_ALIGNMENT_LEFT
	row.custom_minimum_size.x = ROW_WIDTH
	var key := MenuKit.label("", Fonts.SMALL, KEY_COLOR)
	key.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	key.mouse_filter = Control.MOUSE_FILTER_IGNORE
	key.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	key.offset_right = -KEY_GAP
	key.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	row.add_child(key)
	row.focus_exited.connect(_give_up.bind(action))
	_rows[action] = row
	_keys[action] = key
	return row


## Antes dos botões e do resto do jogo: a tecla que a linha espera, e o Esc e os botões
## que abririam ou fechariam outra tela por baixo desta. O Start do controle também confirma
## nos menus, mas aqui fecha a tela, como o Esc: se passasse, ele fechava a pausa por baixo,
## e o jogo andava com esta tela aberta.
func _input(event: InputEvent) -> void:
	if not _waiting.is_empty():
		_on_waiting(event)
		return
	if event.is_action_pressed(&"ui_cancel") or event.is_action_pressed(&"pause"):
		get_viewport().set_input_as_handled()
		Sfx.play(&"menu_close")
		close()
	elif event.is_action_pressed(&"ui_accept"):
		return
	elif UNDERNEATH.any(func(action: StringName) -> bool: return event.is_action_pressed(action)):
		get_viewport().set_input_as_handled()


func _on_waiting(event: InputEvent) -> void:
	if event is InputEventMouseButton or event is InputEventMouseMotion:
		return
	get_viewport().set_input_as_handled()
	# O controle não tem tecla a dar, e qualquer botão dele desiste. Nenhum desistia, e quem
	# entrava aqui sem um teclado por perto não saía mais.
	if event is InputEventJoypadButton and event.is_pressed():
		_stop(KEY_ESCAPE)
	var key := event as InputEventKey
	if key and key.pressed and not key.echo:
		_stop(key.physical_keycode)


## Põe a tecla na ação que a esperava. Esc e as teclas guardadas só desistem.
func _stop(code: Key) -> void:
	var action := _waiting
	_waiting = &""
	if KeyBindings.is_reserved(code) or code == KEY_NONE:
		Sfx.play(&"menu_close")
	else:
		KeyBindings.assign(action, code)
		Sfx.play(&"menu_confirm")
	_refresh()
	_rows[action].grab_focus()


func _listen(action: StringName) -> void:
	_waiting = action
	_refresh()


## Sair da linha com o mouse desiste da troca.
func _give_up(action: StringName) -> void:
	if _waiting == action:
		_waiting = &""
		_refresh()


func _on_defaults() -> void:
	KeyBindings.restore_defaults()
	_refresh()
	_rows[KeyBindings.COLUMNS[0][0]].grab_focus()


func _refresh() -> void:
	for action: StringName in _keys:
		var key: Label = _keys[action]
		var waiting := action == _waiting
		key.text = WAITING if waiting else KeyBindings.name_of(action)
		key.add_theme_color_override(&"font_color", MenuKit.FOCUS if waiting else KEY_COLOR)
	_defaults.disabled = KeyBindings.is_default()


func close() -> void:
	queue_free()
	if is_instance_valid(_back_to) and _back_to.is_inside_tree():
		_back_to.grab_focus()
