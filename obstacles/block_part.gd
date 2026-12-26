class_name BlockPart
extends Node2D
## Uma peça de um bloqueio que fica em pé, na camada dos personagens, que passam pela
## frente e por trás dela: a estaca de uma grade, uma folha ou o arco de um portão. A
## origem é o ponto do chão que decide quem passa na frente.

## O quadro de quem não aparece.
const GONE := -1

## O lado para onde segue a fila de que a peça faz parte, ou zero.
var row := Vector2.ZERO

var _sheet: SpriteSheet
## Onde fica a origem dos desenhos, a partir do nó.
var _at: Vector2
## Largura da mancha de sombra embaixo da peça. Zero é a de quem desenha a sombra no chão
## por conta própria.
var _shadow: float
## Falso na peça que corre para o fundo da tela: a silhueta dela não se deita no chão.
var _upright: bool
## O material dela sem clarão.
var _resting: ShaderMaterial
var _index := GONE
var _shift := Vector2.ZERO


func _init(sheet: SpriteSheet, at := Vector2.ZERO, shadow := 0.0, upright := true) -> void:
	_resting = Lighting.STILL if upright and shadow > 0.0 else Lighting.BUILT
	material = _resting
	_sheet = sheet
	_at = at
	_shadow = shadow
	_upright = upright


## Mostra um quadro da folha, ou GONE. shift é o tremor do golpe errado.
func pose(index: int, shift := Vector2.ZERO) -> void:
	if index == _index and shift == _shift:
		return
	_index = index
	_shift = shift
	queue_redraw()


## Cobre a peça com uma cor. A transparência dela é a força. Só enquanto clareia ela ocupa um
## lugar na placa (Lighting.BODY).
func flash(color: Color) -> void:
	material = Lighting.BODY if color.a > 0.0 else _resting
	if color.a > 0.0:
		set_instance_shader_parameter(&"flash", color)


func _draw() -> void:
	if _index == GONE:
		Footing.leave(self)
	elif not _upright:
		_sheet.draw(self, _index, _at + _shift)
	else:
		if _shadow > 0.0:
			Footing.stand(self, _sheet, _index, _shadow, _at + _shift)
		else:
			Footing.paint(self, _sheet, _index, _at + _shift)
			Footing.shade_apart(self)
		Footing.line_up(self, row)
