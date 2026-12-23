class_name Loops
extends Node2D
## Desenhos em laço, como as chamas das tochas de uma sala, as bandeiras, a
## goteira e a névoa da cascata. Os vizinhos ficam fora de fase, para não se
## mexerem juntos. Contam no relógio do jogo, então duram o mesmo em qualquer
## monitor e param na pausa.

## Quanto da área tem de estar na tela para eles aparecerem, em pixels do
## mundo. A ponta das chamas passa do alto da sala, e sem isso ela aparecia na
## borda da sala de cima.
const MARGIN := 6.0

## A folha e a sequência dela que se repete, em cada um dos pontos.
var sheet: SpriteSheet
var clip := &""
var positions: Array[Vector2] = []
## Onde eles ficam no mundo. Fora da tela, não aparecem nem gastam nada. Sem
## área, estão sempre à vista.
var area := Rect2()
## De cabeça para baixo, como num reflexo.
var upended := false
## Ticks sem nada entre uma volta e a outra.
var rest := 0

## Passo desenhado por último. O laço só é redesenhado quando ele muda.
var _drawn := -1


## Um laço com a primeira sequência da folha.
static func of(frames: SpriteSheet, points: Array[Vector2], room := Rect2()) -> Loops:
	var loops := Loops.new()
	loops.sheet = frames
	loops.clip = frames.clips.keys()[0]
	loops.positions = points
	loops.area = room
	return loops


func _physics_process(_delta: float) -> void:
	if area.has_area():
		var view := get_canvas_transform().affine_inverse() * get_viewport_rect()
		visible = view.intersects(area.grow(-MARGIN))
	var step := Clock.tick * sheet.length(clip) / sheet.duration(clip)
	if visible and step != _drawn:
		_drawn = step
		queue_redraw()


func _draw() -> void:
	var ticks := sheet.duration(clip)
	var turn := ticks + rest
	var way := Vector2(1.0, -1.0) if upended else Vector2.ONE
	for i: int in positions.size():
		var elapsed := (Clock.tick + i * turn * 3 / 8) % turn
		if elapsed < ticks:
			draw_set_transform(positions[i], 0.0, way)
			sheet.draw(self, sheet.frame(clip, elapsed))
