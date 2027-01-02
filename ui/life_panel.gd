class_name LifePanel
extends HudPanel
## A vida na barra do alto, em corações de dois pontos, cheios, pela metade ou
## vazios. Com mais de ROW corações passa a ocupar duas linhas (pedido de Marcelo em
## 2026-11-07: "corações na barra lá em cima, mas ossos que dão a energia").
##
## O coração que perde pontos se parte, o que ganha se enche num clarão, um depois do
## outro, e o último que sobra bate. Eles ficam num rebaixo da barra, que cresce com a
## vida máxima.

const SHEET := preload("res://art/hearts.res")
## A sequência de cada quantidade de pontos, parado e batendo.
const CLIPS: Array[StringName] = [&"empty", &"half", &"full"]
const BEATS: Array[StringName] = [&"empty", &"half_beat", &"full_beat"]
## Passo entre dois corações na linha e entre as duas linhas.
const STEP := Vector2(18.0, 16.0)
## Canto do primeiro coração, com uma linha só e com duas.
const TOP := Vector2(0.0, 2.0)
const TOP_OF_TWO := Vector2(0.0, -6.0)
## Corações que cabem numa linha, antes do cronômetro.
const ROW := 12
## Folga do rebaixo antes do canto do primeiro coração e depois do passo do último.
const SLOT_MARGIN := 4.0
## Ticks de um coração que se enche ao seguinte e de uma batida do último à outra.
const NEXT := 5
const BEAT_EVERY := 56

## Os pontos de cada coração.
var _hearts: Array[HudCount] = []


func _init() -> void:
	super(_paint_hearts)


func show_life(health: int, max_health: int) -> void:
	var is_first := _hearts.is_empty()
	var wait := 0
	var frames := PackedInt32Array()
	var bursts := PackedInt32Array()
	for i: int in ceili(max_health / 2.0):
		if i == _hearts.size():
			_hearts.append(HudCount.new(HudCount.UNKNOWN if is_first else 0))
		var heart := _hearts[i]
		var points := clampi(health - i * 2, 0, 2)
		if points != heart.value:
			heart.follow(points)
			if heart.value > heart.before:
				heart.tick += wait
				wait += NEXT
		frames.append(_frame_of(heart, health <= 2))
		bursts.append(_burst_of(heart))
	show_values([frames, bursts])


## O coração como ele está. Enquanto espera a vez de se encher, segue como era.
func _frame_of(heart: HudCount, is_last: bool) -> int:
	var points := heart.before if Clock.tick < heart.tick else heart.value
	if is_last:
		return SHEET.frame(BEATS[points], Clock.tick % BEAT_EVERY)
	return SHEET.frame(CLIPS[points], 0)


## O que passa por cima do coração que mudou, ou -1.
func _burst_of(heart: HudCount) -> int:
	for one: Array in [[&"fill", heart.since_rise()], [&"crack", heart.since_fall()]]:
		if one[1] >= 0 and one[1] < SHEET.duration(one[0]):
			return SHEET.frame(one[0], one[1])
	return -1


func _paint_hearts(_panel: HudPanel, frames: PackedInt32Array, bursts: PackedInt32Array) -> void:
	draw_slot(-SLOT_MARGIN, mini(frames.size(), ROW) * STEP.x + SLOT_MARGIN)
	var top := TOP if frames.size() <= ROW else TOP_OF_TWO
	for row: PackedInt32Array in [frames, bursts]:
		for i: int in row.size():
			if row[i] >= 0:
				SHEET.draw(self, row[i], top + Vector2(i % ROW, i / ROW) * STEP)
