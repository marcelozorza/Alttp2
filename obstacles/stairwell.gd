class_name Stairwell
extends StaticBody2D
## Uma ponta de uma escada entre andares (2026-12-26): o buraco no chão, com degraus em
## caracol que descem para o escuro, ou a mesma escada em pé, que sobe rente à parede do
## norte e acaba na altura do muro. Nenhuma das duas tem luz: a do arco que havia na parede
## parecia vir de fora.
##
## Ela é sólida. O Giorgino passa por ela quando anda para o norte contra a entrada, e quem
## percebe é world/chapter/stairwells.gd. A origem fica no meio da base das quatro casas que ela
## ocupa.

## O contorno da guarda, em pixels do mundo a partir do pé dela: redondo nos cantos, para se dar a
## volta sem esbarrar no vazio, e reto na frente, onde o círculo faria escorregar para o lado quem
## chega e segue apertando para o norte.
const OUTLINE: Array[Vector2] = [
	Vector2(-20.0, -1.0),
	Vector2(20.0, -1.0),
	Vector2(32.0, -18.0),
	Vector2(32.0, -42.0),
	Vector2(20.0, -56.0),
	Vector2(-20.0, -56.0),
	Vector2(-32.0, -42.0),
	Vector2(-32.0, -18.0),
]
## Quanto a entrada da que sobe fica ao leste do meio, em pixels do mundo. A do buraco fica no
## meio.
const CLIMB_ASIDE := 8.0 * ArtTexture.PIXEL

## Leva para cima ou para baixo.
var goes_up := true
## As duas pontas, na pedra e no piso do tema da sala.
var sheet: SpriteSheet


func _ready() -> void:
	var rim := ConvexPolygonShape2D.new()
	rim.points = PackedVector2Array(OUTLINE)
	var shape := CollisionShape2D.new()
	shape.shape = rim
	add_child(shape)


func _draw() -> void:
	sheet.draw(self, sheet.frame(&"up" if goes_up else &"down", 0), Vector2.ZERO)
