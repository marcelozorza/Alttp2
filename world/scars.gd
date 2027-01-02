class_name Scars
extends Node2D
## As marcas que os golpes deixam no chão da dungeon por alguns segundos: a fuligem de
## uma explosão, com as brasas que esfriam nela, e a rachadura da pancada de um chefe ou
## do que cai do teto. É só desenho.
##
## Um nó só, logo acima do chão, como as pegadas. A folha traz as marcas em branco, e cada
## camada sai num tom do piso da sala. A marca passa de casa em casa a partir do meio dela,
## e a parede, o buraco e o degrau a cortam.

const GROUP := &"scars"
const SHEET := preload("res://art/floor_scar.res")
## Ticks que uma marca dura e os do fim em que ela some, em tantos degraus.
const LIFE := 300
const FADING := 100
const STEPS := 5
## De quantos em quantos ticks o desenho muda, no máximo.
const PACE := 2
## A marca que nasce a menos destes pixels de outra igual toma o lugar dela. Uma fuligem em
## cima da outra escureceria até parecer um buraco.
const CLOSE := 26.0
## Quantos desenhos há da fuligem comum e da rachadura, que se revezam.
const LOOKS := 2
## Tons do piso (DungeonTheme.colors): o da fuligem e da fenda, e o da beirada da fenda, que
## pega a luz.
const DARK := 0
const LIT := 5
## Grupos de brasas, os ticks que o primeiro passa em cada cor e quantos a mais cada um dos
## outros leva.
const COALS := 3
const COOLING := 11
const SLOWER := 5
const FIRE: Array[Color] = [
	Color("#fff5b4"),
	Color("#ffcf52"),
	Color("#ff942a"),
	Color("#e5571d"),
	Color("#a92c22"),
	Color("#611a2b"),
]
const RED_FIRE: Array[Color] = [
	Color("#ffae86"),
	Color("#ffae86"),
	Color("#f27057"),
	Color("#d43d40"),
	Color("#9e2439"),
	Color("#651633"),
]

## De quem é o chão.
var map_view: MapView

var _scars: Array[Scar] = []
var _made := 0


## Uma marca: o tipo, o meio dela, as camadas e as casas por onde passa, a partir do meio.
class Scar:
	var kind: StringName
	var at: Vector2
	var coats: Array[Coat]
	var places: Array[Rect2]
	var tick := Clock.tick


## Uma camada: a sequência da folha, as cores por que ela passa e os ticks de cada uma.
class Coat:
	var clip: StringName
	var colors: Array[Color]
	var ticks: int

	func _init(in_clip: StringName, in_colors: Array[Color], in_ticks := LIFE) -> void:
		clip = in_clip
		colors = in_colors
		ticks = in_ticks

	## A cor dela numa idade da marca. Depois da última, a camada some.
	func color_at(age: int) -> Color:
		var step := age / ticks
		return colors[step] if step < colors.size() else Color.TRANSPARENT


## A fuligem de uma explosão, com as brasas da cor do fogo dela.
static func burn(near: Node, at: Vector2, kind: Hit.Kind) -> void:
	var scars := near.get_tree().get_first_node_in_group(GROUP) as Scars
	if scars:
		scars._burn(ArtTexture.pixel(at), kind)


## A rachadura de uma pancada no chão. A de chefe é a grande.
static func crack(near: Node, at: Vector2, small := false) -> void:
	var scars := near.get_tree().get_first_node_in_group(GROUP) as Scars
	if scars:
		scars._crack(ArtTexture.pixel(at), "small_" if small else "")


func _ready() -> void:
	add_to_group(GROUP)


func _burn(at: Vector2, kind: Hit.Kind) -> void:
	var wide := "wide_" if kind == Hit.Kind.HEAVY_BLAST else ""
	var fire := RED_FIRE if kind == Hit.Kind.STRONG_BLAST else FIRE
	var coats: Array[Coat] = [_stain("soot_%s%d" % [wide, _next_look()], at, DARK)]
	for group: int in COALS:
		coats.append(Coat.new("coals_%s%d" % [wide, group], fire, COOLING + SLOWER * group))
	_leave(&"soot", at, coats)


func _crack(at: Vector2, size: String) -> void:
	var look := size + str(_next_look())
	var coats: Array[Coat] = [_stain("cleft_" + look, at, DARK), _stain("lip_" + look, at, LIT)]
	_leave("crack_" + size, at, coats)


func _next_look() -> int:
	_made += 1
	return _made % LOOKS


## Uma camada que fica num tom só, o do piso em at.
func _stain(clip: StringName, at: Vector2, tone: int) -> Coat:
	return Coat.new(clip, [map_view.theme_of(ChapterMap.cell_of(at)).colors[tone]])


func _leave(kind: StringName, at: Vector2, coats: Array[Coat]) -> void:
	_scars = _scars.filter(
		func(old: Scar) -> bool: return old.kind != kind or old.at.distance_to(at) > CLOSE
	)
	var scar := Scar.new()
	scar.kind = kind
	scar.at = at
	scar.coats = coats
	scar.places = _places_under(SHEET.clip_bounds(coats[0].clip), at)
	_scars.append(scar)
	queue_redraw()


## As casas de chão por onde passa um desenho com o meio em at: as ligadas à do meio, na
## mesma altura dela.
func _places_under(drawing: Rect2, at: Vector2) -> Array[Rect2]:
	var map := map_view.map
	var middle := ChapterMap.cell_of(at)
	var first := ChapterMap.cell_of(at + drawing.position)
	var area := Rect2i(first, ChapterMap.cell_of(at + drawing.end) - first + Vector2i.ONE)
	var level := map.height_level(middle)
	var takes := func(cell: Vector2i) -> bool:
		var flat := map.is_firm(cell) and not map.is_ledge(cell)
		return flat and area.has_point(cell) and map.height_level(cell) == level
	var places: Array[Rect2] = []
	if takes.call(middle):
		for cell: Vector2i in ChapterMap.spread(middle, takes):
			var place := ChapterMap.pixels_of(Rect2i(cell, Vector2i.ONE))
			places.append(Rect2(place.position - at, place.size))
	return places


func _physics_process(_delta: float) -> void:
	if _scars and Clock.tick % PACE == 0:
		_scars = _scars.filter(func(scar: Scar) -> bool: return Clock.tick - scar.tick < LIFE)
		queue_redraw()


func _draw() -> void:
	for scar: Scar in _scars:
		draw_set_transform(scar.at)
		var age := Clock.tick - scar.tick
		var left := ceilf(minf(float(LIFE - age) / FADING, 1.0) * STEPS) / STEPS
		for coat: Coat in scar.coats:
			var color := coat.color_at(age)
			if color.a > 0.0:
				_paint(SHEET.frame(coat.clip, age), scar, Color(color, left))


## Um quadro da folha, só nas casas por onde a marca passa e que não caíram depois dela.
func _paint(frame: int, scar: Scar, color: Color) -> void:
	for place: Rect2 in scar.places:
		var cell := ChapterMap.cell_of(scar.at + place.get_center())
		if not map_view.map.fallen.has(cell):
			SHEET.draw_part(self, frame, place, color)
