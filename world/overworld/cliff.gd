class_name Cliff
extends Ledge
## O barranco do mundo, que separa o planalto da baixada: o mesmo degrau duplo das
## dungeons, com a mesma regra, só que já pintado no chão com o resto do mundo.


func _ready() -> void:
	add_child(BoxShape.make(size, size / 2.0))


func _draw() -> void:
	pass
