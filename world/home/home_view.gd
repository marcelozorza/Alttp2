class_name HomeView
extends Node2D
## Provisório: a conversa da arte entrega o desenho da casa.


func furnish(_layer: Node2D) -> void:
	pass


func _draw() -> void:
	for y: int in HomeLayout.MAP.size():
		for x: int in (HomeLayout.MAP[y] as String).length():
			var tone := {"#": "#4a3a2c", "o": "#7b5a3a"}
			var color: String = tone.get(HomeLayout.MAP[y][x], "#b08a5a")
			draw_rect(Rect2(Vector2(x, y) * ChapterMap.TILE, Vector2.ONE * ChapterMap.TILE), color)
