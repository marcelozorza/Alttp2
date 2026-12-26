class_name ItemMenu
extends CanvasLayer
## Menu de itens (pedido de Marcelo em 2026-12-04). Select no controle de SNES
## (Back no de Xbox, Tab ou I no teclado) para o jogo e mostra uma grade com os
## itens que o Giorgino tem. O direcional move o cursor, e apertar Y, X, A, L ou
## R põe o item do cursor naquele botão. Se o item já estava em outro botão, os
## dois trocam (progression/loadout.gd). Select ou Start fecham.
##
## A grade é uma caixa de madeira (tools/pixel/case.py), e as divisões dos itens
## ainda não achados ficam no escuro, sem revelar nada. O item do cursor sobe e
## desce, e a letra do botão dele fica na quina da divisão. Embaixo da caixa vêm o
## nome do item do cursor e os cinco botões de item, com o que cada um leva. Com a
## coleira de fusão, o painel cresce e lista
## embaixo dos botões cada combinação cujos dois itens o Giorgino tem, uma por
## linha (items/fusion.gd): em amarelo, com os botões que a disparam, quando os
## dois itens estão nos botões ("Y+X juntos: Bazuca"), e apagada, com o que
## falta fazer, quando não estão ("Bazuca: Chama e Bomba nos botões").
##
## O menu não abre no meio de um item que dura (voando com as orelhas, no voo
## planado, no lança-chamas, soprando, com a guia fora ou caindo): o botão só
## faz o som de batida. Trocar o item do botão no meio do voo derrubava o
## Giorgino no buraco ao fechar o menu.

const SHADE := Color(0.03, 0.03, 0.05, 0.78)
const CASE := preload("res://art/ui_case.res")
const CASE_EMPTY := preload("res://art/ui_case_empty.res")
## A divisão do cursor, com o forro um tom mais claro, com item e sem ele, e quanto a
## moldura dela passa por cima da madeira.
const LIT_CELL := preload("res://art/ui_cell_lit.res")
const LIT_CELL_EMPTY := preload("res://art/ui_cell_lit_empty.res")
const CHOICE_REACH := 4.0
## Lado de uma divisão da caixa, a madeira entre duas e a da borda.
const CELL := 52.0
const GAP := 8.0
const RAIL := 14.0
const PANEL_SIZE := Vector2(376.0, 266.0)
## O que cada parte dista do alto do painel: a caixa, a base do nome do item, o meio
## dos botões e a base da primeira combinação.
const CASE_TOP := 42.0
const NAME_BASE := 204.0
const SLOTS_MIDDLE := 236.0
const COMBO_BASE := 274.0
## A fila dos botões, na ordem em que estão no controle, com o L e o R nas pontas: quanto cada
## um dista do meio do painel e, do meio de um redondo, o lugar da letra. O L e o R já a têm.
const ROW: Dictionary[StringName, float] = {
	&"item_l": -128.0,
	&"item_y": -60.0,
	&"item_x": 6.0,
	&"item_a": 72.0,
	&"item_r": 126.0,
}
const ROW_LETTER := Vector2(-30.0, 4.0)
## O item do cursor sobe até tantos pixels e desce, em tantos segundos, e a sombra dele
## fica no forro.
const LIFT := 2.0
const LIFT_TIME := 1.2
const SHADOW := Color("120d18", 0.6)
const SHADOW_SHIFT := Vector2(1.3333, 2.6667)
## De onde o painel chega e em quanto tempo.
const SLIDE := Vector2(0.0, 14.0)
const SLIDE_TIME := 0.16
## Altura de cada linha de combinação, somada ao painel, e a folga embaixo da
## última.
const COMBO_LINE := 16.0
const COMBO_GAP := 10.0
## Nome de cada item. O melhorado ganha o mesmo x2 do selo dele.
const UPGRADED := "%s x2"
const NAMES := {
	Item.Id.BOMB: "Bomba",
	Item.Id.FIRE: "Chama",
	Item.Id.SPRING: "Mola",
	Item.Id.BOOMERANG: "Frisbee",
	Item.Id.FAN: "Ventarola",
	Item.Id.EARS: "Orelhas de voo",
	Item.Id.LEASH: "Guia retrátil",
	Item.Id.FUSION: "Coleira de fusão",
}

var _canvas: Control
var _cursor := 0
## Quanto o item do cursor está acima do forro, e há quanto tempo está sob o cursor.
var _lift := 0.0
var _held := 0.0
## Quem abriu o menu.
var _player: Player


func _ready() -> void:
	layer = 12
	process_mode = Node.PROCESS_MODE_ALWAYS
	visible = false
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
	set_process(false)


## O item do cursor sobe e desce, de pixel em pixel.
func _process(delta: float) -> void:
	_held += delta
	var high := LIFT * (0.5 - 0.5 * cos(_held / LIFT_TIME * TAU))
	var lift := ArtTexture.pixel(Vector2(0.0, high)).y
	if lift != _lift:
		_lift = lift
		_canvas.queue_redraw()


func _unhandled_input(event: InputEvent) -> void:
	if not visible:
		if event.is_action_pressed(&"item_menu"):
			_try_open()
		return
	if event.is_action_pressed(&"item_menu") or event.is_action_pressed(&"pause"):
		_close()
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


## Abre o menu, ou nega com um som no meio de um item que dura.
func _try_open() -> void:
	var player := Player.find(get_tree())
	if player == null or get_tree().paused:
		return
	if _busy(player):
		Sfx.play(&"bump")
	elif not player.is_dead():
		_open(player)
		get_viewport().set_input_as_handled()


func _open(player: Player) -> void:
	_player = player
	Fusion.forget_pending(player)
	Loadout.mark_seen(player.has_tool)
	get_tree().paused = true
	Music.set_paused(true)
	visible = true
	Sfx.play(&"menu_confirm")
	_hold()
	set_process(true)
	MenuKit.slide_in(_canvas, Vector2.ZERO, SLIDE, SLIDE_TIME)


func _close() -> void:
	visible = false
	set_process(false)
	Music.set_paused(false)
	get_tree().paused = false
	Sfx.play(&"menu_close")


## No meio de um item que dura: flutuando (orelhas, voo planado ou puxão da
## guia), no lança-chamas, soprando ou com a guia fora.
func _busy(player: Player) -> bool:
	return (
		player.floating_sources > 0
		or Leash.is_out(player)
		or HandFan.holds(player)
		or Fusion.holds(player)
	)


## Move o cursor pela grade, dando a volta nas bordas.
func _move(step: Vector2i) -> void:
	var columns := Loadout.GRID_COLUMNS
	var rows := ceili(float(Loadout.GRID.size()) / columns)
	var column := posmod(_cursor % columns + step.x, columns)
	var row := posmod(floori(float(_cursor) / columns) + step.y, rows)
	_cursor = mini(row * columns + column, Loadout.GRID.size() - 1)
	Sfx.play(&"menu_move")
	_hold()


## O item do cursor começa a subir.
func _hold() -> void:
	_held = 0.0
	_lift = 0.0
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
	return id if _player.has_tool(id) else Item.Id.NONE


## Nome curto do item, para a linha da combinação caber no painel.
func _short(id: int) -> String:
	return "Orelhas" if id == Item.Id.EARS else NAMES[id]


func _draw_menu() -> void:
	var lines := _combo_lines()
	var panel := PANEL_SIZE + Vector2(0.0, COMBO_LINE * lines.size())
	if not lines.is_empty():
		panel.y += COMBO_GAP
	var origin := ArtTexture.snap((Stage.SCREEN - panel) / 2.0)
	Frames.draw(_canvas, &"panel", Rect2(origin, panel))
	_text("Itens", origin + Vector2(0.0, 34.0), MenuKit.FOCUS, Fonts.TITLE)
	_draw_case(origin + Vector2((PANEL_SIZE.x - CASE.get_width()) / 2.0, CASE_TOP))
	var label := _name_of(_owned(Loadout.GRID[_cursor]))
	_text(label, origin + Vector2(0.0, NAME_BASE), MenuKit.FOCUS)
	_draw_slots(origin + Vector2(PANEL_SIZE.x / 2.0, SLOTS_MIDDLE))
	for i: int in lines.size():
		var line: Array = lines[i]
		var at := origin + Vector2(0.0, COMBO_BASE + COMBO_LINE * i)
		_text(line[0], at, MenuKit.FOCUS if line[1] else MenuKit.DISABLED)


## O nome do item do cursor, ou nada numa divisão vazia.
func _name_of(id: int) -> String:
	if id == Item.Id.NONE:
		return ""
	var upgraded := Item.shown(_player.tool_bits(), id) != id
	return UPGRADED % NAMES[id] if upgraded else NAMES[id]


## Uma linha por combinação cujos dois itens o Giorgino tem, como [texto,
## nos botões]. Vazio sem a coleira.
func _combo_lines() -> Array[Array]:
	var lines: Array[Array] = []
	var formed := {}
	for pair: Array in Fusion.slot_combos(_player):
		formed[pair[2]] = pair
	for combo: Fusion.Combo in Fusion.owned_combos(_player):
		var title: String = Fusion.NAMES[combo]
		if formed.has(combo):
			var pair: Array = formed[combo]
			var keys: String = "%s+%s" % [Loadout.SLOT_NAMES[pair[0]], Loadout.SLOT_NAMES[pair[1]]]
			lines.append(["%s juntos: %s" % [keys, title], true])
		else:
			var items: Array = Fusion.PAIRS[combo]
			var hint := "%s: %s e %s nos botões" % [title, _short(items[0]), _short(items[1])]
			lines.append([hint, false])
	return lines


## A caixa com o canto em corner: as divisões com item, o que há nelas, o cursor e as
## letras dos botões por cima de tudo.
func _draw_case(corner: Vector2) -> void:
	_canvas.draw_texture(CASE_EMPTY, corner)
	var chosen := _cell(_cursor)
	_canvas.draw_texture(LIT_CELL_EMPTY, corner + chosen.position)
	for i: int in Loadout.GRID.size():
		var id := _owned(Loadout.GRID[i])
		if id == Item.Id.NONE:
			continue
		var cell := _cell(i)
		if i == _cursor:
			_canvas.draw_texture(LIT_CELL, corner + cell.position)
		else:
			_canvas.draw_texture_rect_region(CASE, Rect2(corner + cell.position, cell.size), cell)
		var center := corner + cell.get_center()
		var shown := Item.shown(_player.tool_bits(), id)
		ToolIcons.draw(_canvas, shown, center + SHADOW_SHIFT, SHADOW, ToolIcons.LARGE)
		var lift := _lift if i == _cursor else 0.0
		ToolIcons.draw(_canvas, shown, center - Vector2(0.0, lift), Color.WHITE, ToolIcons.LARGE)
	var frame := Rect2(corner + chosen.position, chosen.size).grow(CHOICE_REACH)
	Frames.draw(_canvas, &"choice", frame)
	for i: int in Loadout.GRID.size():
		var id := _owned(Loadout.GRID[i])
		var action := Loadout.slot_of(id)
		if id != Item.Id.NONE and not action.is_empty():
			var quoin := corner + _cell(i).position + Vector2(CELL, 0.0)
			ToolIcons.draw_letter(_canvas, Loadout.SLOT_NAMES[action], quoin)


## A divisão i, contada linha por linha, dentro da caixa.
static func _cell(i: int) -> Rect2:
	var columns := Loadout.GRID_COLUMNS
	var place := Vector2(i % columns, floori(float(i) / columns)) * (CELL + GAP)
	return Rect2(place + Vector2(RAIL, RAIL), Vector2(CELL, CELL))


## Os botões de item, com a letra e o item de cada um. middle é o ponto do meio da fila.
func _draw_slots(middle: Vector2) -> void:
	for action: StringName in ROW:
		var letter: String = Loadout.SLOT_NAMES[action]
		var center := middle + Vector2(ROW[action], 0.0)
		if not ToolIcons.WELLS.has(letter):
			_canvas.draw_string(
				Fonts.SMALL,
				center + ROW_LETTER,
				letter,
				HORIZONTAL_ALIGNMENT_LEFT,
				-1,
				Fonts.SMALL_SIZE,
				MenuKit.TEXT
			)
		var id := _owned(Loadout.item_for(action))
		if id == Item.Id.NONE:
			ToolIcons.draw_button(_canvas, letter, &"empty", center)
		else:
			ToolIcons.draw_button(_canvas, letter, &"ready", center)
			ToolIcons.draw_on_button(_canvas, letter, Item.shown(_player.tool_bits(), id), center)


## Texto centrado na largura do painel, com a base em at.y.
func _text(text: String, at: Vector2, color: Color, font: Font = Fonts.SMALL) -> void:
	var size := Fonts.size_of(font)
	_canvas.draw_string(font, at, text, HORIZONTAL_ALIGNMENT_CENTER, PANEL_SIZE.x, size, color)
