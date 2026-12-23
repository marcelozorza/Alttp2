class_name PitCanvas
extends Node2D
## O fundo dos buracos e dos abismos de uma sala, desenhado embaixo do chão. O
## padrão corre devagar, para o vão ter profundidade: na torre suspensa são
## nuvens em duas camadas, nas outras dungeons, uma névoa quase preta, e no
## abismo, estrelas numa névoa violeta.

const SHADER := preload("res://world/pit.gdshader")
## Os fundos são grandes: só vai para a memória o que a dungeon mostra.
const DARK := "res://art/pit_dark.res"
const ABYSS := "res://art/pit_abyss.res"
## Pixels do mundo por segundo de cada camada.
const DRIFT := Vector2(2.0, 0.6)
const CLOUD_DRIFT := Vector2(7.0, 1.6)

## Trechos de casas seguidas, em pixels do mundo.
var _strips: Array[Rect2] = []
var _texture: Texture2D


## O material de um fundo, com ou sem nuvens por cima. O MapView guarda um de
## cada e acerta o tempo deles.
static func make_look(clouds: Texture2D) -> ShaderMaterial:
	var look := ShaderMaterial.new()
	look.shader = SHADER
	look.set_shader_parameter(&"drift", DRIFT)
	look.set_shader_parameter(&"cloud_drift", CLOUD_DRIFT)
	if clouds:
		look.set_shader_parameter(&"clouds", clouds)
	return look


## Cria um nó para os buracos e um para os abismos da sala, só se houver.
static func add_to(view: MapView, area: Rect2i, look: DungeonTheme) -> void:
	for character: String in [MapLegend.HOLE, MapLegend.ABYSS]:
		var pit := PitCanvas.new()
		pit._collect(view.map, area, character)
		if pit._strips.is_empty():
			pit.free()
			continue
		var is_sky := character == MapLegend.HOLE and look.pit_clouds != null
		pit._texture = look.pit if is_sky else load(ABYSS if character == MapLegend.ABYSS else DARK)
		pit.texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED
		pit.material = view.pit_look(look.pit_clouds if is_sky else null)
		view.add_child(pit)


func _collect(map: ChapterMap, area: Rect2i, character: String) -> void:
	for y: int in range(area.position.y, area.end.y):
		var start := -1
		for x: int in range(area.position.x, area.end.x + 1):
			var inside := x < area.end.x and map.tile(Vector2i(x, y)) == character
			if inside and start < 0:
				start = x
			elif not inside and start >= 0:
				var strip := Rect2(start, y, x - start, 1)
				_strips.append(Rect2(strip.position * TileAtlas.TILE, strip.size * TileAtlas.TILE))
				start = -1


func _draw() -> void:
	for strip: Rect2 in _strips:
		draw_texture_rect(_texture, strip, false)
