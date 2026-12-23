class_name Air
extends Node2D
## O que anda no ar: neve, poeira, brasas, vaga-lumes, penas, folhas. É só
## desenho, de poucos pixels, para o lugar parecer vivo sem disputar a atenção
## com quem ataca.
##
## Nenhum grão guarda estado. O lugar dele sai do número dele e do relógio do
## jogo, num campo pouco maior que a tela e preso ao mundo: o que sai por um
## lado volta pelo outro, fora da vista. Cada grão obedece ao lugar da casa em
## que está. Numa dungeon é o tema dela, e duas salas de temas diferentes não se
## misturam quando a câmera passa de uma para a outra. No mundo é o terreno, e o
## ar de um entra aos poucos no do vizinho.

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
## O que voa baixo faz sombra no chão: a largura dela e a altura do voo.
const LOW := {&"butterfly_gold": 7.0, &"butterfly_blue": 7.0, &"butterfly_white": 7.0}
const LOW_HEIGHT := 13.0
## Folga do campo em volta da tela, em pixels do mundo.
const MARGIN := 40.0
## Ticks de um balanço inteiro e o quanto ele se alonga por pixel de balanço,
## para o que vai mais longe não correr.
const BEAT := 190.0
const BEAT_PER_PIXEL := 16.0
## Passos que espalham os grãos por igual, sem grade à vista (sequência R2).
const SPREAD := Vector2(0.7548776662, 0.5698402910)
## Ticks entre um desenho e o seguinte, e a folga em volta da tela para o que a
## câmera anda nesse meio tempo, em pixels do mundo.
const REDRAW := 2
const LEAD := 12.0
## Largura da faixa em que o ar de dois terrenos do mundo se mistura, em pixels,
## e quantas vezes o de um terreno é mais cheio que o de uma sala.
const BLEND := 72.0
const DENSER := 3.5

## O mapa da dungeon, com o tema de cada casa. No mundo não há.
var map_view: MapView

var _glow := Node2D.new()
## A parte do mundo que está na tela e os lugares que chegam a ela, medidos a
## cada desenho.
var _shown := Rect2()
var _places: Array = ["world"]
## O lugar de cada casa já consultada, vazio dentro da pedra.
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
		_shown = Rect2(get_canvas_transform().affine_inverse().origin, Stage.SCREEN)
		if map_view:
			_places = _themes()
		queue_redraw()
		_glow.queue_redraw()


func _draw() -> void:
	_paint(self, false)


## O campo segue a tela. No mundo, cada terreno à vista tem também o dele, que
## fica parado.
func _paint(canvas: CanvasItem, glowing: bool) -> void:
	var field := _shown.grow(MARGIN)
	for place: String in _places:
		_paint_place(canvas, place, field, 1.0, glowing)
	if map_view:
		return
	for land: Array in WorldLayout.WEATHER:
		var ground: Rect2 = land[1].grow(BLEND / 2.0)
		if _shown.intersects(ground):
			var share := DENSER * ground.get_area() / field.get_area()
			_paint_place(canvas, land[0], ground, share, glowing)


## Os temas nos quatro cantos da tela.
func _themes() -> Array:
	var found := {}
	for step: Vector2 in [Vector2.ZERO, Vector2.RIGHT, Vector2.DOWN, Vector2.ONE]:
		var corner := _shown.position + _shown.size * step
		found[map_view.theme_of(ChapterMap.cell_of(corner)).name] = true
	return found.keys()


## Pinta os grãos de um lugar. share é quantos há, a partir dos de uma tela.
func _paint_place(
	canvas: CanvasItem, place: String, field: Rect2, share: float, glowing: bool
) -> void:
	for index: int in PLACES[place].size():
		if GLOWING.has(PLACES[place][index][0]) == glowing:
			_paint_kind(canvas, place, index, field, share)


func _paint_kind(canvas: CanvasItem, place: String, index: int, field: Rect2, share: float) -> void:
	var kind: Array = PLACES[place][index]
	var clip: StringName = kind[0]
	var count := ceili(kind[1] * share)
	var life: int = kind[2]
	var drift: Vector2 = kind[3]
	var sway: Vector2 = kind[4]
	var lasts := SHEET.duration(clip)
	# Onde um grão tem de estar para aparecer na tela.
	var painted := SHEET.clip_bounds(clip)
	var reach := Rect2(_shown.position - painted.end, _shown.size + painted.size).grow(LEAD)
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
		if not reach.has_point(at):
			continue
		# No mundo cada grão vai um pouco além da divisa, ou para antes dela.
		var lean := Vector2.ZERO
		if not map_view:
			lean = ((SPREAD * i).posmod(1.0) - Vector2.ONE / 2.0) * BLEND
		if not _shows(place, clip, at + lean):
			continue
		if LOW.has(clip):
			GroundShadow.draw(canvas, ArtTexture.pixel(at + Vector2(0.0, LOW_HEIGHT)), LOW[clip])
		SHEET.draw(canvas, SHEET.frame(clip, age), ArtTexture.pixel(at))


func _shows(place: String, clip: StringName, at: Vector2) -> bool:
	var cell := ChapterMap.cell_of(at)
	if not _air.has(cell):
		_air[cell] = _place_of_room(cell) if map_view else _place_of_land(cell)
	return _air[cell] == place and (not OVER_PIT.has(clip) or map_view.map.is_pit(cell))


## Dentro da pedra não há ar. A face da parede fica atrás dele.
func _place_of_room(cell: Vector2i) -> String:
	if map_view.map.is_wall(cell) and not map_view.map.is_face(cell):
		return ""
	return map_view.theme_of(cell).name


func _place_of_land(cell: Vector2i) -> String:
	for land: Array in WorldLayout.WEATHER:
		var area: Rect2 = land[1]
		var apart := (ChapterMap.center_of(cell) - area.get_center()) / area.size
		if apart.length() < 0.5:
			return land[0]
	return "world"
