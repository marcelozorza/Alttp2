class_name BoneDrop
extends Node2D
## Ossinho que um inimigo deixa ao morrer, a cada tantos mortos (pedido de
## Marcelo em 2026-11-07, para a morte, que recomeça a dungeon, não ficar dura
## demais). Recupera vida quando o personagem passa por cima e some sozinho
## depois de um tempo, piscando antes. Fica na camada dos efeitos do chão,
## então some ao trocar de sala.

const SHEET := preload("res://art/bone.res")
const TWINKLE := preload("res://art/twinkle.res")
## Ticks do pulo ao aparecer e altura dele, em pixels.
const POP_TICKS := 24
const POP_HEIGHT := 24.0
const TOW_HEIGHT := 6.0
## De quanto em quanto tempo um brilho passa por ele depois de cair, e as duas pontas do osso,
## que brilham uma de cada vez. É o que o separa dos ossos velhos do chão.
const GLINT_TICKS := 90
const GLINTS: Array[Vector2] = [Vector2(-7.0, -17.0), Vector2(6.0, -8.0)]
## Uma luz fraca e curta, no meio dele, que devolve a cor que o escuro da sala tira.
const LIGHT := Color(0.29, 0.28, 0.25)
const LIGHT_REACH := 28.0
const MIDDLE := Vector2(0.0, -12.0)
## Ticks até sumir, e quantos antes do fim ele pisca.
const LIFE_TICKS := 600
const BLINK_TICKS := 120
## Distância do personagem, em pixels, em que o ossinho é pego.
const PICK_RADIUS := 20.0

## Quanto de vida o ossinho devolve, antes da escala de dano da dungeon, que
## a dungeon aplica ao soltar o ossinho (world/chapter/chapter.gd).
@export_range(1, 12, 1) var heal_amount := 2

## Do que vem atrás do osso bumerangue, onde ele se desenha, a partir do lugar em que está.
var towed := Vector2.ZERO

var _born_tick := 0
var _light: Lighting.Source


func _ready() -> void:
	# O osso bumerangue e a guia retrátil procuram os ossinhos soltos por
	# este grupo.
	add_to_group("bone_drops")
	_born_tick = Clock.tick
	_light = Lighting.add(self, LIGHT_REACH, LIGHT, 0.0, MIDDLE)


func _physics_process(_delta: float) -> void:
	var age := Clock.tick - _born_tick
	if age >= LIFE_TICKS:
		queue_free()
		return
	var player := Player.find(get_tree())
	if player and not player.is_dead():
		if global_position.distance_to(player.global_position) <= PICK_RADIUS:
			player.heal(heal_amount)
			Sfx.play(&"bone_pick", self)
			OneShot.spawn(self, TWINKLE, &"pop", global_position + Vector2(0.0, -10.0))
			queue_free()
			return
	if _light:
		_light.at = towed + MIDDLE + Vector2.UP * _rise(age)
	queue_redraw()


## A altura dele no pulo, ou atrás do osso bumerangue, em pixels.
func _rise(age: int) -> float:
	if towed != Vector2.ZERO:
		return TOW_HEIGHT
	var t := minf(float(age) / POP_TICKS, 1.0)
	return POP_HEIGHT * 4.0 * t * (1.0 - t)


## Pula ao aparecer e pisca antes de sumir. A origem fica nos pés do inimigo
## que o deixou, e o desenho fica logo acima dela.
func _draw() -> void:
	var age := Clock.tick - _born_tick
	if age > LIFE_TICKS - BLINK_TICKS and floori(age / 4.0) % 2 == 1:
		return
	GroundShadow.draw(self, towed, 18.0)
	var at := towed + Vector2(0.0, -2.0 - _rise(age))
	SHEET.draw(self, SHEET.frame(&"bob", age), ArtTexture.pixel(at))
	var rested := age - POP_TICKS
	if towed == Vector2.ZERO and rested >= 0 and rested % GLINT_TICKS < TWINKLE.duration(&"pop"):
		var end := GLINTS[rested / GLINT_TICKS % GLINTS.size()]
		TWINKLE.draw(self, TWINKLE.frame(&"pop", rested % GLINT_TICKS), ArtTexture.pixel(end))
