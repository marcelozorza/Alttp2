class_name Air
extends Node2D
## O que anda no ar: neve, poeira, brasas, vaga-lumes, penas, folhas. É só
## desenho, de poucos pixels, para o lugar parecer vivo sem disputar a atenção
## com quem ataca.
##
## Nenhum grão guarda estado. O lugar dele sai do número dele e do relógio do
## jogo, num campo pouco maior que a tela e preso ao mundo: o que sai por um
## lado volta pelo outro, fora da vista. Numa dungeon cada grão obedece ao tema
## da casa em que está, então duas salas de temas diferentes não se misturam
## quando a câmera passa de uma para a outra.

const SHEET := preload("res://art/air.res")
## Por lugar, os tipos de grão: a sequência, quantos há na tela, de quantos em
## quantos ticks cada um renasce noutro ponto (zero nunca renasce), o rumo em
## pixels do mundo por tick e quanto balança para cada lado.
const PLACES := {
	"stone":
	[
		[&"mote_stone", 12, 330, Vector2(0.05, -0.05), Vector2(5.0, 3.0)],
		[&"speck_stone", 20, 290, Vector2(-0.04, -0.03), Vector2(7.0, 4.0)],
	],
	"castle":
	[
		[&"mote_castle", 12, 330, Vector2(0.04, -0.06), Vector2(5.0, 3.0)],
		[&"speck_castle", 20, 290, Vector2(-0.03, -0.05), Vector2(7.0, 4.0)],
	],
	"ice":
	[
		[&"flake_0", 40, 0, Vector2(-0.10, 0.30), Vector2(6.0, 0.0)],
		[&"flake_1", 30, 0, Vector2(-0.17, 0.44), Vector2(8.0, 0.0)],
		[&"flake_2", 16, 0, Vector2(-0.24, 0.58), Vector2(10.0, 0.0)],
	],
	"moss":
	[
		[&"speck_moss", 14, 290, Vector2(0.05, -0.10), Vector2(8.0, 3.0)],
		[&"firefly", 18, 240, Vector2(0.08, -0.04), Vector2(16.0, 10.0)],
	],
	"kennel":
	[
		[&"mote_kennel", 7, 330, Vector2(0.05, -0.04), Vector2(5.0, 3.0)],
		[&"speck_kennel", 10, 290, Vector2(-0.04, -0.03), Vector2(7.0, 4.0)],
		[&"fur", 4, 0, Vector2(0.04, 0.16), Vector2(14.0, 0.0)],
	],
	"windmill":
	[
		[&"mote_windmill", 12, 310, Vector2(0.20, 0.02), Vector2(4.0, 5.0)],
		[&"speck_windmill", 20, 250, Vector2(0.30, 0.04), Vector2(5.0, 6.0)],
	],
	"sky":
	[
		[&"feather", 6, 0, Vector2(0.09, 0.13), Vector2(18.0, 3.0)],
		[&"breeze", 14, 330, Vector2(0.30, 0.0), Vector2.ZERO],
	],
	"mine":
	[
		[&"speck_mine", 14, 290, Vector2(0.03, 0.06), Vector2(6.0, 3.0)],
		[&"grit", 2, 410, Vector2.ZERO, Vector2.ZERO],
	],
	"keep":
	[
		[&"ember", 26, 230, Vector2(0.04, -0.40), Vector2(7.0, 0.0)],
	],
	"world":
	[
		[&"seed", 9, 0, Vector2(0.24, 0.05), Vector2(6.0, 8.0)],
		[&"leaf_green", 4, 0, Vector2(0.40, 0.20), Vector2(10.0, 5.0)],
		[&"leaf_dry", 3, 0, Vector2(0.34, 0.24), Vector2(12.0, 5.0)],
		[&"butterfly_gold", 2, 0, Vector2(0.06, -0.02), Vector2(42.0, 24.0)],
		[&"butterfly_blue", 2, 0, Vector2(-0.05, 0.03), Vector2(38.0, 30.0)],
		[&"butterfly_white", 2, 0, Vector2(0.04, 0.04), Vector2(46.0, 20.0)],
	],
}
## O que tem luz própria fica acima do mapa de luz.
const GLOWING: Array[StringName] = [&"ember", &"firefly"]
## O que só passa sobre o vão, para não parecer um golpe de vento no caminho.
const OVER_PIT: Array[StringName] = [&"breeze"]
## Folga do campo em volta da tela, em pixels do mundo.
const MARGIN := 40.0
## Ticks de um balanço inteiro e o quanto ele se alonga por pixel de balanço,
## para o que vai mais longe não correr.
const BEAT := 190.0
const BEAT_PER_PIXEL := 16.0
## Passos que espalham os grãos por igual, sem grade à vista (sequência R2).
const SPREAD := Vector2(0.7548776662, 0.5698402910)
## Ticks entre um desenho e o seguinte.
const REDRAW := 2

## O lugar, fora das dungeons.
@export var place := "world"

## O mapa da dungeon, com o tema de cada casa. Fora delas não há.
var map_view: MapView

var _glow := Node2D.new()
## O tema do ar de cada casa já consultada, vazio dentro da pedra.
var _air := {}


func _ready() -> void:
	z_as_relative = false
	z_index = Lighting.LAYER - 1
	_glow.z_as_relative = false
	_glow.z_index = Lighting.LAYER + 1
	_glow.draw.connect(_paint.bind(_glow, true))
	add_child(_glow)


func _physics_process(_delta: float) -> void:
	if Clock.tick % REDRAW == 0:
		queue_redraw()
		_glow.queue_redraw()


func _draw() -> void:
	_paint(self, false)


func _paint(canvas: CanvasItem, glowing: bool) -> void:
	var corner := get_canvas_transform().affine_inverse().origin
	var field := Rect2(corner, Stage.LOGICAL).grow(MARGIN)
	for name: String in _places(Rect2(corner, Stage.LOGICAL)):
		for index: int in PLACES[name].size():
			if GLOWING.has(PLACES[name][index][0]) == glowing:
				_paint_kind(canvas, name, index, field)


## Os lugares à vista: nas dungeons, os temas nos quatro cantos da tela.
func _places(shown: Rect2) -> Array:
	if not map_view:
		return [place]
	var found := {}
	for step: Vector2 in [Vector2.ZERO, Vector2.RIGHT, Vector2.DOWN, Vector2.ONE]:
		found[map_view.theme_of(ChapterMap.cell_of(shown.position + shown.size * step)).name] = true
	return found.keys()


func _paint_kind(canvas: CanvasItem, name: String, index: int, field: Rect2) -> void:
	var kind: Array = PLACES[name][index]
	var clip: StringName = kind[0]
	var count: int = kind[1]
	var life: int = kind[2]
	var drift: Vector2 = kind[3]
	var sway: Vector2 = kind[4]
	var lasts := SHEET.duration(clip)
	var rhythm := TAU / (BEAT + BEAT_PER_PIXEL * sway.length())
	var tick := Clock.tick
	# Cada grão nasce numa hora diferente e anda num passo só dele.
	var apart := int((life if life else 1000) * 0.618)
	for i: int in count:
		var age := tick + i * apart
		var number := i + index * 53 + 1
		if life:
			number += age / life * count
			age %= life
			if age >= lasts:
				continue
		var pace := 0.75 + fposmod(number * 0.191, 0.5)
		var beat := (tick * pace + i * 61) * rhythm
		var at := field.size * (SPREAD * number).posmod(1.0) + drift * (age * pace)
		at += Vector2(sin(beat), sin(beat * 1.7 + i)) * sway
		at = field.position + (at - field.position).posmodv(field.size)
		if _shows(name, clip, at):
			SHEET.draw(canvas, SHEET.frame(clip, age), ArtTexture.pixel(at))


func _shows(name: String, clip: StringName, at: Vector2) -> bool:
	if not map_view:
		return true
	var cell := ChapterMap.cell_of(at)
	if not _air.has(cell):
		_air[cell] = _theme_of_air(cell)
	return _air[cell] == name and (not OVER_PIT.has(clip) or map_view.map.is_pit(cell))


## Dentro da pedra não há ar. A face da parede fica atrás dele.
func _theme_of_air(cell: Vector2i) -> String:
	if map_view.map.is_wall(cell) and not map_view.map.is_face(cell):
		return ""
	return map_view.theme_of(cell).name
