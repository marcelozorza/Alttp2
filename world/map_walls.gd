class_name MapWalls
## Colisão das casas sólidas de um mapa em texto. Junta as casas de cada
## linha em trechos contínuos, uma forma de colisão por trecho, o que dá
## poucas formas mesmo num mapa grande.


## As casas vêm linha por linha.
static func build(solid: Array[Vector2i], body: StaticBody2D) -> void:
	for run: Rect2i in ChapterMap.runs_of(solid):
		var place := ChapterMap.pixels_of(run)
		body.add_child(BoxShape.make(place.size, place.get_center()))
