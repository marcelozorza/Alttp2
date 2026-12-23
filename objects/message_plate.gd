class_name MessagePlate
extends Area2D
## Placa de mensagem no chão. Enquanto o personagem está em cima dela, uma
## caixa de texto flutua ao lado, e some quando ele sai. Nada para o jogo
## (pedido de Marcelo em 2026-11-10: "enquanto ele passa, a mensagem aparece,
## bem elegante"). Um brilho corre pela moldura para chamar a atenção.
##
## A origem fica no centro da casa. Ela fica na camada dos interruptores,
## acima do chão e abaixo dos objetos, e a caixa de texto fica por cima de
## tudo. A caixa nunca sai da sala de uma tela em que a placa está. No mundo
## de chegada, que não tem salas, room_pixels é o mapa inteiro. Quem para entre
## duas placas vizinhas lê a que pisou primeiro, para um texto não cobrir o outro.

const SHEET := preload("res://art/message_plate.res")
const SIZE := Vector2(26.0, 26.0)
## Largura do texto dentro da caixa, em pixels.
const TEXT_WIDTH := 248.0
const PADDING := Vector2(12.0, 8.0)
## Distância entre o centro da placa e a borda da caixa.
const GAP := 26.0
## Distância quando a caixa fica acima: a altura do personagem a mais.
const GAP_ABOVE := 54.0
## Ticks para a caixa aparecer ou sumir por inteiro.
const FADE_TICKS := 10
const ROOM_PIXELS := Vector2(640.0, 320.0)
const LIGHT := Color("#7a5a24")

## A placa que está sendo lida.
static var _read: MessagePlate

var text := ""
## Tamanho da sala que prende a caixa de texto, em pixels.
var room_pixels := ROOM_PIXELS

var _shown := 0
var _stood := false
var _box := Node2D.new()


func _ready() -> void:
	add_child(BoxShape.make(SIZE))
	monitorable = false
	Lighting.add(self, 56.0, LIGHT)
	_box.z_index = 100
	_box.z_as_relative = false
	_box.draw.connect(_draw_box)
	add_child(_box)


func _physics_process(_delta: float) -> void:
	var was_stood := _stood
	var was_shown := _shown
	_stood = _is_read()
	_shown = clampi(_shown + (1 if _stood else -1), 0, FADE_TICKS)
	# Só a placa à vista brilha. As das outras salas, que o jogo mantém
	# montadas, não são redesenhadas a cada passo (lag no PC, 2026-11-20).
	if _stood != was_stood or (not _stood and _on_screen()):
		queue_redraw()
	if _shown != was_shown:
		_box.queue_redraw()


## Se o Giorgino está em cima dela, sem estar lendo outra.
func _is_read() -> bool:
	for body: Node2D in get_overlapping_bodies():
		if body is Player:
			if not is_instance_valid(_read):
				_read = self
			return _read == self
	if _read == self:
		_read = null
	return false


## Se a placa está na tela ou perto dela.
func _on_screen() -> bool:
	var point := get_global_transform_with_canvas().origin
	return get_viewport_rect().grow(SIZE.x).has_point(point)


func _draw() -> void:
	SHEET.draw(self, SHEET.frame(&"lit" if _stood else &"idle", Clock.tick))


## A caixa fica acima da placa, ou abaixo quando a placa está no alto da
## sala, e é empurrada para dentro da sala nos lados.
func _draw_box() -> void:
	if _shown == 0 or text.is_empty():
		return
	var alpha := float(_shown) / FADE_TICKS
	var lines := Fonts.SMALL.get_multiline_string_size(
		text, HORIZONTAL_ALIGNMENT_LEFT, TEXT_WIDTH, Fonts.SMALL_SIZE
	)
	var size := Vector2(TEXT_WIDTH, ceilf(lines.y / 2.0) * 2.0) + PADDING * 2.0
	var room := (global_position / room_pixels).floor() * room_pixels
	var corner := global_position + Vector2(-size.x / 2.0, -GAP_ABOVE - size.y)
	if corner.y < room.y + 8.0:
		corner.y = global_position.y + GAP
	corner.x = clampf(corner.x, room.x + 8.0, room.x + room_pixels.x - size.x - 8.0)
	# A caixa sobe um pouco enquanto aparece.
	corner.y += (1.0 - alpha) * 4.0
	var rect := Rect2(ArtTexture.pixel(corner - global_position), size)
	_box.modulate.a = alpha
	Frames.draw(_box, &"panel", rect)
	_box.draw_multiline_string(
		Fonts.SMALL,
		rect.position + PADDING + Vector2(0.0, 12.0),
		text,
		HORIZONTAL_ALIGNMENT_LEFT,
		TEXT_WIDTH,
		Fonts.SMALL_SIZE,
		-1,
		MenuKit.TEXT
	)
