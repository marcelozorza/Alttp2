class_name SparkThread
extends Node2D
## O fio de centelhas que corre do mecanismo até a grade que ele moveu, na cor dela. Quem bate
## no cristal vê quais grades mudaram, e o fio aponta até para a que está fora da tela.
##
## A grade não espera por ele. O som, a passagem e as estacas mudam no tick do golpe, e o fio
## chega logo depois. É só desenho, sem efeito no jogo.

const SHEET := preload("res://art/fence_spark.res")
## Pixels entre duas centelhas.
const SPACING := 13.0
## Ticks que a ponta do fio leva até a grade, esteja ela perto ou longe.
const SWEEP := 8.0
## A curva do fio, como parte do comprimento dele, e a menor e a maior, em pixels.
const BEND := 0.16
const LEAST_BEND := 8.0
const MOST_BEND := 36.0
## Quanto cada centelha sai da linha, em pixels, para o fio não parecer traçado a régua.
const STRAY: Array[float] = [0.0, 3.0, -2.0, 1.0, -3.0, 2.0]

var _clip := &""
var _spots := PackedVector2Array()
var _born_tick := 0


## Solta o fio de um ponto do mundo a outro, na camada dos efeitos, que some ao trocar de sala.
## clip é o tipo da grade. Ele fica acima do escuro da sala, porque a centelha tem luz própria.
static func run(near: CanvasItem, from: Vector2, to: Vector2, clip: StringName) -> void:
	var thread := SparkThread.new()
	thread._clip = clip
	thread._born_tick = Clock.tick
	thread._lay(to - from, CameraFollow.ceiling(near) - from.y)
	thread.z_as_relative = false
	thread.z_index = Lighting.LAYER + 1
	FloorEffects.of(near).add_child(thread)
	thread.global_position = ArtTexture.pixel(from)


## Marca o lugar de cada centelha num arco que sobe, ou que desce onde a barra do HUD o cobriria.
## ceiling é a altura dela a partir do começo do fio. O fio em pé se curva para o lado.
func _lay(way: Vector2, ceiling: float) -> void:
	var length := way.length()
	var bend := clampf(length * BEND, LEAST_BEND, MOST_BEND)
	var side := way.orthogonal().normalized()
	var falls := way.y / 2.0 - bend < ceiling
	if falls != (side.y > 0.0):
		side = -side
	var top := way / 2.0 + side * 2.0 * bend
	var count := maxi(ceili(length / SPACING), 2)
	for index: int in count:
		var share := float(index + 1) / count
		var spot := (top * share).lerp(top.lerp(way, share), share)
		_spots.append(ArtTexture.pixel(spot + side * STRAY[index % STRAY.size()]))


func _physics_process(_delta: float) -> void:
	if Clock.tick - _born_tick >= SWEEP + SHEET.duration(_clip):
		queue_free()
	else:
		queue_redraw()


func _draw() -> void:
	for index: int in _spots.size():
		var age := Clock.tick - _born_tick - floori(SWEEP * index / _spots.size())
		if age >= 0 and age < SHEET.duration(_clip):
			SHEET.draw(self, SHEET.frame(_clip, age), _spots[index])
