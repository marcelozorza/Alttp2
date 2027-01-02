class_name HudCount
extends RefCounted
## Um número do HUD e a última mudança dele: de quanto era e em que tick mudou. O
## ícone ao lado dele responde: pula e cintila quando sobe, treme quando desce.

const TWINKLE := preload("res://art/twinkle.res")
## O primeiro valor não conta como mudança.
const UNKNOWN := -1
## Ticks do pulo do ícone e a altura dele, em pixels.
const HOP_TICKS := 16
const HOP := 5.0

var value := UNKNOWN
var before := UNKNOWN
var tick := 0


func _init(start := UNKNOWN) -> void:
	value = start
	before = start


func follow(now: int) -> void:
	if now == value:
		return
	before = now if value == UNKNOWN else value
	value = now
	tick = Clock.tick


## Ticks desde que o número subiu, ou ENDLESS se a última mudança não foi essa.
func since_rise() -> int:
	return Clock.tick - tick if value > before else SpriteSheet.ENDLESS


func since_fall() -> int:
	return Clock.tick - tick if value < before else SpriteSheet.ENDLESS


## Quanto o ícone sai do lugar.
func jolt() -> Vector2:
	if value < before:
		return BlockArt.shake_offset(tick)
	var part := minf(float(since_rise()) / HOP_TICKS, 1.0)
	return Vector2(0.0, -HOP * sin(part * PI))


## O quadro da cintilação ao lado do ícone, ou -1.
func glint() -> int:
	var elapsed := since_rise()
	return TWINKLE.frame(&"pop", elapsed) if elapsed < TWINKLE.duration(&"pop") else -1
