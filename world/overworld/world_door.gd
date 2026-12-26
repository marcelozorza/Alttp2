class_name WorldDoor
extends StaticBody2D
## Porta do mundo de fora: duas casas de largura, que barram, com a fachada por cima. Quem
## encosta na soleira vindo do sul entra. A origem fica no meio da soleira, para a
## ordenação por profundidade.

const SIZE := Vector2(64.0, 32.0)
const TOUCH_MARGIN := 4.0
## De onde sai a luz da porta, a partir da origem, e a de uma porta acesa: raio e cor.
const DOOR := Vector2(0.0, -8.0)
const DOOR_LIGHT := [56.0, WARM]
const WARM := Color("#ffcf52")
const FLICKER := 0.12

var _touch: Area2D
var _used := false


func _ready() -> void:
	add_child(BoxShape.standing(SIZE))
	# Só a soleira chama: quem passa rente à lateral da fachada segue o caminho dele.
	_touch = BoxShape.touch_area(BoxShape.make(Vector2(SIZE.x, TOUCH_MARGIN * 2.0)))
	add_child(_touch)


func _physics_process(_delta: float) -> void:
	if _used:
		return
	for body: Node2D in _touch.get_overlapping_bodies():
		if body is Player:
			_touched()


## Centro da casa logo ao sul, onde o personagem aparece ao voltar.
func exit_position() -> Vector2:
	return global_position + Vector2(0.0, ChapterMap.TILE / 2.0)


## O Giorgino encostou na soleira.
func _touched() -> void:
	_used = true
	Sfx.play(&"enter_dungeon")


func _light_door(light: Array) -> void:
	if light:
		Lighting.add(self, light[0], light[1], FLICKER, DOOR)
