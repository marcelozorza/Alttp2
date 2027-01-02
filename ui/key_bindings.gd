class_name KeyBindings
## As teclas do teclado de cada ação, que o jogador troca na tela do teclado
## (ui/keys_screen.gd). Pedido de Marcelo em 2026-12-28: um padrão que faça sentido e
## liberdade total para pôr cada ação na tecla que quiser, movimento incluído.
##
## O padrão está em project.godot e repete o controle de SNES no teclado: WASD anda, e o
## losango dos botões fica embaixo da mão direita, na mesma posição do controle (I em cima
## é o X, J à esquerda é o Y, L à direita é o A, K embaixo é o B, a espada). U e O, logo
## acima, são o L e o R. Shift é o gatilho que trava a frente, Tab é o Select, Esc é o
## Start e M é o mapa.
##
## Cada ação tem uma tecla só. Uma tecla que já tem dono troca de lugar: a ação que a tinha
## fica com a tecla antiga da que a recebeu, e nenhuma tecla faz duas coisas. Os botões do
## controle não mudam aqui.
##
## Os menus andam com as setas e também com as teclas de andar, e confirmam com Enter e
## também com a tecla da espada, como o B do controle. As setas, o Enter e o Esc são só dos
## menus: com a espada na seta para baixo, descer no título até Sair fechava o jogo.
##
## Cancelar é o Esc e o botão da direita do controle, o A do SNES e B do Xbox. O Godot só dá o
## Esc a essa ação, e quem jogava no controle não tinha com que voltar (2027-01-01).
##
## A escolha fica em user://teclas.cfg, fora da partida salva, e vale para todas as partidas.
## O palco a carrega ao abrir o jogo. Os testes, que rodam sem palco, usam o padrão.

const SECTION := "teclas"
## As ações que o jogador troca, na ordem da tela: a primeira coluna e a segunda.
const COLUMNS: Array[Array] = [
	[&"move_up", &"move_down", &"move_left", &"move_right", &"pause", &"item_menu", &"map"],
	[&"attack", &"item_y", &"item_x", &"item_a", &"item_l", &"item_r", &"lock_facing"],
]
## O nome de cada ação na tela, com o botão do controle de SNES entre parênteses.
const NAMES := {
	&"move_up": "Cima",
	&"move_down": "Baixo",
	&"move_left": "Esquerda",
	&"move_right": "Direita",
	&"pause": "Pausa (Start)",
	&"item_menu": "Itens (Select)",
	&"map": "Mapa",
	&"attack": "Espada (B)",
	&"item_y": "Item (Y)",
	&"item_x": "Item (X)",
	&"item_a": "Item (A)",
	&"item_l": "Item (L)",
	&"item_r": "Item (R)",
	&"lock_facing": "Travar a frente",
}
## Teclas que não vão para nenhuma ação: Esc cancela a troca e F11 põe em tela cheia. O
## Esc só fica na pausa pelo padrão.
const RESERVED: Array[Key] = [KEY_ESCAPE, KEY_F11]
## O nome das teclas que o Godot escreve em inglês ou que a fonte do jogo não tem.
const KEY_NAMES := {
	KEY_SPACE: "Espaço",
	KEY_ESCAPE: "Esc",
	KEY_ENTER: "Enter",
	KEY_KP_ENTER: "Enter",
	KEY_BACKSPACE: "Apagar",
	KEY_TAB: "Tab",
	KEY_SHIFT: "Shift",
	KEY_CTRL: "Ctrl",
	KEY_ALT: "Alt",
	KEY_CAPSLOCK: "Caps Lock",
	KEY_UP: "Seta cima",
	KEY_DOWN: "Seta baixo",
	KEY_LEFT: "Seta esquerda",
	KEY_RIGHT: "Seta direita",
	KEY_NONE: "Nenhuma",
}
## Cada ação dos menus e a ação do jogo cuja tecla ela também aceita.
const MENU := {
	&"ui_up": &"move_up",
	&"ui_down": &"move_down",
	&"ui_left": &"move_left",
	&"ui_right": &"move_right",
	&"ui_accept": &"attack",
}

const CANCEL := &"ui_cancel"
## Pelo lugar dele no controle, como o Godot conta: é o A do SNES.
const CANCEL_BUTTON := JOY_BUTTON_B

## O arquivo da escolha. Os testes o trocam, para não mexer no de quem joga.
static var path := "user://teclas.cfg"
## A tecla de cada ação em project.godot, e as teclas próprias de cada ação dos menus.
static var _defaults := {}
static var _menu_base := {}


## Todas as ações que o jogador troca.
static func actions() -> Array[StringName]:
	var result: Array[StringName] = []
	for column: Array in COLUMNS:
		result.append_array(column)
	return result


## Lê a escolha gravada e a põe no jogo, e leva as teclas de andar e a da espada aos
## menus. Um arquivo estragado, com tecla repetida, fica de fora, e vale o padrão.
static func load_saved() -> void:
	_prepare()
	var file := ConfigFile.new()
	if file.load(path) == OK:
		var chosen := {}
		for action: StringName in actions():
			chosen[action] = int(file.get_value(SECTION, action, _defaults[action]))
		if not _repeats(chosen.values()):
			for action: StringName in actions():
				_bind(action, chosen[action])
	_sync_menus()
	_give_cancel_button()


static func key_of(action: StringName) -> Key:
	_prepare()
	return _read(action)


## O nome da tecla de uma ação, como está escrito nela no teclado do jogador.
static func name_of(action: StringName) -> String:
	return key_name(key_of(action))


static func key_name(key: Key) -> String:
	if KEY_NAMES.has(key):
		return KEY_NAMES[key]
	# Sem tela, nos testes, não há teclado para dizer a letra que está na tecla.
	if DisplayServer.get_name() == "headless":
		return OS.get_keycode_string(key)
	return OS.get_keycode_string(DisplayServer.keyboard_get_keycode_from_physical(key))


static func is_reserved(key: Key) -> bool:
	return key in RESERVED


## Põe a tecla na ação. A ação que já a tinha fica com a tecla antiga desta.
static func assign(action: StringName, key: Key) -> void:
	_prepare()
	var old := _read(action)
	for other: StringName in actions():
		if other != action and _read(other) == key:
			_bind(other, old)
	_bind(action, key)
	_sync_menus()
	_save()


## Volta ao padrão e apaga a escolha gravada.
static func restore_defaults() -> void:
	_prepare()
	for action: StringName in actions():
		_bind(action, _defaults[action])
	_sync_menus()
	if FileAccess.file_exists(path):
		DirAccess.remove_absolute(path)


static func is_default() -> bool:
	_prepare()
	for action: StringName in actions():
		if _read(action) != _defaults[action]:
			return false
	return true


## Guarda o padrão antes de qualquer troca.
static func _prepare() -> void:
	if not _defaults.is_empty():
		return
	for action: StringName in actions():
		_defaults[action] = _read(action)
	for menu: StringName in MENU:
		_menu_base[menu] = InputMap.action_get_events(menu).filter(
			func(event: InputEvent) -> bool: return event is InputEventKey
		)


static func _read(action: StringName) -> Key:
	for event: InputEvent in InputMap.action_get_events(action):
		var key := event as InputEventKey
		if key:
			return key.physical_keycode
	return KEY_NONE


## Troca a tecla da ação e deixa os botões do controle como estão.
static func _bind(action: StringName, key: Key) -> void:
	_erase_keys(action)
	if key != KEY_NONE:
		InputMap.action_add_event(action, _event(key))


static func _erase_keys(action: StringName) -> void:
	for event: InputEvent in InputMap.action_get_events(action):
		if event is InputEventKey:
			InputMap.action_erase_event(action, event)


static func _event(key: Key) -> InputEventKey:
	var event := InputEventKey.new()
	event.physical_keycode = key
	return event


## As teclas próprias de cada ação dos menus, e mais a da ação do jogo que ela segue.
static func _sync_menus() -> void:
	for menu: StringName in MENU:
		_erase_keys(menu)
		for event: InputEvent in _menu_base[menu]:
			InputMap.action_add_event(menu, event)
		var key := _read(MENU[menu])
		if key != KEY_NONE and not _belongs_to_another(key, menu):
			InputMap.action_add_event(menu, _event(key))


## Se a tecla é própria de outra ação dos menus, que não menu.
static func _belongs_to_another(key: Key, menu: StringName) -> bool:
	for other: StringName in _menu_base:
		for event: InputEventKey in _menu_base[other]:
			if other != menu and key in [event.keycode, event.physical_keycode]:
				return true
	return key == KEY_ESCAPE


static func _give_cancel_button() -> void:
	var event := InputEventJoypadButton.new()
	event.button_index = CANCEL_BUTTON
	event.device = -1
	if not InputMap.action_has_event(CANCEL, event):
		InputMap.action_add_event(CANCEL, event)


static func _save() -> void:
	var file := ConfigFile.new()
	for action: StringName in actions():
		file.set_value(SECTION, action, int(_read(action)))
	file.save(path)


static func _repeats(keys: Array) -> bool:
	var seen := {}
	for key: int in keys:
		if seen.has(key):
			return true
		seen[key] = true
	return false
