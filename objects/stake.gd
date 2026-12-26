class_name Stake
extends StaticBody2D
## Estaca da guia retrátil (items/leash.gd): uma argola grande de aço num toco,
## sólida como uma parede. A coleira da guia presa na argola puxa o Giorgino
## até a casa diante da estaca. Ator do mapa (MapLegend.STAKE,
## "+"), montado pela cena do capítulo. O desenho fica no
## nó Art da cena.
##
## A origem fica na base, abaixo do centro da casa, para a ordenação por
## profundidade.

## Deslocamento do centro da casa até a base.
const BASE_OFFSET := Vector2(0.0, 8.0)
## O meio da argola, a partir do centro da casa, e o raio dela.
const RING := Vector2(0.0, -15.0)
const RING_RADIUS := 8.0


func _ready() -> void:
	collision_layer = Layers.SCENERY
	collision_mask = 0


## Casa do mapa em que a estaca está.
func cell() -> Vector2i:
	return ChapterMap.cell_of(global_position - BASE_OFFSET)
