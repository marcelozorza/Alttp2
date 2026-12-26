class_name Stairwell
extends StaticBody2D
## Uma ponta de uma escada entre andares: um vão na parede do norte, dentro do arco dos
## portões, com degraus que sobem para a luz ou que descem para o escuro (2026-12-24).
##
## O vão é sólido, como a parede. O Giorgino passa por ele quando anda para o norte
## contra os degraus, e quem percebe é world/chapter/stairwells.gd. A origem fica no
## canto superior esquerdo.

## A luz que vem do andar de cima: cor, alcance e altura acima do chão.
const LIGHT := Color(0.40, 0.48, 0.58)
const REACH := 84.0
const LIGHT_HEIGHT := 26.0

## Tamanho em pixels.
var size := Vector2(64.0, 32.0)
## Leva para cima ou para baixo.
var goes_up := true
## O arco, da pedra do tema da sala.
var doorway: SpriteSheet


func _ready() -> void:
	add_child(BoxShape.make(size, size / 2.0))
	if goes_up:
		Lighting.add(self, REACH, LIGHT, 0.0, _foot() + Vector2.UP * LIGHT_HEIGHT)


func _draw() -> void:
	doorway.draw(self, doorway.frame(&"stairs_up" if goes_up else &"stairs_down", 0), _foot())


## O meio da base do vão.
func _foot() -> Vector2:
	return Vector2(size.x / 2.0, size.y)
