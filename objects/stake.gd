class_name Stake
extends StaticBody2D
## Estaca da guia retrátil (items/leash.gd): um gancho de aço no alto de um poste, sólido
## como uma parede. A argola da guia se encaixa nele e puxa o Giorgino até a casa diante
## da estaca. O gancho fica bem acima das pontas das lanças do gradil dos buracos, para se ver
## que a guia passa por cima delas (Marcelo, 2026-12-27). Ator do mapa (MapLegend.STAKE,
## "+"), montado pela cena do capítulo. O desenho fica no nó Art da cena.
##
## A origem fica na base, abaixo do centro da casa, para a ordenação por
## profundidade.

## Deslocamento do centro da casa até a base.
const BASE_OFFSET := Vector2(0.0, 8.0)

## O meio da argola encaixada no gancho, a partir do centro da casa.
var grip := Vector2(-2.0, -28.0)


func _ready() -> void:
	collision_layer = Layers.SCENERY
	collision_mask = 0


## Casa do mapa em que a estaca está.
func cell() -> Vector2i:
	return ChapterMap.cell_of(global_position - BASE_OFFSET)
