class_name Cliff
extends Ledge
## O barranco do mundo, que separa o planalto da baixada: o mesmo degrau duplo das
## dungeons, com a mesma regra, só que já pintado no chão com o resto do mundo.

## Da casa ao pé dele ao meio da seguinte. Dele se cai sempre: onde há um prédio encravado ao
## pé, o da mina, quem desce passa por cima e pousa na frente da porta.
const OVER_ROOF := 38.0


func _ready() -> void:
	add_child(BoxShape.make(size, size / 2.0))


func landings() -> Array[float]:
	return [0.0, OVER_ROOF]


func _draw() -> void:
	pass
