class_name Shoal
extends Node2D
## Os peixes que passam embaixo do gelo: um cardume miúdo e um vulto grande, que às
## vezes sobe do fundo. O piso é a tampa, então eles ficam abaixo de tudo o que anda
## em cima dela e desviam de onde o Giorgino pisa.
##
## Nenhum guarda estado: o lugar de cada um sai do relógio do jogo, numa volta que
## não sai do piso livre da sala.

## Direções que cada folha tem.
const TURNS := 16
## Um peixe miúdo para cada tanto de casas de piso, e o mínimo e o máximo deles.
const CELLS_EACH := 16
const COUNT := Vector2i(4, 9)
## Ticks de uma volta inteira em cada eixo, do cardume e do vulto.
const SMALL_LAPS := Vector2(1130.0, 830.0)
const BIG_LAPS := Vector2(2300.0, 1510.0)
## O atraso de um peixe para o da frente, em ticks, e o quanto ele nada ao lado.
const LAG := 11.0
const ASIDE := Vector2(15.0, 11.0)
## Folga até a parede, em pixels do mundo.
const SMALL_MARGIN := 18.0
const BIG_MARGIN := 40.0
## De tantos em tantos ticks o vulto sobe, a parte desse tempo em que se vê e quantas
## vezes mais depressa do que ele nada ele aparece e some.
const RISE_LAP := 2700.0
const SHOWN := 0.45
const RISE_SPEED := 12.0
## Até onde o passo do Giorgino afasta os peixes, em pixels, e quanto do caminho.
const SCARE := 62.0
const DODGE := 0.7
## Ticks entre os dois pontos que dizem para onde um peixe vai.
const AHEAD := 4.0

var _small: SpriteSheet = load("res://art/fish_small.res")
var _big: SpriteSheet = load("res://art/fish_big.res")
## O piso livre em cima deles, em pixels do mundo.
var _water := Rect2()
## O adiantamento desta sala, em ticks, para duas não nadarem iguais.
var _lead := 0.0
var _count := 0


static func under(floor_cells: Rect2i) -> Shoal:
	var shoal := Shoal.new()
	shoal._water = ChapterMap.pixels_of(floor_cells)
	shoal._lead = 70.0 * RoomDecor.chance(floor_cells.position, 0)
	shoal._count = clampi(floor_cells.get_area() / CELLS_EACH, COUNT.x, COUNT.y)
	return shoal


func _physics_process(_delta: float) -> void:
	queue_redraw()


func _draw() -> void:
	var player := Player.find(get_tree())
	var danger := player.global_position if player else Vector2.INF
	var risen := _risen()
	if risen > 0.0:
		_swim(_big, 0, BIG_LAPS, BIG_MARGIN, danger, risen)
	for i: int in _count:
		_swim(_small, i, SMALL_LAPS, SMALL_MARGIN, danger, 1.0)


## O quanto o vulto está perto da tampa, de 0 a 1.
func _risen() -> float:
	var turn := fposmod((Clock.tick + _lead) / RISE_LAP, 1.0)
	return clampf(minf(turn, SHOWN - turn) * RISE_SPEED, 0.0, 1.0)


func _swim(
	sheet: SpriteSheet, order: int, laps: Vector2, margin: float, danger: Vector2, depth: float
) -> void:
	var tick := Clock.tick + _lead - order * LAG
	var at := _spot(tick, order, laps, margin, danger)
	var heading := at - _spot(tick - AHEAD, order, laps, margin, danger)
	# As direções vêm em seguida na folha, com o mesmo tanto de quadros.
	var turn := posmod(roundi(heading.angle() / TAU * TURNS), TURNS)
	var beat := sheet.frame(&"swim_0", Clock.tick + order * 9)
	var index := beat + turn * sheet.length(&"swim_0")
	sheet.draw(self, index, ArtTexture.pixel(at), false, Color(Color.WHITE, depth))


## Onde um peixe está num tick, já desviado do Giorgino e sem sair do piso.
func _spot(tick: float, order: int, laps: Vector2, margin: float, danger: Vector2) -> Vector2:
	var water := _water.grow(-margin)
	var lap := Vector2(sin(tick / laps.x * TAU), sin(tick / laps.y * TAU + 1.3))
	var aside := Vector2(sin(order * 2.4), cos(order * 1.7)) * ASIDE * minf(order, 1.0)
	var at := water.get_center() + water.size / 2.0 * lap + aside
	var away := at - danger
	if away.length() < SCARE:
		at += away.normalized() * (SCARE - away.length()) * DODGE
	return at.clamp(water.position, water.end)
