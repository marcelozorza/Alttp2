class_name PitCanvas
extends Node2D
## O fundo dos buracos e dos buracos negros de uma sala, desenhado embaixo do chão. O
## que há lá embaixo depende do tema: o céu, na torre suspensa, lava ao longe no
## castelo final, um lago na mina. As nuvens ou a névoa correm por cima dele. O
## buraco negro é o mesmo em qualquer tema, com uma poeira que passa mais perto. O
## buraco que leva ao andar de baixo não tem fundo: nele se vê o próprio andar (FloorBelow).

const SHADER := preload("res://world/pit.gdshader")
const BLACK := "res://art/pit_abyss.res"
const VEIL := "res://art/pit_veil.res"
## Quanto o buraco negro e o que passa por cima do fundo andam, em pixels do mundo
## por segundo.
const BLACK_DRIFT := Vector2(2.0, 0.6)
const CLOUD_DRIFT := Vector2(7.0, 1.6)
## Alcance de cada luz do fundo, em pixels do mundo. Uma a cada cinco casas.
const GLOW_REACH := 88.0

## Trechos de casas seguidas.
var _strips: Array[Rect2i] = []
var _texture: Texture2D


## O material de um fundo que anda, com ou sem nuvens por cima. O MapView
## guarda um de cada e acerta o tempo deles.
static func make_look(clouds: String, drift: Vector2) -> ShaderMaterial:
	var look := ShaderMaterial.new()
	look.shader = SHADER
	look.set_shader_parameter(&"drift", drift)
	look.set_shader_parameter(&"cloud_drift", CLOUD_DRIFT)
	look.set_shader_parameter(&"endless", clouds == VEIL)
	if clouds:
		look.set_shader_parameter(&"clouds", load(clouds))
	return look


## Cria um nó para os buracos e um para os buracos negros da sala, só se houver, e
## acende a luz que sobe dos buracos.
static func add_to(view: MapView, area: Rect2i, look: DungeonTheme) -> void:
	for pit: PitCanvas in _all_in(view, area, look):
		view.add_child(pit)
	if look.pit_glow == Color.BLACK:
		return
	for cell: Vector2i in view.map.find_all(MapLegend.HOLE):
		if area.has_point(cell) and posmod(cell.x + cell.y * 2, 5) == 0:
			view.lights.append([ChapterMap.center_of(cell), GLOW_REACH, look.pit_glow, 0.2])


## O mesmo, nos buracos do andar que se vê embaixo de outro.
static func add_under(view: MapView, below: FloorBelow, look: DungeonTheme) -> void:
	for pit: PitCanvas in _all_in(view, below.window(), look):
		below.lay(pit)


## Os fundos são grandes: só vai para a memória o que a sala mostra.
static func _all_in(view: MapView, area: Rect2i, look: DungeonTheme) -> Array[PitCanvas]:
	var pits: Array[PitCanvas] = []
	for kind: Array in [
		[MapLegend.HOLE, look.pit, look.pit_clouds, look.pit_drift],
		[MapLegend.BLACK_HOLE, BLACK, VEIL, BLACK_DRIFT],
	]:
		var strips := ChapterMap.runs_of(view.map.find_all(kind[0]).filter(area.has_point))
		if strips.is_empty():
			continue
		var pit := PitCanvas.new()
		pit._strips = strips
		pit._texture = load(kind[1])
		pit.texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED
		pit.material = view.pit_look(kind[2], kind[3])
		pits.append(pit)
	return pits


func _draw() -> void:
	for strip: Rect2i in _strips:
		draw_texture_rect(_texture, ChapterMap.pixels_of(strip), false)
