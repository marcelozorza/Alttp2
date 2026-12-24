class_name DeathPuff
extends Node2D
## Nuvem de quando um inimigo é vencido (pedido de Marcelo em 2026-11-11).
##
## O inimigo some do jogo na hora, e o desenho dele leva o último golpe: voa um pouco
## para trás na pose da pancada, piscando em branco, até a nuvem estourar. Nada aqui
## muda o jogo: ele já deixou de existir para a física quando isto começa.

const PUFF := preload("res://art/death_puff.res")
## Ticks do desenho do inimigo antes da nuvem, os de cada pisca e quanto ele sai do
## chão no meio deles, para cada pixel que anda.
const BODY_TICKS := 10
const BLINK_TICKS := 4
const HOP := 0.7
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
var _look := Vector2.DOWN
## Até onde o golpe o joga, e a altura de quem voava.
var _thrown := Vector2.ZERO
var _height := 0.0
var _body := CreatureArt.new()


## Cria a nuvem no lugar do desenho de um inimigo, na camada dos efeitos do chão, ou
## ao lado dele se a cena não tiver essa camada. thrown é até onde o golpe o joga.
static func spawn(art: CreatureArt, look: Vector2, thrown: Vector2) -> void:
	var puff := DeathPuff.new()
	puff._look = look
	puff._thrown = thrown
	puff._height = art.lift
	puff._body.sheet = art.sheet
	puff._body.shadow_at_origin = art.shadow_at_origin
	puff._body.bar_shown = false
	FloorEffects.of(art.get_parent()).add_child(puff)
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
	add_child(_body)
	_throw_body(0)


func _physics_process(_delta: float) -> void:
	var age := Clock.tick - _born_tick
	if age < BODY_TICKS:
		_throw_body(age)
		return
	var area := _body.painted_area()
	Lighting.burst(area.get_center(), 70.0, LIGHT_COLOR, 14)
	cloud(self, area)
	queue_free()


func _throw_body(age: int) -> void:
	var share := float(age) / BODY_TICKS
	_body.position = _thrown * share * (2.0 - share)
	_body.lift = _height + _thrown.length() * HOP * sin(share * PI)
	_body.flash(BODY_FLASH if posmod(age, BLINK_TICKS) < BLINK_TICKS / 2 else Hit.NO_FLASH)
	_body.play(&"hit", _look, age)
