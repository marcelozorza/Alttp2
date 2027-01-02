extends PlayTest
## As teclas do teclado (ui/key_bindings.gd) e a tela que as troca (ui/keys_screen.gd), rodado
## pelo Godot sem tela junto com o teste de fumaça (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/keys_test.tscn
##
## O padrão, a troca pela tela com teclas de verdade, a tecla que já tinha dono trocando de
## lugar, o Esc que desiste, os menus que seguem as teclas novas, o arquivo gravado, o
## estragado e o Padrão.

const STAGE := preload("res://stage/stage.tscn")
const CHANGE := 70
## O padrão pedido em 2026-12-28: WASD anda e o losango do SNES fica em I, J, K e L.
const DEFAULTS := {
	&"move_up": KEY_W,
	&"move_down": KEY_S,
	&"move_left": KEY_A,
	&"move_right": KEY_D,
	&"pause": KEY_ESCAPE,
	&"item_menu": KEY_TAB,
	&"map": KEY_M,
	&"attack": KEY_K,
	&"item_y": KEY_J,
	&"item_x": KEY_I,
	&"item_a": KEY_L,
	&"item_l": KEY_U,
	&"item_r": KEY_O,
	&"lock_facing": KEY_SHIFT,
}

var _stage := STAGE.instantiate() as Stage


func _run() -> void:
	_check_defaults()
	get_tree().root.add_child(_stage)
	await _frames(CHANGE)
	_expect("o S desce nos menus", _menu_has(&"ui_down", KEY_S))
	_expect("e o K confirma", _menu_has(&"ui_accept", KEY_K))
	await _check_screen()
	_check_file()
	await _finish_checks("TECLADO")


func _check_defaults() -> void:
	for action: StringName in DEFAULTS:
		var key: Key = DEFAULTS[action]
		_expect(
			"%s fica em %s" % [action, OS.get_keycode_string(key)],
			KeyBindings.key_of(action) == key
		)
	var keys := KeyBindings.actions().map(KeyBindings.key_of)
	_expect("nenhuma tecla faz duas coisas", not KeyBindings._repeats(keys))
	_expect("toda ação trocável está na tela", KeyBindings.actions().size() == DEFAULTS.size())
	_expect("o padrão não tem tecla repetida", KeyBindings.is_default())


func _check_screen() -> void:
	var title := _stage.scene()
	(title.get("_options") as Button).grab_focus()
	await _key(KEY_ENTER)
	_focus_is("Opções, no título, abre em", "Música")
	await _key(KEY_DOWN)
	await _key(KEY_DOWN)
	await _key(KEY_ENTER)
	var screen := _screen()
	_expect("Teclado abre a tela", screen != null)
	_focus_is("a tela abre em", "Cima")
	var rows := screen.find_children("*", "Button", true, false)
	var back: Button = rows.filter(func(row: Button) -> bool: return row.text == "Voltar")[0]
	back.grab_focus()
	await _key(KEY_RIGHT)
	_focus_is("para a direita, Voltar fica em", "Voltar")
	(rows[0] as Button).grab_focus()
	await _key(KEY_ENTER)
	_expect("confirmar pede a tecla", _label_of("Cima") == KeysScreen.WAITING)
	await _key(KEY_UP)
	_expect("a seta vai para Cima", KeyBindings.key_of(&"move_up") == KEY_UP)
	_expect("e o menu sobe com ela", _menu_has(&"ui_up", KEY_UP))
	_expect("e não mais com o W", not _menu_has(&"ui_up", KEY_W))
	_focus_is("e o foco fica em", "Cima")
	await _key(KEY_ENTER)
	await _key(KEY_K)
	_expect("o K, da espada, vai para Cima", KeyBindings.key_of(&"move_up") == KEY_K)
	_expect("e a espada fica com a seta", KeyBindings.key_of(&"attack") == KEY_UP)
	_expect("que nos menus só anda", not _menu_has(&"ui_accept", KEY_UP))
	await _key(KEY_ENTER)
	for button: JoyButton in [JOY_BUTTON_B, JOY_BUTTON_START, JOY_BUTTON_DPAD_DOWN]:
		await _joy(button)
		_expect("o botão %d do controle desiste" % button, _label_of("Cima") == "K")
		await _joy(JOY_BUTTON_A)
		_expect("e o B pede de novo", _label_of("Cima") == KeysScreen.WAITING)
	await _joy(JOY_BUTTON_A)
	await _key(KEY_ENTER)
	await _key(KEY_ESCAPE)
	_expect("Esc desiste", KeyBindings.key_of(&"move_up") == KEY_K)
	_expect("e a tela segue aberta", is_instance_valid(screen) and screen.is_inside_tree())
	await _key(KEY_ENTER)
	await _key(KEY_F11)
	_expect("o F11 da tela cheia não vai para ação", KeyBindings.key_of(&"move_up") == KEY_K)
	_expect("e a linha segue esperando", _label_of("Cima") == KeysScreen.WAITING)
	Stage.toggle_fullscreen()
	await _key(KEY_ESCAPE)
	var saved := ConfigFile.new()
	_expect("a troca fica gravada", saved.load(KeyBindings.path) == OK)
	_expect("com a tecla nova", int(saved.get_value(KeyBindings.SECTION, "move_up", 0)) == KEY_K)
	await _key(KEY_ESCAPE)
	_expect("Esc fecha a tela", not is_instance_valid(screen) or not screen.is_inside_tree())
	_focus_is("e o foco volta a", "Teclado")
	# O Start do controle confirma nos menus e é a pausa: aqui ele só fecha a tela, para
	# não soltar o jogo da pausa por baixo dela.
	await _key(KEY_ENTER)
	screen = _screen()
	await _joy(JOY_BUTTON_START)
	_expect("o Start fecha a tela", not is_instance_valid(screen) or not screen.is_inside_tree())
	_focus_is("e o foco volta a", "Teclado")
	await _joy(JOY_BUTTON_START)
	_focus_is("mais um Start fecha as opções, e o foco volta a", "Opções")


## O jogo aberto de novo lê o arquivo, e o estragado fica de fora. Padrão volta ao começo.
func _check_file() -> void:
	KeyBindings.restore_defaults()
	_expect("Padrão apaga o arquivo", not FileAccess.file_exists(KeyBindings.path))
	var file := ConfigFile.new()
	file.set_value(KeyBindings.SECTION, "attack", KEY_SPACE)
	file.save(KeyBindings.path)
	KeyBindings.load_saved()
	_expect("o arquivo põe a espada no espaço", KeyBindings.key_of(&"attack") == KEY_SPACE)
	_expect("e o resto fica no padrão", KeyBindings.key_of(&"item_a") == KEY_L)
	KeyBindings.restore_defaults()
	file.set_value(KeyBindings.SECTION, "item_a", KEY_SPACE)
	file.save(KeyBindings.path)
	KeyBindings.load_saved()
	_expect("um arquivo com tecla repetida fica de fora", KeyBindings.is_default())
	KeyBindings.restore_defaults()


func _screen() -> KeysScreen:
	for node: Node in _stage.find_children("*", "CanvasLayer", true, false):
		if node is KeysScreen:
			return node
	return null


func _label_of(text: String) -> String:
	for button: Node in _screen().find_children("*", "Button", true, false):
		if (button as Button).text == text:
			return (button.get_child(0) as Label).text
	return ""


func _menu_has(menu: StringName, key: Key) -> bool:
	for event: InputEvent in InputMap.action_get_events(menu):
		var pressed := event as InputEventKey
		if pressed and pressed.physical_keycode == key:
			return true
	return false


func _focus_is(what: String, text: String) -> void:
	var focused := _stage.get_viewport().gui_get_focus_owner() as Button
	var deeper := _stage.scene().get_viewport().gui_get_focus_owner() as Button
	if deeper:
		focused = deeper
	var found := focused.text if focused else "nada"
	_expect("%s %s (%s)" % [what, text, found], found == text)
