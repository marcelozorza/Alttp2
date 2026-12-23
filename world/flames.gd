class_name Flames
extends Node2D
## Chamas das tochas de uma sala. As vizinhas ficam fora de fase, para não
## piscarem juntas. Contam no relógio do jogo, então duram o mesmo em qualquer
## monitor e param na pausa.

## Sequência da chama na folha.
var clip := &"burn"
var sheet: SpriteSheet
var positions: Array[Vector2] = []
## Apagadas, não aparecem nem gastam nada: é o caso das salas fora da tela.
var lit := true:
	set(value):
		if value != lit:
			lit = value
			visible = lit
			set_physics_process(lit)

## Quadro desenhado por último. As chamas só são redesenhadas quando ele muda.
var _drawn := -1


func _physics_process(_delta: float) -> void:
	var frame := sheet.frame(clip, Clock.tick)
	if frame != _drawn:
		_drawn = frame
		queue_redraw()


func _draw() -> void:
	var ticks := sheet.duration(clip)
	for i: int in positions.size():
		sheet.draw(self, sheet.frame(clip, Clock.tick + i * ticks * 3 / 8), positions[i])
