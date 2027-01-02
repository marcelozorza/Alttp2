class_name Gauge
## A barra fina em cima da cabeça de alguém: a vida de um inimigo e a gosma que
## trava a espada do Giorgino. Contorno escuro, fundo roxo e o cheio em dois tons,
## com a luz em cima. É interface, e quem usa a põe por cima da luz da sala.

const HEIGHT := 4.0
const EDGE := 4.0 / 3.0
const LINE := Color("#1b1626")
const EMPTY := Color("#4a3f56")
## O que acabou de sair dela, antes de apagar.
const LOST := Color("#fff1c4")


## Desenha a barra com o meio do alto dela na origem do nó. amount e lost vão de 0 a 1.
static func draw(
	canvas: CanvasItem, width: float, amount: float, color: Color, lost := 0.0
) -> void:
	var bar := Rect2(-width / 2.0, 0.0, width, HEIGHT)
	canvas.draw_rect(bar.grow(EDGE), LINE)
	canvas.draw_rect(bar, EMPTY)
	if lost > amount:
		canvas.draw_rect(Rect2(bar.position, Vector2(width * lost, HEIGHT)), LOST)
	var full := Vector2(width * amount, HEIGHT)
	canvas.draw_rect(Rect2(bar.position, full), color.darkened(0.22))
	canvas.draw_rect(Rect2(bar.position, full * Vector2(1.0, 0.5)), color.lightened(0.18))
