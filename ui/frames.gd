class_name Frames
## Molduras da interface, que esticam sem deformar os cantos. Os desenhos saem
## de tools/pixel/interface.py, e cada um tem 32 pixels de lado no mundo.

## Canto de cada moldura que não estica, em pixels do mundo.
const CORNER := 12.0

static var _made := {}


## Moldura pronta para draw_style_box. É a mesma para todos que a pedem.
static func box(name: StringName) -> StyleBoxTexture:
	if not _made.has(name):
		_made[name] = make(name)
	return _made[name]


## Moldura nova, para quem vai mudar as folgas dela.
static func make(name: StringName, padding := Vector2.ZERO) -> StyleBoxTexture:
	var result := StyleBoxTexture.new()
	result.texture = load("res://art/ui_%s.res" % name)
	result.set_texture_margin_all(CORNER)
	result.content_margin_left = padding.x
	result.content_margin_right = padding.x
	result.content_margin_top = padding.y
	result.content_margin_bottom = padding.y
	return result


## Desenha a moldura no retângulo. Só pode ser chamado dentro do _draw.
static func draw(canvas: CanvasItem, name: StringName, rect: Rect2) -> void:
	canvas.draw_style_box(box(name), rect)
