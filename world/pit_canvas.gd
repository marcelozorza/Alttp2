class_name PitCanvas
extends Node2D
## O fundo dos buracos e dos abismos de uma sala, desenhado embaixo do chão. O
## que há lá embaixo depende do tema: o céu, na torre suspensa, lava ao longe no
## castelo final, um lago na mina. As nuvens ou a névoa correm por cima dele. O
## abismo mostra estrelas em qualquer tema, com uma poeira que passa mais perto. Pelo
## buraco que leva ao andar de baixo se vê o chão dele, parado, e no meio das nuvens da
## torre ele tem uma orla (PitClearing).

const SHADER := preload("res://world/pit.gdshader")
const ABYSS := "res://art/pit_abyss.res"
const VEIL := "res://art/pit_veil.res"
## Quanto o abismo e o que passa por cima do fundo andam, em pixels do mundo
## por segundo.
const ABYSS_DRIFT := Vector2(2.0, 0.6)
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


## Cria um nó para os buracos e um para os abismos da sala, só se houver, e
## acende a luz que sobe dos buracos.
static func add_to(view: MapView, area: Rect2i, look: DungeonTheme) -> void:
	_add(view, area, MapLegend.HOLE, look.pit, look.pit_clouds, look.pit_drift)
	_add(view, area, MapLegend.DROP, look.pit_below, "", Vector2.ZERO)
	_add(view, area, MapLegend.ABYSS, ABYSS, VEIL, ABYSS_DRIFT)
	if look.pit_clearing:
		_add_clearings(view, area, look)
	if look.pit_glow == Color.BLACK:
		return
	for cell: Vector2i in view.map.find_all(MapLegend.HOLE):
		if area.has_point(cell) and posmod(cell.x + cell.y * 2, 5) == 0:
			view.lights.append([ChapterMap.center_of(cell), GLOW_REACH, look.pit_glow, 0.2])


## Os fundos são grandes: só vai para a memória o que a sala mostra.
static func _add(
	view: MapView, area: Rect2i, character: String, bottom: String, clouds: String, drift: Vector2
) -> void:
	var strips := ChapterMap.runs_of(view.map.find_all(character).filter(area.has_point))
	if strips.is_empty():
		return
	var pit := PitCanvas.new()
	pit._strips = strips
	pit._texture = load(bottom)
	pit.texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED
	pit.material = view.pit_look(clouds, drift)
	view.add_child(pit)


## A orla dos buracos que ficam soltos no meio de um vão, longe de todo chão.
static func _add_clearings(view: MapView, area: Rect2i, look: DungeonTheme) -> void:
	var places := view.map.slot_groups(MapLegend.DROP).filter(
		func(place: Rect2i) -> bool:
			return area.encloses(place) and ChapterMap.cells_in(place.grow(1)).all(view.map.is_pit)
	)
	if places:
		var clearing := PitClearing.over(look.pit_clearing, places)
		view.add_child(clearing)
		view.enliven(area, clearing)


func _draw() -> void:
	for strip: Rect2i in _strips:
		draw_texture_rect(_texture, ChapterMap.pixels_of(strip), false)
