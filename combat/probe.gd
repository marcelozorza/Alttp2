class_name Probe
extends PhysicsShapeQueryParameters2D
## Pergunta à física quem está dentro de uma forma neste instante. É assim que um
## golpe, uma explosão ou a ponta da guia acham em quem tocaram.


## A forma fica com o centro em at. spared são os corpos que não contam, quase sempre
## o de quem ataca.
func _init(area: Shape2D, at: Vector2, spared: Array[RID] = []) -> void:
	shape = area
	transform = Transform2D(0.0, at)
	exclude = spared


## Quem a forma toca, no máximo most formas de corpo. asker é qualquer desenho do
## mesmo mundo. Um corpo de várias formas vem uma vez por forma tocada.
func touched(asker: CanvasItem, most := 64) -> Array[Object]:
	var found: Array[Object] = []
	for result: Dictionary in asker.get_world_2d().direct_space_state.intersect_shape(self, most):
		found.append(result["collider"])
	return found


func is_clear(asker: CanvasItem) -> bool:
	return asker.get_world_2d().direct_space_state.intersect_shape(self, 1).is_empty()
