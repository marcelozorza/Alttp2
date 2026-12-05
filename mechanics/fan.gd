class_name Fan
extends StaticBody2D
## Ventilador: um pilar que sopra sem parar numa direção fixa
## (mechanics/wind.gd). Não fere nem morre. O vento empurra o personagem e
## carrega a bomba solta no chão até onde não se chega a pé. Só sopra com o
## personagem na sala (set_active).
##
## Arte de tools/art/gba_mecanismos.py: um pilar de pedra com a hélice de
## ferro na frente, que gira ligado, e a seta de bronze no alto apontando
## para onde ele sopra.
##
## A origem fica no centro da base, para a ordenação por profundidade.

const SIZE := Vector2(24.0, 16.0)
const FRAMES: Array[Texture2D] = [
	preload("res://art/fan_1.svg"),
	preload("res://art/fan_2.svg"),
]
const ARROWS := {
	Vector2i.RIGHT: preload("res://art/fan_arrow_right.svg"),
	Vector2i.LEFT: preload("res://art/fan_arrow_left.svg"),
	Vector2i.UP: preload("res://art/fan_arrow_up.svg"),
	Vector2i.DOWN: preload("res://art/fan_arrow_down.svg"),
}
## Ticks de cada quadro da hélice girando.
const SPIN_TICKS := 3
## Centro da placa da seta no alto do pilar, a partir da origem.
const ARROW_CENTER := Vector2(0.0, -27.5)

var direction := Vector2.RIGHT

var _active := false


func _ready() -> void:
	collision_layer = Layers.SCENERY
	var shape := CollisionShape2D.new()
	var rectangle := RectangleShape2D.new()
	rectangle.size = SIZE
	shape.shape = rectangle
	shape.position = Vector2(0.0, -SIZE.y / 2.0)
	add_child(shape)


func set_active(active: bool) -> void:
	_active = active
	queue_redraw()


func _physics_process(delta: float) -> void:
	if not _active:
		return
	Wind.push(get_tree(), global_position, direction, delta)
	queue_redraw()


func _draw() -> void:
	GroundShadow.draw(self, Vector2(0.0, -2.0), 28.0)
	var frame := 0
	if _active:
		frame = posmod(floori(float(Clock.tick) / SPIN_TICKS), 2)
	draw_texture(FRAMES[frame], Vector2(-15.0, -34.0))
	var arrow: Texture2D = ARROWS.get(Vector2i(direction.round()), null)
	if arrow:
		draw_texture(arrow, (ARROW_CENTER - arrow.get_size() / 2.0).round())
	if _active:
		Wind.draw(self, direction)
