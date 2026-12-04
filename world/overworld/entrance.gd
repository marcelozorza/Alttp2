class_name DungeonEntrance
extends StaticBody2D
## Entrada de uma dungeon no mundo: duas casas de largura, com a fachada da
## dungeon por cima (o portão do castelo, a gruta de gelo, o templo das
## ruínas, a casinha do canil, o moinho, a torre branca e a boca da mina),
## para o jogador saber qual é qual antes de entrar. O personagem entra ao
## encostar nela vindo do sul. A dungeon de teste não tem fachada
## própria: a boca da caverna já faz parte do desenho do mundo.
##
## Fechada, tem uma grade de ferro na abertura e treme ao toque, como a porta
## trancada. Vencida, mostra a relíquia do capítulo acima da fachada. A
## origem fica no canto superior esquerdo da casa da entrada, e a fachada sobe
## acima dela, sobre a mata.

signal entered(chapter: int)

enum Mode { LOCKED, OPEN, DONE }

## Fachada de cada dungeon, pelo número do capítulo: a de teste (nenhuma), o
## castelo, a geleira, as ruínas, o canil, o moinho, a torre suspensa e a mina
## e o castelo final (tools/art/world_entrances.py). Um capítulo sem fachada
## aqui fica só com a abertura.
const TEXTURES: Array[Texture2D] = [
	null,
	preload("res://art/world_entrance_castle.svg"),
	preload("res://art/world_entrance_ice.svg"),
	preload("res://art/world_entrance_ruins.svg"),
	preload("res://art/world_entrance_kennel.svg"),
	preload("res://art/world_entrance_windmill.svg"),
	preload("res://art/world_entrance_sky_tower.svg"),
	preload("res://art/world_entrance_mine.svg"),
	preload("res://art/world_entrance_keep.svg"),
]
## Meio da base da abertura de cada fachada, em pixels do desenho, onde a
## grade fica quando a entrada está fechada.
const DOORWAYS: Array[Vector2] = [
	Vector2(32.0, 32.0),
	Vector2(40.0, 90.0),
	Vector2(36.0, 73.0),
	Vector2(38.0, 77.0),
	Vector2(42.0, 92.0),
	Vector2(48.0, 116.0),
	Vector2(38.0, 110.0),
	Vector2(44.0, 86.0),
	Vector2(48.0, 104.0),
]
const GATE_TEXTURE := preload("res://art/gate.svg")
const RELIC_TEXTURE := preload("res://art/relic_small.svg")
const SIZE := Vector2(64.0, 32.0)
## Quanto a base da fachada desce abaixo da casa da entrada.
const ART_BELOW := 6.0
const SHAKE_COOLDOWN_TICKS := 30
const TOUCH_MARGIN := 4.0

## Número do capítulo que a entrada abre.
@export var chapter := 1
@export var mode := Mode.LOCKED

var _touch := Area2D.new()
var _shake_tick := -1000
var _used := false


func _ready() -> void:
	var shape := CollisionShape2D.new()
	var rectangle := RectangleShape2D.new()
	rectangle.size = SIZE
	shape.shape = rectangle
	shape.position = SIZE / 2.0
	add_child(shape)
	var touch_shape := CollisionShape2D.new()
	var touch_rectangle := RectangleShape2D.new()
	touch_rectangle.size = SIZE + Vector2.ONE * TOUCH_MARGIN * 2.0
	touch_shape.shape = touch_rectangle
	touch_shape.position = SIZE / 2.0
	_touch.add_child(touch_shape)
	_touch.monitorable = false
	add_child(_touch)


func _physics_process(_delta: float) -> void:
	var now := Clock.tick
	if not _used:
		for body: Node2D in _touch.get_overlapping_bodies():
			if body is Player:
				_touched(now)
	if now - _shake_tick <= DoorArt.SHAKE_TICKS or mode == Mode.DONE:
		queue_redraw()


func _touched(now: int) -> void:
	if mode == Mode.LOCKED:
		if now - _shake_tick > SHAKE_COOLDOWN_TICKS:
			_shake_tick = now
			Sfx.play(&"door_locked")
		return
	_used = true
	Sfx.play(&"door_unlock")
	entered.emit(chapter)


## Centro da casa logo ao sul, onde o personagem aparece ao voltar.
func exit_position() -> Vector2:
	return global_position + Vector2(SIZE.x / 2.0, SIZE.y + 16.0)


func _draw() -> void:
	var index := chapter if chapter >= 0 and chapter < TEXTURES.size() else 0
	var texture := TEXTURES[index]
	var size := texture.get_size() if texture else SIZE
	var corner := Vector2((SIZE.x - size.x) / 2.0, SIZE.y + ART_BELOW - size.y)
	corner = (corner + DoorArt.shake_offset(_shake_tick)).round()
	if texture:
		draw_texture(texture, corner)
	if mode == Mode.LOCKED:
		var gate_size := GATE_TEXTURE.get_size()
		draw_texture(
			GATE_TEXTURE, corner + DOORWAYS[index] - Vector2(gate_size.x / 2.0, gate_size.y)
		)
	elif mode == Mode.DONE:
		var bob := sin(Clock.tick * 0.08) * 3.0
		var relic_size := RELIC_TEXTURE.get_size()
		draw_texture(
			RELIC_TEXTURE,
			(corner + Vector2((size.x - relic_size.x) / 2.0, -relic_size.y - 4.0 + bob)).round()
		)
