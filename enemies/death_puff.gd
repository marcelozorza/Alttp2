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

var _born_tick := 0
## Ticks de espera, para os chefes soltarem várias nuvens em sequência.
var _delay := 0
var _body: Sprite2D


## Cria a nuvem no lugar do desenho de um inimigo, na camada dos efeitos do
## chão, ou ao lado dele se a cena não tiver essa camada. Com wait, a nuvem
## espera esses ticks e não mostra o desenho, e shift a desloca.
static func spawn(art: CreatureArt, wait := 0, shift := Vector2.ZERO) -> void:
	var puff := DeathPuff.new()
	puff._delay = wait
	var middle := art.bounds().get_center() - Vector2(0.0, art.lift)
	if wait == 0:
		puff._body = Sprite2D.new()
		puff._body.material = CreatureArt.FLASH_MATERIAL
		puff._body.position = -middle - Vector2(0.0, art.lift)
		art.copy_to(puff._body)
		puff.add_child(puff._body)
	var layer := art.get_tree().get_first_node_in_group("floor_effects") as Node2D
	if layer == null:
		layer = art.get_parent().get_parent() as Node2D
	layer.add_child(puff)
	puff.global_position = art.global_position + middle + shift


func _ready() -> void:
	_born_tick = Clock.tick
	# Por cima dos objetos da sala.
	z_as_relative = false
	z_index = 50
	if _body:
		_body.set_instance_shader_parameter(&"flash", BODY_FLASH)


func _physics_process(_delta: float) -> void:
	var age := _age()
	if _body:
		_body.visible = age < BODY_TICKS and posmod(age, 4) < 2
	if age == BODY_TICKS:
		Lighting.burst(global_position, 70.0, LIGHT_COLOR, 14)
	elif age >= BODY_TICKS + PUFF.duration(&"puff"):
		queue_free()
		return
	queue_redraw()


func _age() -> int:
	return Clock.tick - _born_tick - _delay


func _draw() -> void:
	var age := _age() - BODY_TICKS
	if age >= 0:
		PUFF.draw(self, PUFF.frame(&"puff", age))
