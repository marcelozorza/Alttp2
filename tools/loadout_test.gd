extends PlayTest
## Os cinco botões de item (progression/loadout.gd), rodado pelo Godot sem tela junto com o
## teste de fumaça (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/loadout_test.tscn
##
## O L e o R do controle e as teclas deles usam o item que está neles. O item achado vai
## sozinho para o primeiro botão livre, sem tirar nenhum, e o que o menu desloca acha outro
## botão. O gatilho trava a frente.

const BENCH := "res://tools/bench/boomerang_bench_data.gd"
const EMPTY := Item.Id.NONE


func _run() -> void:
	_check_rules()
	Loadout.reset()
	await _open_bench(BENCH)
	_remove_enemies()
	await _check_shoulders()
	_check_found()
	await _check_menu()
	await _check_trigger()
	await _finish_checks("BOTÕES")


## As contas, sem ninguém jogando.
func _check_rules() -> void:
	Loadout.reset()
	_shows("um jogo novo", [Item.Id.FIRE, Item.Id.BOMB, Item.Id.SPRING, EMPTY, EMPTY])
	Loadout.assign(&"item_y", Item.Id.LEASH)
	_shows(
		"o que sai do botão vai para um vazio",
		[Item.Id.LEASH, Item.Id.BOMB, Item.Id.SPRING, Item.Id.FIRE, EMPTY]
	)
	Loadout.assign(&"item_r", Item.Id.BOMB)
	_shows(
		"mudar um item de botão deixa o dele vazio",
		[Item.Id.LEASH, EMPTY, Item.Id.SPRING, Item.Id.FIRE, Item.Id.BOMB]
	)
	Loadout.assign(&"item_x", Item.Id.FAN)
	Loadout.assign(&"item_a", Item.Id.EARS)
	_shows(
		"sem botão vazio, o item sai dos botões",
		[Item.Id.LEASH, Item.Id.FAN, Item.Id.EARS, Item.Id.FIRE, Item.Id.BOMB]
	)
	Loadout.place_owned(Item.bits([Item.Id.LEASH, Item.Id.FAN, Item.Id.EARS, Item.Id.SPRING]))
	_shows(
		"o item achado toma o lugar guardado de um que ele não tem",
		[Item.Id.LEASH, Item.Id.FAN, Item.Id.EARS, Item.Id.SPRING, Item.Id.BOMB]
	)
	Loadout.restore({"slots": {&"item_y": Item.Id.BOMB, &"item_x": Item.Id.FIRE}})
	_shows("partida de antes do L e do R", [Item.Id.BOMB, Item.Id.FIRE, EMPTY, EMPTY, EMPTY])


func _shows(what: String, expected: Array) -> void:
	var found := Loadout.SLOTS.map(Loadout.item_for)
	_expect("%s: %s" % [what, _names(found)], found == expected)


func _names(ids: Array) -> String:
	return ", ".join(ids.map(func(id: int) -> String: return Item.Id.keys()[id]))


func _check_shoulders() -> void:
	_expect("o osso da bancada já está no L", Loadout.item_for(&"item_l") == Item.Id.BOOMERANG)
	await _joy(JOY_BUTTON_LEFT_SHOULDER)
	_expect("o L do controle joga o osso", _bone() != null)
	await _frames(120)
	Loadout.assign(&"item_r", Item.Id.BOOMERANG)
	await _joy(JOY_BUTTON_LEFT_SHOULDER)
	_expect("o L vazio não faz nada", _bone() == null)
	await _joy(JOY_BUTTON_RIGHT_SHOULDER)
	_expect("o R do controle joga o osso", _bone() != null)
	await _frames(120)
	for key: Key in [KEY_O]:
		await _key(key)
		_expect("a tecla %s é o R" % OS.get_keycode_string(key), _bone() != null)
		await _frames(120)
	Loadout.assign(&"item_l", Item.Id.BOOMERANG)
	for key: Key in [KEY_U]:
		await _key(key)
		_expect("a tecla %s é o L" % OS.get_keycode_string(key), _bone() != null)
		await _frames(120)


func _check_found() -> void:
	_player.give_item(Item.Id.FAN)
	_expect("a ventarola achada vai para o R", Loadout.item_for(&"item_r") == Item.Id.FAN)
	for id: int in [Item.Id.FIRE, Item.Id.BOMB, Item.Id.SPRING, Item.Id.EARS]:
		_player.give_item(id)
	_shows(
		"com os cinco cheios, nada sai do lugar",
		[Item.Id.FIRE, Item.Id.BOMB, Item.Id.SPRING, Item.Id.BOOMERANG, Item.Id.FAN]
	)
	_expect(
		"e o HUD lembra do Select para as orelhas",
		Loadout.unseen_item(_player.has_tool) == Item.Id.EARS
	)


## O menu abre no item do lembrete. Um empurrão da alavanca, que treme no caminho, anda uma casa
## só. E quem pôs um botão de item numa seta põe o item com ela, em vez de mover o cursor.
func _check_menu() -> void:
	var menu: ItemMenu = _chapter.get_node("ItemMenu")
	var ears := Loadout.GRID.find(Item.Id.EARS)
	await _joy(JOY_BUTTON_BACK)
	_expect("o menu abre nas orelhas", menu.visible and menu.get("_cursor") == ears)
	for value: float in [0.3, 0.6, 1.0, 0.97, 1.0, 0.0]:
		await _move_axis(JOY_AXIS_LEFT_X, value)
	_expect("um empurrão da alavanca anda uma casa", menu.get("_cursor") == ears + 1)
	await _joy(JOY_BUTTON_DPAD_LEFT)
	KeyBindings.assign(&"item_x", KEY_UP)
	await _key(KEY_UP)
	_expect("a seta que é o X põe o item nele", Loadout.item_for(&"item_x") == Item.Id.EARS)
	_expect("e o cursor não sai do lugar", menu.get("_cursor") == ears)
	KeyBindings.restore_defaults()
	await _joy(JOY_BUTTON_BACK)
	_expect("o Select fecha", not menu.visible and not get_tree().paused)


func _check_trigger() -> void:
	_player.facing = Vector2.UP
	await _move_axis(JOY_AXIS_TRIGGER_LEFT, 1.0)
	await _hold(&"move_down", 10)
	_expect("com o gatilho, ele anda de costas", _player.facing == Vector2.UP)
	await _move_axis(JOY_AXIS_TRIGGER_LEFT, 0.0)
	await _hold(&"move_down", 10)
	_expect("sem ele, vira para onde anda", _player.facing == Vector2.DOWN)


func _move_axis(axis: JoyAxis, value: float) -> void:
	var event := InputEventJoypadMotion.new()
	event.axis = axis
	event.axis_value = value
	Input.parse_input_event(event)
	await _frames(2)
