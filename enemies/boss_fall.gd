class_name BossFall
extends Node2D
## Derrota de um chefe: o corpo treme e pisca, estouros pipocam nele cada vez
## mais depressa, e o último leva o desenho embora. As três pancadas caem junto
## com as do som (boss_die em tools/sfx.py).
##
## É só desenho: o chefe já saiu do jogo quando isto começa. A relíquia salta
## de dentro do último estouro (items/relic.gd).

const POP := preload("res://art/boss_pop.res")
const BURST := preload("res://art/boss_burst.res")
const POP_CLIPS: Array[StringName] = [&"pop_0", &"pop_1", &"pop_2"]
## Ticks da segunda pancada e da última, que leva o corpo. A primeira é na hora.
const SECOND_BLAST := 19
const LAST_BLAST := 42
## Tick de cada estouro pequeno.
const POPS: Array[int] = [0, 2, 9, 14, 19, 20, 22, 26, 29, 32, 35, 37, 39]
## Ticks em branco depois de cada pancada, e em que tick o branco não sai mais.
const WHITE_TICKS := 4
const WHITEOUT := 34
const WHITE := Color(1.0, 1.0, 1.0, 0.95)
## Tick em que os raios começam a vazar do corpo.
const RAYS_TICK := 22
const LIGHT_COLOR := Color(0.78, 0.66, 0.42)

var _born_tick := 0
## Parte pintada do corpo, a partir dos pés, já na altura em que ele estava.
var _rect := Rect2()
var _lift := 0.0
var _shadow := 0.0
var _body := Sprite2D.new()
var _front := Node2D.new()


## Cria a queda no lugar do desenho de um chefe, ao lado dele.
static func spawn(art: CreatureArt) -> void:
	var fall := BossFall.new()
	fall._lift = art.lift
	fall._rect = art.bounds()
	fall._rect.position.y -= art.lift
	fall._shadow = art.shadow_span()
	art.copy_to(fall._body, fall)
	art.get_parent().get_parent().add_child(fall)
	fall.global_position = art.global_position


func _ready() -> void:
	_born_tick = Clock.tick
	_body.material = CreatureArt.FLASH_MATERIAL
	add_child(_body)
	# Os estouros ficam por cima de tudo que está de pé na sala.
	_front.z_as_relative = false
	_front.z_index = 50
	_front.draw.connect(_draw_front)
	add_child(_front)
	_blast(80.0, 1.6)


func _physics_process(_delta: float) -> void:
	var age := Clock.tick - _born_tick
	match age:
		SECOND_BLAST:
			_blast(100.0, 2.0)
		RAYS_TICK:
			var shine := Shine.new()
			shine.position = ArtTexture.pixel(_rect.get_center())
			shine.lasts = LAST_BLAST - RAYS_TICK
			_front.add_child(shine)
		LAST_BLAST:
			_blast(190.0, 4.0)
			queue_redraw()
	if age >= LAST_BLAST + BURST.duration(&"burst"):
		queue_free()
		return
	_move_body(age)
	_front.queue_redraw()


## Clarão e tremor da tela de uma pancada.
func _blast(reach: float, force: float) -> void:
	Lighting.burst(global_position + _rect.get_center(), reach, LIGHT_COLOR, 16)
	Shake.start(self, force)


## O corpo treme mais e pisca mais depressa conforme a queda corre, e termina
## branco, até o clarão do último estouro cobrir o lugar dele.
func _move_body(age: int) -> void:
	_body.visible = age < LAST_BLAST + 2
	var struck := age % SECOND_BLAST < WHITE_TICKS
	var blink := posmod(age, 8 if age < SECOND_BLAST else 5) < 2
	var white := struck or blink or age >= WHITEOUT
	_body.set_instance_shader_parameter(&"flash", WHITE if white else Hit.NO_FLASH)
	var side := 1.0 if posmod(age, 4) < 2 else -1.0
	_body.position = ArtTexture.pixel(Vector2(side * (1.0 + 2.0 * age / LAST_BLAST), -_lift))


func _draw() -> void:
	if Clock.tick - _born_tick < LAST_BLAST:
		GroundShadow.draw(self, Vector2.ZERO, _shadow)


## Os estouros pequenos se espalham pelo corpo sem formar fila, e o último sai
## do meio dele.
func _draw_front() -> void:
	var age := Clock.tick - _born_tick
	for number: int in POPS.size():
		var clip := POP_CLIPS[number % POP_CLIPS.size()]
		var life := age - POPS[number]
		if life < 0 or life >= POP.duration(clip):
			continue
		var spread := Vector2(
			fposmod(0.5 + number * 0.7549, 1.0), fposmod(0.4 + number * 0.5698, 1.0)
		)
		var at := _rect.position + _rect.size * (Vector2(0.12, 0.10) + spread * 0.76)
		POP.draw(_front, POP.frame(clip, life), ArtTexture.pixel(at))
	if age >= LAST_BLAST:
		var place := ArtTexture.pixel(_rect.get_center())
		BURST.draw(_front, BURST.frame(&"burst", age - LAST_BLAST), place)
