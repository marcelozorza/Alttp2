class_name MapWalls
## Colisão das casas sólidas de um mapa em texto. Junta as casas de cada
## linha em trechos contínuos, uma forma de colisão por trecho, o que dá
## poucas formas mesmo num mapa grande.


static func build(map: ChapterMap, body: StaticBody2D, solid := "#") -> void:
	var is_solid := func(cell: Vector2i) -> bool: return solid.contains(map.tile(cell))
	for run: Rect2i in ChapterMap.runs_in(Rect2i(0, 0, map.width, map.height), is_solid):
		var place := ChapterMap.pixels_of(run)
		body.add_child(BoxShape.make(place.size, place.get_center()))
