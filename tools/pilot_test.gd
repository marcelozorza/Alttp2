class_name PilotTest
extends PlayTest
## Base dos testes que andam sozinhos por um caminho achado no mapa
## (tools/route_test.gd e tools/full_run_test.gd): a pergunta à física e a
## condução pelos botões de direção.

const DIRS: Array[Vector2i] = [Vector2i.UP, Vector2i.DOWN, Vector2i.LEFT, Vector2i.RIGHT]
## Tamanho da caixa que pergunta à física se uma casa está livre.
const PROBE := Vector2(20.0, 14.0)
## Distância ao centro da casa em que o piloto passa à próxima.
const ARRIVE := 5.0
const DEADZONE := 3.0
## Ticks sem chegar à próxima casa antes de refazer o caminho.
const STALL_TICKS := 90

var _query := PhysicsShapeQueryParameters2D.new()
## Empacado, o piloto troca o eixo que corrige primeiro.
var _major_first := false


func _init() -> void:
	var shape := RectangleShape2D.new()
	shape.size = PROBE
	_query.shape = shape
	_query.collision_mask = Layers.SCENERY


## Uma direção de cada vez: com desvio nos dois eixos, corrige primeiro o
## menor, para não apertar a diagonal contra a quina de uma parede.
func _steer(offset: Vector2) -> void:
	if absf(offset.x) > DEADZONE and absf(offset.y) > DEADZONE:
		if (absf(offset.x) < absf(offset.y)) != _major_first:
			offset.y = 0.0
		else:
			offset.x = 0.0
	_press(&"move_right", offset.x > DEADZONE)
	_press(&"move_left", offset.x < -DEADZONE)
	_press(&"move_down", offset.y > DEADZONE)
	_press(&"move_up", offset.y < -DEADZONE)


func _press(action: StringName, on: bool) -> void:
	if on and not Input.is_action_pressed(action):
		Input.action_press(action)
	elif not on and Input.is_action_pressed(action):
		Input.action_release(action)
