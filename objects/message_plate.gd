class_name MessagePlate
extends Area2D
## Placa de mensagem no chão. Enquanto o personagem está em cima dela, uma
## caixa de texto flutua ao lado, e some quando ele sai. Nada para o jogo
## (pedido de Marcelo em 2026-11-10: "enquanto ele passa, a mensagem aparece,
## bem elegante"). É uma laje de pedra com o sinal gravado em ouro velho, para se
## misturar ao chão, e um brilho corre pelo filete para chamar a atenção. Com ele
## em cima, ela afunda e o ouro acende.
##
## A origem fica no centro da casa. Ela fica na camada dos interruptores,
## acima do chão e abaixo dos objetos, e a caixa de texto fica por cima de
## tudo. A caixa nunca sai do lugar da placa (place): a sala dela ou, no mundo de
## chegada, que não tem salas, o mapa inteiro. Quem para entre duas placas vizinhas
## lê a que pisou primeiro, para um texto não cobrir o outro.

const SHEET := preload("res://art/message_plate.res")
const SIZE := Vector2(26.0, 26.0)
## Largura máxima do texto dentro da caixa, em pixels. A caixa acompanha a linha mais
## comprida.
const TEXT_WIDTH := 248.0
const PADDING := Vector2(16.0, 8.0)
## Distância entre o centro da placa e a borda da caixa.
const GAP := 26.0
## Distância quando a caixa fica acima: a altura do personagem a mais.
const GAP_ABOVE := 54.0
## Ticks para a caixa aparecer ou sumir por inteiro.
const FADE_TICKS := 10
## Ticks para a laje afundar por inteiro.
const SINK_TICKS := 5
## A luz do ouro aceso, e a parte dela que falta quando não há ninguém em cima.
const LIGHT := Color("#7a5a24")
const RESTING := 0.6

## A placa que está sendo lida.
static var _read: MessagePlate

var text := ""
## Sem a laje: só a caixa de texto, para a placa de madeira do mundo, que já está no desenho e
## se lê encostando nela. A área cobre a casa dela e passa um pouco para os lados (reach).
var bare := false
var reach := SIZE
## O lugar que prende a caixa de texto, em pixels do mapa.
var place := Rect2()

var _shown := 0
var _box := Node2D.new()
var _light: Lighting.Source


## Se há uma placa com o texto à vista.
static func is_reading() -> bool:
	return is_instance_valid(_read)


func _ready() -> void:
	add_child(BoxShape.make(reach))
	monitorable = false
	if not bare:
		_light = Lighting.add(self, 56.0, LIGHT.darkened(RESTING))
	_box.z_index = 100
	_box.z_as_relative = false
	_box.draw.connect(_draw_box)
	add_child(_box)


func _physics_process(_delta: float) -> void:
	var was_shown := _shown
	_shown = clampi(_shown + (1 if _is_read() else -1), 0, FADE_TICKS)
	# Só a placa à vista brilha. As das outras salas, que o jogo mantém
	# montadas, não são redesenhadas a cada passo (lag no PC, 2026-11-20).
	if _shown != was_shown or (_shown == 0 and _on_screen()):
		queue_redraw()
	if _shown != was_shown:
		_box.queue_redraw()
		if _light:
			_light.color = LIGHT.darkened(RESTING * (1.0 - float(_shown) / FADE_TICKS))


## Se o Giorgino está em cima dela, sem estar lendo outra.
func _is_read() -> bool:
	for body: Node2D in get_overlapping_bodies():
		if body is Player:
			if not is_instance_valid(_read):
				_read = self
				# Quem chega ao lugar já em cima dela não a pisou.
				if (body as Player).velocity != Vector2.ZERO:
					Sfx.play(&"plate_read", self)
			return _read == self
	if _read == self:
		_read = null
	return false


## Se a placa está na tela ou perto dela.
func _on_screen() -> bool:
	var point := get_global_transform_with_canvas().origin
	return get_viewport_rect().grow(SIZE.x).has_point(point)


func _draw() -> void:
	if bare:
		return
	var frame := SHEET.frame(&"idle", Clock.tick)
	if _shown >= SINK_TICKS:
		frame = SHEET.frame(&"lit", 0)
	elif _shown > 0:
		frame = SHEET.frame(&"sink", _shown - 1)
	SHEET.draw(self, frame)


## A caixa fica acima da placa, ou abaixo quando a placa está no alto da
## sala, e é empurrada para dentro da sala nos lados.
func _draw_box() -> void:
	if _shown == 0 or text.is_empty():
		return
	var alpha := float(_shown) / FADE_TICKS
	var lines := Fonts.SMALL.get_multiline_string_size(
		text, HORIZONTAL_ALIGNMENT_LEFT, TEXT_WIDTH, Fonts.SMALL_SIZE
	)
	var size := (lines / 2.0).ceil() * 2.0 + PADDING * 2.0
	var room := place.grow(-8.0)
	var corner := global_position + Vector2(-size.x / 2.0, -GAP_ABOVE - size.y)
	if corner.y < room.position.y:
		corner.y = global_position.y + GAP
	corner.x = clampf(corner.x, room.position.x, room.end.x - size.x)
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
