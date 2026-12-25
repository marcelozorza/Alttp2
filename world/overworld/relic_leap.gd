class_name RelicLeap
extends Node2D
## A relíquia na primeira volta ao mundo depois da vitória: espera sobre a cabeça do
## Giorgino enquanto a cortina abre, salta com ele e bate no medalhão da porta
## (world/overworld/entrance.gd), que vira ouro nessa hora. É só desenho.

signal struck

const SHEET := preload("res://art/relic_small.res")
const TWINKLE := preload("res://art/twinkle.res")
const STRIKE := preload("res://art/medal_strike.res")
const LIGHT := Color("#fff1c4")
## Dos pés do desenho ao meio da pata, que é a origem do nó.
const MIDDLE := Vector2(0.0, -14.0)
## Onde ela espera, a partir do meio da soleira, e por quantos ticks.
const HELD := Vector2(0.0, -45.0)
const HELD_TICKS := 50
## Ticks do salto, a altura dele e de quantos em quantos ticks ela solta um brilho no
## caminho.
const LEAP_TICKS := 34
const LEAP_HEIGHT := 36.0
const TRAIL_TICKS := 3

var _medal := Vector2.ZERO
var _born_tick := 0


## medal é o meio do medalhão, a partir da soleira.
func _init(medal: Vector2) -> void:
	_medal = medal
	position = HELD


func _ready() -> void:
	_born_tick = Clock.tick
	add_child(Shine.new())


func _physics_process(_delta: float) -> void:
	queue_redraw()
	var age := Clock.tick - _born_tick - HELD_TICKS
	if age < 0:
		position = ArtTexture.pixel(HELD + Vector2(0.0, sin(age * 0.12) * 2.0))
		return
	if age == 0:
		Sfx.play(&"relic_leap", self)
		var player := Player.find(get_tree())
		if player:
			player.art.gesture(&"cheer")
	var flown := float(age) / LEAP_TICKS
	var arc := Vector2(0.0, -LEAP_HEIGHT * 4.0 * flown * (1.0 - flown))
	position = ArtTexture.pixel(HELD.lerp(_medal, flown) + arc)
	if age >= LEAP_TICKS:
		_strike()
	elif age % TRAIL_TICKS == 0:
		OneShot.spawn(self, TWINKLE, &"pop", global_position)


func _strike() -> void:
	Sfx.play(&"medal_gold", self)
	OneShot.spawn(self, STRIKE, &"strike", global_position)
	Lighting.burst(global_position, 120.0, LIGHT, 16)
	struck.emit()
	queue_free()


func _draw() -> void:
	SHEET.draw(self, SHEET.frame(&"turn", Clock.tick), -MIDDLE)
