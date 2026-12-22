class_name SaveStone
extends StaticBody2D
## Pedra de salvamento. Encostar nela enche a vida e marca o ponto de volta
## da sessão (Progress.mark_checkpoint): não há gravação em arquivo. A
## pata gravada acende por um instante, e um anel se abre no chão.
##
## A origem fica no centro da base, para a ordenação por profundidade.

const SHEET := preload("res://art/save_stone.res")
const SIZE := Vector2(24.0, 12.0)
const TOUCH_MARGIN := 6.0
const LIT_TICKS := 60
## O anel é redondo no chão, que é visto de cima e de frente.
const RING_FLAT := Vector2(1.0, 0.5)
const RING_COLOR := Color("#fbd45e")
const LIGHT := Color("#e6a531")

var _lit_tick := -1000


func _ready() -> void:
	add_child(BoxShape.standing(SIZE))
	var reach := SIZE + Vector2.ONE * TOUCH_MARGIN * 2.0
	var touch := BoxShape.touch_area(BoxShape.make(reach, Vector2(0.0, -SIZE.y / 2.0)))
	touch.body_entered.connect(_on_body_entered)
	add_child(touch)


func _physics_process(_delta: float) -> void:
	if Clock.tick - _lit_tick <= LIT_TICKS + 1:
		queue_redraw()


func _on_body_entered(body: Node2D) -> void:
	var player := body as Player
	if not player:
		return
	player.health = player.max_health
	Progress.mark_checkpoint()
	Sfx.play(&"save")
	_lit_tick = Clock.tick
	Lighting.burst(global_position + Vector2(0.0, -24.0), 130.0, LIGHT, LIT_TICKS)


func _draw() -> void:
	var elapsed := Clock.tick - _lit_tick
	var lit := elapsed <= LIT_TICKS
	if lit:
		var progress := float(elapsed) / LIT_TICKS
		var color := RING_COLOR
		color.a *= 1.0 - progress
		draw_set_transform(Vector2(0.0, -4.0), 0.0, RING_FLAT)
		draw_arc(Vector2.ZERO, 14.0 + progress * 28.0, 0.0, TAU, 32, color, 3.0)
		draw_set_transform(Vector2.ZERO)
	GroundShadow.draw(self, Vector2(0.0, -2.0), 34.0)
	SHEET.draw(self, SHEET.frame(&"lit" if lit else &"idle", 0))
