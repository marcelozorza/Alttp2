class_name FloorEffects
## A camada dos efeitos de chão da cena em curso, entre o piso e os
## personagens. O que está nela some ao trocar de sala (Chapter).

const GROUP := &"floor_effects"


## A camada da cena, ou o pai de near nas cenas sem ela.
static func of(near: Node) -> Node:
	var layer := near.get_tree().get_first_node_in_group(GROUP)
	return layer if layer else near.get_parent()
