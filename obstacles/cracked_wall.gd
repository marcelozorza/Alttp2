class_name CrackedWall
extends Obstacle
## Parede rachada, feita da parede do tema da sala. Só a explosão da bomba abre
## a passagem. O buraco no meio, as fendas e as pedras caídas ao pé são a marca
## que o jogador aprende a procurar. Aberta, sobram os tocos dos dois lados e
## o entulho.
##
## Ela é um pedaço da parede da sala: o RoomPainter pinta a alvenaria em volta dela sem
## quina nem vão, e a sombra ao pé também é dele.

## A parede caiu, agora ou numa visita anterior.
signal fell

## Folha do tema da sala: a parede, o que sobra dela e os pedaços que voam.
var sheet: SpriteSheet = preload("res://art/breach_stone.res")
## Ligado, a passagem corre de leste a oeste.
var sideways := false
## As grades das salas em volta. De lado, a parede cobre as lanças do topo dela, e de pé as pinta
## de novo por cima, senão pareceria um degrau que a mola sobe.
var railings: Array[Railing] = []

var _blow := Vector2.ZERO


func take_hit(amount: int, direction: Vector2, kind := Hit.Kind.SWORD) -> void:
	_blow = direction
	super(amount, direction, kind)


func clear_silently() -> void:
	super()
	fell.emit()


func _draw() -> void:
	if cleared:
		BlockArt.draw(self, sheet, size, Vector2.ZERO, 1.0, "rest_" + _prefix())
		return
	_draw_standing()
	if not sideways:
		return
	draw_set_transform(-position)
	for railing: Railing in railings:
		railing.paint_over(self, Rect2(position, size))
	draw_set_transform(Vector2.ZERO)


## A parede de pé, tremendo quando leva um golpe que não a abre.
func _draw_standing() -> void:
	BlockArt.draw(self, sheet, size, _shake_offset(), 1.0, _prefix())


## A parede se parte, e os pedaços voam para longe da explosão.
func _clear() -> void:
	super()
	_scatter(sheet)
	fell.emit()


func _scatter(from: SpriteSheet) -> void:
	var push := Vector2.UP if _blow.y <= 0.0 else Vector2.DOWN
	if sideways:
		push = Vector2.RIGHT if _blow.x >= 0.0 else Vector2.LEFT
	Debris.burst(self, from, size, push)


## Começo do nome dos desenhos da passagem lateral.
func _prefix() -> String:
	return "side_" if sideways else ""
