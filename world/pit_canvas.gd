class_name PitCanvas
extends Node2D
## O fundo dos buracos de uma sala, desenhado embaixo do chão. O que há lá embaixo depende
## do tema: o céu, na torre suspensa, lava ao longe no castelo final, um lago na mina. As
## nuvens ou a névoa correm por cima dele. O buraco que leva ao andar de baixo não tem fundo:
## nele se vê o próprio andar (FloorBelow). O do buraco negro é o redemoinho (BlackHole).

const SHADER := preload("res://world/pit.gdshader")
## Quanto o que passa por cima do fundo anda, em pixels do mundo por segundo.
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
	if clouds:
		look.set_shader_parameter(&"clouds", load(clouds))
	return look


## Cria o fundo dos buracos da sala, se houver algum, e acende a luz que sobe deles.
static func add_to(view: MapView, area: Rect2i, look: DungeonTheme) -> PitCanvas:
	var pit := _new_pit(view, area, look)
	if pit:
		view.add_child(pit)
	if not pit or look.pit_glow == Color.BLACK:
		return pit
	for cell: Vector2i in view.map.find_all(MapLegend.HOLE):
		if area.has_point(cell) and posmod(cell.x + cell.y * 2, 5) == 0:
			view.lights.append([ChapterMap.center_of(cell), GLOW_REACH, look.pit_glow, 0.2])
	return pit


## O mesmo, nos buracos do andar que se vê embaixo de outro.
static func add_under(view: MapView, below: FloorBelow, look: DungeonTheme) -> void:
	var pit := _new_pit(view, below.window(), look)
	if pit:
		below.lay(pit)


## Os fundos são grandes: só vai para a memória o que a sala mostra.
static func _new_pit(view: MapView, area: Rect2i, look: DungeonTheme) -> PitCanvas:
	var pit := PitCanvas.new()
	pit.spread_to(view.map, area)
	if pit._strips.is_empty():
		pit.free()
		return null
	pit._texture = load(look.pit)
	pit.texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED
	pit.material = view.pit_look(look.pit_clouds, look.pit_drift)
	return pit


## Fica embaixo de todos os buracos que a sala tem agora.
func spread_to(map: ChapterMap, area: Rect2i) -> void:
	_strips = ChapterMap.runs_of(map.find_all(MapLegend.HOLE).filter(area.has_point))
	queue_redraw()


func _draw() -> void:
	for strip: Rect2i in _strips:
		draw_texture_rect(_texture, ChapterMap.pixels_of(strip), false)
