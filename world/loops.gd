class_name Loops
extends Node2D
## Desenhos em laço, como as chamas das tochas de uma sala e a névoa da
## cascata. Os vizinhos ficam fora de fase, para não se mexerem juntos. Contam
## no relógio do jogo, então duram o mesmo em qualquer monitor e param na pausa.

## Sequência do laço na folha.
var clip := &"burn"
var sheet: SpriteSheet
var positions: Array[Vector2] = []
## De cabeça para baixo, como num reflexo.
var upended := false
## Apagados, não aparecem nem gastam nada: é o caso das salas fora da tela.
var lit := true:
	set(value):
		if value != lit:
			lit = value
			visible = lit
			set_physics_process(lit)

## Quadro desenhado por último. O laço só é redesenhado quando ele muda.
var _drawn := -1


func _physics_process(_delta: float) -> void:
	var frame := sheet.frame(clip, Clock.tick)
	if frame != _drawn:
		_drawn = frame
		queue_redraw()


func _draw() -> void:
	var ticks := sheet.duration(clip)
	var way := Vector2(1.0, -1.0) if upended else Vector2.ONE
	for i: int in positions.size():
		draw_set_transform(positions[i], 0.0, way)
		sheet.draw(self, sheet.frame(clip, Clock.tick + i * ticks * 3 / 8))
