class_name DeathPuff
extends Node2D
## Nuvem de quando um inimigo é vencido (pedido de Marcelo em 2026-11-11).
##
## O inimigo some na hora, e a nuvem fica no lugar dele: primeiro o último
## quadro pisca em branco, depois a nuvem estoura. Nada aqui muda o jogo: o
## inimigo já deixou de existir para a física quando a nuvem aparece.

const PUFF := preload("res://art/death_puff.res")
## Ticks em que o desenho do inimigo pisca antes da nuvem.
const BODY_TICKS := 8
const BODY_FLASH := Color(1.0, 1.0, 1.0, 0.95)
const LIGHT_COLOR := Color(0.55, 0.5, 0.42)
## Quanto do desenho uma nuvem cobre, e os ticks entre uma e a próxima.
const REACH := 42.0
const GAP := 3
## Quanto o arranjo de várias nuvens gira, para elas não formarem um quadrado.
const TILT := 0.4
## Ticks do clarão, o primeiro quadro da nuvem.
const FLASH_TICKS := 3

var _born_tick := 0
## Lugar do desenho no mundo.
var _area := Rect2()
var _body := Sprite2D.new()


## Cria a nuvem no lugar do desenho de um inimigo, na camada dos efeitos do
## chão, ou ao lado dele se a cena não tiver essa camada.
static func spawn(art: CreatureArt) -> void:
	var puff := DeathPuff.new()
	puff._area = art.painted_area()
	puff._body.position = Vector2(0.0, -art.lift)
	art.copy_to(puff._body)
	var layer := art.get_tree().get_first_node_in_group("floor_effects") as Node2D
	if layer == null:
		layer = art.get_parent().get_parent() as Node2D
	layer.add_child(puff)
	puff.global_position = art.global_position


## Cobre um pedaço do mundo: uma nuvem para quem é pequeno, e várias para quem
## é grande. Na derrota elas estouram uma atrás da outra. Na chegada vêm todas
## juntas e sem o clarão.
static func cloud(near: Node, area: Rect2, defeat := true) -> void:
	var grid := Vector2i((area.size / REACH).round()).clampi(1, 2)
	var step := area.size / Vector2(grid)
	var count := grid.x * grid.y
	for index: int in count:
		var cell := Vector2(index % grid.x, floorf(float(index) / grid.x))
		var offset := (cell + Vector2(0.5, 0.5)) * step - area.size / 2.0
		var wait := (index * 3 % count) * GAP if defeat else -FLASH_TICKS - index
		OneShot.spawn(near, PUFF, &"puff", area.get_center() + offset.rotated(TILT), true, wait)


func _ready() -> void:
	_born_tick = Clock.tick
	# Por cima dos objetos da sala.
	z_as_relative = false
	z_index = 50
	_body.material = CreatureArt.FLASH_MATERIAL
	add_child(_body)
	_body.set_instance_shader_parameter(&"flash", BODY_FLASH)


func _physics_process(_delta: float) -> void:
	var age := Clock.tick - _born_tick
	_body.visible = posmod(age, 4) < 2
	if age >= BODY_TICKS:
		Lighting.burst(_area.get_center(), 70.0, LIGHT_COLOR, 14)
		cloud(self, _area)
		queue_free()
