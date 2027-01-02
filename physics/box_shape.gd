class_name BoxShape
## Forma de colisão retangular pronta para virar filha de um corpo ou de uma
## área. É a forma de quase tudo o que fica parado no jogo.


static func make(size: Vector2, center := Vector2.ZERO) -> CollisionShape2D:
	var rectangle := RectangleShape2D.new()
	rectangle.size = size
	var shape := CollisionShape2D.new()
	shape.shape = rectangle
	shape.position = center
	return shape


## Forma de quem tem a origem no centro da base, como todo objeto de pé.
static func standing(size: Vector2) -> CollisionShape2D:
	return make(size, Vector2(0.0, -size.y / 2.0))


## Área que só percebe quem encosta, sem ser percebida, com a forma dada.
static func touch_area(shape: CollisionShape2D) -> Area2D:
	var area := Area2D.new()
	area.add_child(shape)
	area.monitorable = false
	return area
