class_name ItemMenu
extends CanvasLayer
## Menu de itens (pedido de Marcelo em 2026-12-04). Select no controle de SNES
## (Back no de Xbox, Tab ou I no teclado) para o jogo e mostra uma grade com os
## itens que o Giorgino tem. O direcional move o cursor, e apertar Y, X ou A
## põe o item do cursor naquele botão. Se o item já estava em outro botão, os
## dois trocam (progression/loadout.gd). Select ou Start fecham.
##
## As casas dos itens ainda não achados e as reservadas aos itens que vão
## existir ficam vazias e escuras, sem revelar nada. Embaixo da grade, os três
## botões de item mostram o que cada um leva, e o nome do item do cursor. Com
## a coleira de fusão, o painel cresce e lista embaixo dos botões cada
## combinação cujos dois itens o Giorgino tem, uma por linha
## (items/fusion.gd): em amarelo, com os botões que a disparam, quando os dois
## itens estão nos botões ("Y+X juntos: Bazuca"), e apagada, com o que falta
## fazer, quando não estão ("Bazuca: Chama e Bomba nos botões").
##
## O menu não abre no meio de um item que dura (voando com as orelhas, no voo
## planado, no lança-chamas, soprando, com a guia fora ou caindo): o botão só
## faz o som de batida. Trocar o item do botão no meio do voo derrubava o
## Giorgino no buraco ao fechar o menu.

const SCREEN := Vector2(640.0, 360.0)
const SHADE := Color(0.03, 0.03, 0.05, 0.78)
const PANEL := Color("262335")
const EDGE := Color("55526f")
const FOCUS := Color("f7c53a")
const TEXT := Color("f4f1ea")
const DIM := Color("7c7b99")
const CELL_FILL := Color("3a3750")
const CELL := 52.0
const GAP := 8.0
const PANEL_SIZE := Vector2(300.0, 262.0)
## Altura de cada linha de combinação, somada ao painel.
const COMBO_LINE := 16.0
const BUTTON_TEXTURE := preload("res://art/button_pad.svg")
const EMPTY_BUTTON_TEXTURE := preload("res://art/button_pad_empty.svg")
const NAMES := {
	Item.Id.BOMB: "Bomba",
	Item.Id.FIRE: "Chama",
	Item.Id.SPRING: "Mola",
	Item.Id.BOOMERANG: "Osso bumerangue",
	Item.Id.FAN: "Ventarola",
	Item.Id.EARS: "Orelhas de voo",
	Item.Id.LEASH: "Guia retrátil",
	Item.Id.FUSION: "Coleira de fusão",
}

var _canvas: Control
var _cursor := 0


func _ready() -> void:
	layer = 12
	process_mode = Node.PROCESS_MODE_ALWAYS
	visible = false
	add_to_group("item_menu")
	var fill := ColorRect.new()
	fill.color = SHADE
	fill.set_anchors_preset(Control.PRESET_FULL_RECT)
	fill.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(fill)
	_canvas = Control.new()
	_canvas.set_anchors_preset(Control.PRESET_FULL_RECT)
	_canvas.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_canvas.draw.connect(_draw_menu)
	add_child(_canvas)


func _unhandled_input(event: InputEvent) -> void:
	if not visible:
		if event.is_action_pressed(&"item_menu"):
			if _can_open():
				open()
				get_viewport().set_input_as_handled()
			elif _player() != null and _busy(_player()) and not get_tree().paused:
				Sfx.play(&"bump")
		return
	if event.is_action_pressed(&"item_menu") or event.is_action_pressed(&"pause"):
		close()
	elif event.is_action_pressed(&"ui_left") or event.is_action_pressed(&"move_left"):
		_move(Vector2i.LEFT)
	elif event.is_action_pressed(&"ui_right") or event.is_action_pressed(&"move_right"):
		_move(Vector2i.RIGHT)
	elif event.is_action_pressed(&"ui_up") or event.is_action_pressed(&"move_up"):
		_move(Vector2i.UP)
	elif event.is_action_pressed(&"ui_down") or event.is_action_pressed(&"move_down"):
		_move(Vector2i.DOWN)
	else:
		for action: StringName in Loadout.SLOTS:
			if event.is_action_pressed(action):
				_assign(action)
				break
	# Com o menu aberto, nenhum botão chega ao jogo.
	get_viewport().set_input_as_handled()


func open() -> void:
	var player := _player()
	if player:
		Fusion.forget_pending(player)
		Loadout.mark_seen(player.has_tool)
	get_tree().paused = true
	Music.set_paused(true)
	visible = true
	Sfx.play(&"menu_confirm")
	_canvas.queue_redraw()


func close() -> void:
	visible = false
	Music.set_paused(false)
	get_tree().paused = false
	Sfx.play(&"menu_confirm")


func _can_open() -> bool:
	var player := _player()
	return player != null and not player.is_dead() and not _busy(player) and not get_tree().paused


## No meio de um item que dura: flutuando (orelhas, voo planado ou puxão da
## guia), no lança-chamas, soprando ou com a guia fora.
func _busy(player: Player) -> bool:
	return (
		player.floating_sources > 0
		or Leash.is_out(player)
		or HandFan.holds(player)
		or Fusion.holds(player)
	)


func _player() -> Player:
	return get_tree().get_first_node_in_group("player") as Player


## Move o cursor pela grade, dando a volta nas bordas.
func _move(step: Vector2i) -> void:
	var columns := Loadout.GRID_COLUMNS
	var rows := ceili(float(Loadout.GRID.size()) / columns)
	var column := posmod(_cursor % columns + step.x, columns)
	var row := posmod(floori(float(_cursor) / columns) + step.y, rows)
	_cursor = mini(row * columns + column, Loadout.GRID.size() - 1)
	Sfx.play(&"menu_move")
	_canvas.queue_redraw()


## Põe o item do cursor no botão. Numa casa vazia, o botão só faz o som de
## batida.
func _assign(action: StringName) -> void:
	var id := _owned(Loadout.GRID[_cursor])
	if id == Item.Id.NONE or id in Loadout.PASSIVE:
		Sfx.play(&"bump")
		return
	Loadout.assign(action, id)
	Sfx.play(&"menu_confirm")
	_canvas.queue_redraw()


## O item se o Giorgino o tem, ou NONE.
func _owned(id: int) -> int:
	var player := _player()
	if id == Item.Id.NONE or player == null or not player.has_tool(id):
		return Item.Id.NONE
	return id


## Nome curto do item, para a linha da combinação caber no painel.
func _short(id: int) -> String:
	return "Orelhas" if id == Item.Id.EARS else NAMES[id]


## Item desenhado: a melhoria, se o Giorgino a tem, com o selo x2.
func _shown(id: int) -> int:
	var player := _player()
	if player == null:
		return id
	for upgrade: int in Item.UPGRADES:
		if Item.UPGRADES[upgrade] == id and player.has_tool(upgrade):
			return upgrade
	return id


func _draw_menu() -> void:
	var lines := _combo_lines()
	var panel := PANEL_SIZE + Vector2(0.0, COMBO_LINE * lines.size())
	if not lines.is_empty():
		panel.y += 6.0
	var origin := ((SCREEN - panel) / 2.0).floor()
	_canvas.draw_rect(Rect2(origin, panel), PANEL)
	_canvas.draw_rect(Rect2(origin, panel), EDGE, false, 2.0)
	_text("Itens", origin + Vector2(0.0, 34.0), Fonts.BIG, Fonts.BIG_SIZE, TEXT)
	var columns := Loadout.GRID_COLUMNS
	var grid_width := columns * CELL + (columns - 1) * GAP
	var grid_origin := origin + Vector2((PANEL_SIZE.x - grid_width) / 2.0, 50.0)
	for i: int in Loadout.GRID.size():
		var cell := Rect2(
			grid_origin + Vector2(i % columns, floori(float(i) / columns)) * (CELL + GAP),
			Vector2(CELL, CELL)
		)
		_draw_cell(cell, _owned(Loadout.GRID[i]), i == _cursor)
	var label: String = NAMES.get(_owned(Loadout.GRID[_cursor]), "")
	_text(label, origin + Vector2(0.0, 196.0), Fonts.SMALL, Fonts.SMALL_SIZE, TEXT)
	_draw_slots(origin + Vector2(0.0, 236.0))
	for i: int in lines.size():
		var line: Array = lines[i]
		var at := origin + Vector2(0.0, 274.0 + COMBO_LINE * i)
		_text(line[0], at, Fonts.SMALL, Fonts.SMALL_SIZE, FOCUS if line[1] else DIM)


## Uma linha por combinação cujos dois itens o Giorgino tem, como [texto,
## nos botões]. Vazio sem a coleira.
func _combo_lines() -> Array[Array]:
	var player := _player()
	var lines: Array[Array] = []
	if player == null:
		return lines
	var formed := {}
	for pair: Array in Fusion.slot_combos(player):
		formed[pair[2]] = pair
	for combo: Fusion.Combo in Fusion.owned_combos(player):
		var name: String = Fusion.NAMES[combo]
		if formed.has(combo):
			var pair: Array = formed[combo]
			var keys: String = "%s+%s" % [Loadout.SLOT_NAMES[pair[0]], Loadout.SLOT_NAMES[pair[1]]]
			lines.append(["%s juntos: %s" % [keys, name], true])
		else:
			var items: Array = Fusion.PAIRS[combo]
			var hint := "%s: %s e %s nos botões" % [name, _short(items[0]), _short(items[1])]
			lines.append([hint, false])
	return lines


func _draw_cell(cell: Rect2, id: int, focused: bool) -> void:
	# Casa lisa, sem o disco do botão: o disco fica só nos três botões de
	# baixo, que repetem o HUD (moldura dupla pedida fora em 2026-12-09).
	_canvas.draw_rect(cell, CELL_FILL if id != Item.Id.NONE else Color(0.0, 0.0, 0.0, 0.35))
	var center := cell.get_center()
	if id != Item.Id.NONE:
		ToolIcons.draw(_canvas, _shown(id), center)
		var action := Loadout.slot_of(id)
		if not action.is_empty():
			var corner := cell.position + Vector2(cell.size.x - 10.0, 12.0)
			_canvas.draw_string(
				Fonts.SMALL, corner, Loadout.SLOT_NAMES[action], 0, -1, Fonts.SMALL_SIZE, FOCUS
			)
	_canvas.draw_rect(cell, FOCUS if focused else EDGE, false, 2.0 if focused else 1.0)


## Os três botões de item, com a letra e o item de cada um.
func _draw_slots(middle: Vector2) -> void:
	var step := 84.0
	var left := middle.x + PANEL_SIZE.x / 2.0 - step
	for i: int in Loadout.SLOTS.size():
		var action: StringName = Loadout.SLOTS[i]
		var center := Vector2(left + i * step + 10.0, middle.y)
		_canvas.draw_string(
			Fonts.SMALL,
			center + Vector2(-30.0, 4.0),
			Loadout.SLOT_NAMES[action],
			0,
			-1,
			Fonts.SMALL_SIZE,
			TEXT
		)
		var id := _owned(Loadout.item_for(action))
		if id == Item.Id.NONE:
			ToolIcons.draw_centered(_canvas, EMPTY_BUTTON_TEXTURE, center)
		else:
			ToolIcons.draw_centered(_canvas, BUTTON_TEXTURE, center)
			ToolIcons.draw(_canvas, _shown(id), center)


## Texto centrado na largura do painel, com a base em at.y.
func _text(text: String, at: Vector2, font: Font, size: int, color: Color) -> void:
	_canvas.draw_string(font, at, text, HORIZONTAL_ALIGNMENT_CENTER, PANEL_SIZE.x, size, color)
