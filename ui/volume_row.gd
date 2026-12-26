class_name VolumeRow
## Um botão de menu que acerta um volume (audio/levels.gd): o nome e dez barras que
## crescem, na caixa dos outros botões, para se ver que se mexe nele (pedido de Marcelo em
## 2026-12-26). Esquerda e direita mudam um passo, confirmar também sobe um, e volta ao zero
## depois do dez, e o clique do mouse escolhe a barra.
##
## Na pausa a música está parada, e não dá para acertar o que não se ouve. Por isso ela
## segue de onde estava enquanto a linha dela é a escolhida, e para de novo ao sair.

## Largura de cada barra e a distância até a próxima, em pixels do mundo.
const BAR := 4.0
const PITCH := 6.0
## Altura da primeira barra e o quanto cada uma cresce, em pixels de arte.
const FIRST := 5
const EMPTY := Color("3e486a")


## O da música e o dos efeitos.
static func both() -> Array[Button]:
	return [_make("Música", Levels.MUSIC), _make("Efeitos", Levels.SOUNDS)]


static func _make(text: String, bus: StringName) -> Button:
	var row := MenuKit.button(text, _step.bind(bus), true)
	row.alignment = HORIZONTAL_ALIGNMENT_LEFT
	row.pressed.connect(row.queue_redraw)
	row.draw.connect(_draw_bars.bind(row, bus))
	row.gui_input.connect(_on_input.bind(row, bus))
	if bus == Levels.MUSIC:
		row.focus_entered.connect(Music.set_paused.bind(false))
		row.focus_exited.connect(_hush.bind(row))
	return row


static func _step(bus: StringName) -> void:
	Levels.choose(bus, (Levels.of(bus) + 1) % (Levels.TOP + 1))


static func _hush(row: Button) -> void:
	if row.get_tree().paused:
		Music.set_paused(true)


static func _on_input(event: InputEvent, row: Button, bus: StringName) -> void:
	var level := Levels.of(bus)
	if _pushes(event, &"ui_left"):
		level -= 1
	elif _pushes(event, &"ui_right"):
		level += 1
	elif _clicks(event):
		var reach := (event as InputEventMouseButton).position.x - _left(row)
		# No nome não há barra. A casa antes da primeira vale zero.
		if reach <= -PITCH:
			row.accept_event()
			return
		level = ceili(reach / PITCH)
	else:
		return
	Levels.choose(bus, level)
	Sfx.play(&"menu_move")
	row.queue_redraw()
	row.accept_event()


## A alavanca do controle manda um evento a cada tremida, e dela só vale o começo do empurrão.
static func _pushes(event: InputEvent, action: StringName) -> bool:
	if event is InputEventJoypadMotion:
		return Input.is_action_just_pressed_by_event(action, event)
	return event.is_action_pressed(action, true)


static func _clicks(event: InputEvent) -> bool:
	var button := event as InputEventMouseButton
	return button and button.pressed and button.button_index == MOUSE_BUTTON_LEFT


## Onde começa a primeira barra: as dez ficam encostadas à direita, dentro da caixa.
static func _left(row: Button) -> float:
	var border := row.get_theme_stylebox(&"normal").get_margin(SIDE_RIGHT)
	return row.size.x - border - Levels.TOP * PITCH


static func _draw_bars(row: Button, bus: StringName) -> void:
	var full := MenuKit.FOCUS if row.has_focus() else MenuKit.TEXT
	var floor_line := ArtTexture.pixel(Vector2(_left(row), row.size.y / 2.0 + 5.0))
	for i: int in Levels.TOP:
		var tall := (FIRST + i) * ArtTexture.PIXEL
		var bar := Rect2(floor_line + Vector2(i * PITCH, -tall), Vector2(BAR, tall))
		row.draw_rect(
			Rect2(bar.position + Vector2.ONE * ArtTexture.PIXEL, bar.size), MapPainter.INK
		)
		row.draw_rect(bar, full if i < Levels.of(bus) else EMPTY)
