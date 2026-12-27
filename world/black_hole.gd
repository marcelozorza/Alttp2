class_name BlackHole
extends Node2D
## O redemoinho de um buraco negro (2026-12-27, Marcelo: "eles têm que ter um vortex
## puxando", "a sensação de que é um buraco negro puxando para baixo"). O redemoinho desce por
## um funil, embaixo do chão, e no piso em volta o ar, o pó e as lascas da laje escorrem para
## ele: o puxão se vê antes de chegar perto. O buraco comum fica parado e mostra o fundo dele
## (PitCanvas).
##
## Um nó por redemoinho, que se deita numa boca comprida. Um fosso vira uma fila deles, e dois
## vizinhos giram ao contrário, como duas engrenagens. É só desenho: quem cai e quem passa por
## cima é com o HoleField. Quem é sugado desce pela mesma espiral (swirl).

const GROUP := &"black_holes"
const SHADER := preload("res://world/black_hole.gdshader")
const STROKES := preload("res://art/black_hole_strokes.res")
const RAMP := preload("res://art/black_hole_ramp.res")
const CHIPS := preload("res://art/black_hole_chips.res")
## Quanto a parede do fundo e as outras bordas tapam da boca, em pixels do mundo.
const BRINKS: Dictionary[Vector2i, float] = {
	Vector2i.UP: 28.0, Vector2i.DOWN: 8.0, Vector2i.LEFT: 12.0, Vector2i.RIGHT: 12.0
}
## Voltas que se dão a cada vez que se chega 2,7 vezes mais perto do meio, o raio do escuro do
## fundo, em partes do da boca, e quanto do passo da câmera o fundo acompanha. Os três são
## também do shader.
const TWIST := 0.55
const CORE := 0.26
const LEAN := 0.16
## A luz que sobe do fundo: o alcance, em raios da boca, a cor e o tremor.
const GLOW_REACH := 2.2
const GLOW := Color(0.62, 0.44, 1.0)
const FLICKER := 0.12
## Casas de piso em volta da boca de onde ela puxa.
const DRAW := 2
## A forma que um redemoinho procura, em comprimento por largura: a boca comprida se reparte em
## tantos quantos chegam mais perto dela, dois a partir de duas vezes e meia.
const STRETCH := 1.7
## Ticks entre um sopro do funil e o seguinte, que entra na metade do anterior.
const DRONE_TICKS := 60

## O meio da boca e os dois raios dela, em pixels do mundo.
var eye := Vector2.ZERO
var radius := Vector2.ONE
## O sentido do giro.
var way := 1.0
## O que ela puxa do piso, que fica por cima dele e embaixo de quem anda.
var pull := Pull.new()

var _mouth := Rect2()
## De onde sai o som dele: o meio da boca.
var _throat := Node2D.new()


## O ar, o pó e as lascas que escorrem do piso para a boca e somem no escuro do meio.
class Pull:
	extends Node2D

	## Ticks do caminho de uma lasca e de um grão de pó, e quanto eles se apressam no fim.
	const CHIP_TICKS := 210
	const DUST_TICKS := 120
	const HASTE := 1.9
	## Quantos ao mesmo tempo, no máximo.
	const CHIPS_AT_ONCE := 9
	const DUST_AT_ONCE := 22
	## A que distância do meio, em raios da boca, a lasca passa a ser a do meio e a menor.
	const SIZES: Dictionary[float, StringName] = {0.45: &"small", 0.85: &"mid", INF: &"big"}
	## Ticks de cada quadro do giro dela no ar.
	const TURN_TICKS := 4
	## Parte do caminho em que ela ainda surge e o que resta de cor nela no fundo.
	const RISE := 0.12
	const DEEP_TINT := Color(0.50, 0.40, 0.80)
	const DUST_LIGHT := Color("ababb9")
	const DUST_DEEP := Color("aa83e2")
	## O ar que o puxão arranca de quem voa por cima: ticks do caminho de um fiapo, de quantos em
	## quantos sai um, de que tamanho é o corpo de onde ele sai e a cor.
	const WISP_TICKS := 44
	const WISP_EVERY := 2
	const BODY := Vector2(26.0, 34.0)
	const WISP_LIGHT := Color("f7f5fb")

	var hole: BlackHole
	var _air := Node2D.new()
	var _strips: Array[Rect2] = []
	## De onde sai cada um: o lugar e a vez, de 0 a 1.
	var _chips: Array[Vector3] = []
	var _dust: Array[Vector3] = []
	## De onde saiu cada fiapo, e em que tick.
	var _wisps: Array[Vector3] = []

	func _init() -> void:
		_air.draw.connect(_draw_air)
		_air.show_behind_parent = true
		add_child(_air)

	func fill(cells: Array[Vector2i], is_open: Callable) -> void:
		_air.material = hole.make_look(true)
		for strip: Rect2i in ChapterMap.runs_of(cells):
			_strips.append(ChapterMap.pixels_of(strip))
		for cell: Vector2i in CellLot.in_turn(cells):
			for salt: int in 2:
				var from := (Vector2(cell) + _lot(cell, salt)) * ChapterMap.TILE
				if not _is_clear(from, is_open):
					continue
				var one := Vector3(from.x, from.y, CellLot.chance(cell, salt + 3) / 100.0)
				if _chips.size() < CHIPS_AT_ONCE and salt == 0:
					_chips.append(one)
				elif _dust.size() < DUST_AT_ONCE:
					_dust.append(one)

	## Solta o ar de um corpo no ar, com o meio dele em middle. Quem voa pede a cada tick.
	func fray(middle: Vector2) -> void:
		if Clock.tick % WISP_EVERY != 0:
			return
		var from := middle + (_lot(Vector2i(Clock.tick, 0), 0) - Vector2(0.5, 0.5)) * BODY
		_wisps.append(Vector3(from.x, from.y, Clock.tick))

	func _process(_delta: float) -> void:
		if visible:
			(_air.material as ShaderMaterial).set_shader_parameter(&"seconds", Clock.tick / 60.0)

	func _physics_process(_delta: float) -> void:
		while _wisps and Clock.tick - _wisps[0].z >= WISP_TICKS:
			_wisps.pop_front()
		queue_redraw()

	## Um ponto de um quadrado de lado 1, sempre o mesmo para a mesma casa e o mesmo salt.
	static func _lot(cell: Vector2i, salt: int) -> Vector2:
		return Vector2(CellLot.chance(cell, salt), CellLot.chance(cell, salt + 7)) / 100.0

	static func _size_at(share: float) -> StringName:
		for far: float in SIZES:
			if share < far:
				return SIZES[far]
		return &"big"

	## Verdadeiro se o caminho inteiro passa por piso ou buraco, sem atravessar uma parede.
	func _is_clear(from: Vector2, is_open: Callable) -> bool:
		for part: int in 10:
			if not is_open.call(ChapterMap.cell_of(hole.swirl(from, pow(part / 10.0, HASTE)))):
				return false
		return true

	func _draw_air() -> void:
		for strip: Rect2 in _strips:
			_air.draw_rect(strip, Color.WHITE)

	func _draw() -> void:
		for grain: Vector3 in _dust:
			var gone := fposmod(Clock.tick / float(DUST_TICKS) + grain.z, 1.0)
			_draw_grain(Vector2(grain.x, grain.y), gone, 3, DUST_LIGHT)
		for wisp: Vector3 in _wisps:
			var gone := (Clock.tick - wisp.z) / WISP_TICKS
			_draw_grain(Vector2(wisp.x, wisp.y), gone, 6, WISP_LIGHT)
		for chip: Vector3 in _chips:
			var gone := fposmod(Clock.tick / float(CHIP_TICKS) + chip.z, 1.0)
			var at := hole.swirl(Vector2(chip.x, chip.y), pow(gone, HASTE))
			var share := hole.share_at(at)
			var tint := Color.WHITE.lerp(DEEP_TINT, clampf(1.0 - share, 0.0, 1.0))
			tint.a = minf(gone / RISE, 1.0)
			var turn := CHIPS.frame(_size_at(share), Clock.tick + int(chip.z * 97.0))
			CHIPS.draw(self, turn, ArtTexture.pixel(at), false, tint)

	## Um grão com o rastro atrás dele, de length pontos, que toma a cor do fundo ao descer.
	func _draw_grain(from: Vector2, gone: float, length: int, light: Color) -> void:
		for lag: int in length:
			var at := hole.swirl(from, pow(maxf(gone - lag * 0.02, 0.0), HASTE))
			var tint := light.lerp(DUST_DEEP, 1.0 - minf(hole.share_at(at), 1.0))
			tint.a = minf(gone / RISE, 1.0) * (0.85 - 0.75 * lag / length)
			var side := ArtTexture.PIXEL * (2 if lag == 0 else 1)
			draw_rect(Rect2(ArtTexture.pixel(at), Vector2.ONE * side), tint)


## Cria os redemoinhos de uma sala, embaixo do chão, e acende a luz de cada um.
static func open(view: MapView, area: Rect2i) -> Array[BlackHole]:
	var holes: Array[BlackHole] = []
	var cells := view.map.find_all(MapLegend.BLACK_HOLE).filter(area.has_point)
	for block: Rect2i in _blocks_of(cells):
		var whole := ChapterMap.pixels_of(block)
		var across := whole.size.x >= whole.size.y
		var count := maxi(roundi(maxf(whole.size.aspect(), 1.0 / whole.size.aspect()) / STRETCH), 1)
		# A boca comprida se reparte no comprimento dela.
		var step := whole.size * (Vector2.RIGHT if across else Vector2.DOWN) / count
		for turn: int in count:
			var hole := BlackHole.new()
			var corner := whole.position + step * turn
			hole._set_mouth(Rect2(corner, whole.size - step * (count - 1)), view.map)
			hole.way = 1.0 if turn % 2 == 0 else -1.0
			hole.material = hole.make_look(false, 0.5 if across and turn % 2 else 0.0)
			view.add_child(hole)
			view.enliven(area, hole)
			var reach := maxf(hole.radius.x, hole.radius.y) * GLOW_REACH
			view.lights.append([hole.eye, reach, GLOW, FLICKER])
			holes.append(hole)
	_share_floor(holes, view, area)
	return holes


## O redemoinho que puxa um ponto, ou nada.
static func under(tree: SceneTree, point: Vector2) -> BlackHole:
	for hole: BlackHole in tree.get_nodes_in_group(GROUP):
		if hole._mouth.has_point(point):
			return hole
	return null


## Reparte as casas em retângulos, do maior ao menor.
static func _blocks_of(cells: Array[Vector2i]) -> Array[Rect2i]:
	var free: Dictionary[Vector2i, bool] = {}
	for cell: Vector2i in cells:
		free[cell] = true
	var blocks: Array[Rect2i] = []
	while free:
		var best := Rect2i()
		for cell: Vector2i in free:
			var block := _largest_from(cell, free)
			if block.get_area() > best.get_area():
				best = block
		blocks.append(best)
		for cell: Vector2i in ChapterMap.cells_in(best):
			free.erase(cell)
	return blocks


static func _largest_from(corner: Vector2i, free: Dictionary[Vector2i, bool]) -> Rect2i:
	var best := Rect2i(corner, Vector2i.ONE)
	var width := 64
	var height := 0
	while free.has(corner + Vector2i(0, height)) and width > 0:
		var reach := 0
		while reach < width and free.has(corner + Vector2i(reach, height)):
			reach += 1
		width = reach
		height += 1
		if width * height > best.get_area():
			best = Rect2i(corner, Vector2i(width, height))
	return best


## Cada casa de piso em volta é puxada pelo redemoinho mais perto dela.
static func _share_floor(holes: Array[BlackHole], view: MapView, area: Rect2i) -> void:
	var shares: Dictionary[BlackHole, Array] = {}
	for cell: Vector2i in ChapterMap.cells_in(area):
		if not view.map.is_firm(cell):
			continue
		var middle := ChapterMap.center_of(cell)
		var nearest: BlackHole = null
		for hole: BlackHole in holes:
			if not hole._mouth.grow(DRAW * ChapterMap.TILE).has_point(middle):
				continue
			if not nearest or hole.share_at(middle) < nearest.share_at(middle):
				nearest = hole
		if nearest:
			shares.get_or_add(nearest, []).append(cell)
	var is_open := func(cell: Vector2i) -> bool:
		return view.map.is_firm(cell) or view.map.is_pit(cell)
	for hole: BlackHole in shares:
		var cells: Array[Vector2i] = []
		cells.assign(shares[hole])
		hole.pull.fill(cells, is_open)


func _init() -> void:
	add_to_group(GROUP)
	add_child(_throat)
	pull.hole = self


func _process(_delta: float) -> void:
	if visible:
		(material as ShaderMaterial).set_shader_parameter(&"seconds", Clock.tick / 60.0)


func _physics_process(_delta: float) -> void:
	if Clock.tick % DRONE_TICKS == 0:
		Sfx.play(&"void_pull", _throat)


func _draw() -> void:
	draw_rect(_mouth, Color.WHITE)


## O material do redemoinho ou, com over_floor, o do ar que ele puxa. phase é a volta em que as
## pinceladas começam: a que emenda dois vizinhos lado a lado é meia volta.
func make_look(over_floor: bool, phase := 0.0) -> ShaderMaterial:
	var look := ShaderMaterial.new()
	look.shader = SHADER
	look.set_shader_parameter(&"strokes", STROKES)
	look.set_shader_parameter(&"ramp", RAMP)
	look.set_shader_parameter(&"eye", eye)
	look.set_shader_parameter(&"radius", radius)
	look.set_shader_parameter(&"way", Vector2(way, phase))
	look.set_shader_parameter(&"over_floor", over_floor)
	return look


## A que distância do meio está um ponto, em raios da boca.
func share_at(point: Vector2) -> float:
	return ((point - eye) / radius).length()


## Onde está, na fração gone do caminho, o que a boca puxou de from: na espiral que as
## pinceladas fazem, até a beira do escuro ou mais fundo (last, em raios da boca).
func swirl(from: Vector2, gone: float, last := CORE) -> Vector2:
	var out := (from - eye) / radius
	var start := log(maxf(out.length(), last))
	var deep := lerpf(start, log(last), gone)
	var turned := way * TWIST * TAU * (start - deep)
	var share := exp(deep)
	var lean := (Stage.view_of(self).get_center() - eye) * LEAN * maxf(1.0 - share, 0.0)
	return eye + out.normalized().rotated(turned) * radius * share + lean


func _set_mouth(mouth: Rect2, map: ChapterMap) -> void:
	_mouth = mouth
	var opening := mouth
	for side: Vector2i in BRINKS:
		var beyond := mouth.get_center() + (mouth.size / 2.0 + Vector2.ONE * 8.0) * Vector2(side)
		if map.is_pit(ChapterMap.cell_of(beyond)):
			continue
		opening = opening.grow_side(_side_of(side), -BRINKS[side])
	eye = ArtTexture.snap(opening.get_center())
	_throat.position = eye
	radius = opening.size / 2.0


static func _side_of(side: Vector2i) -> Side:
	if side.x != 0:
		return SIDE_LEFT if side.x < 0 else SIDE_RIGHT
	return SIDE_TOP if side.y < 0 else SIDE_BOTTOM
