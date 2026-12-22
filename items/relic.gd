class_name Relic
extends Area2D
## Relíquia do fim do capítulo. Aparece quando o chefe cai, e tocar nela
## conclui o capítulo.

signal collected

const SHEET := preload("res://art/relic.res")
const LIGHT := Color("#fff1c4")
## Meio da relíquia, que flutua acima do chão.
const CENTER := Vector2(0.0, -28.0)

var _collected := false


func _ready() -> void:
	var shape := CollisionShape2D.new()
	var circle := CircleShape2D.new()
	circle.radius = 22.0
	shape.shape = circle
	add_child(shape)
	body_entered.connect(_on_body_entered)
	Lighting.add(self, 150.0, LIGHT, 0.06)
	var shine := Shine.new()
	shine.position = CENTER
	add_child(shine)


func _physics_process(_delta: float) -> void:
	queue_redraw()


func _on_body_entered(body: Node2D) -> void:
	if _collected or not (body is Player):
		return
	_collected = true
	Sfx.play(&"relic")
	collected.emit()


func _draw() -> void:
	var bob := sin(Clock.tick * 0.08) * 4.0
	GroundShadow.draw(self, Vector2.ZERO, 34.0)
	SHEET.draw(self, SHEET.frame(&"turn", Clock.tick), ArtTexture.pixel(Vector2(0.0, -14.0 + bob)))
