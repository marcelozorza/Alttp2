class_name Shoal
extends Node2D
## Peixes que nadam juntos, vistos de cima: os vultos embaixo do gelo, as carpas do
## lago e o cardume do rio. Eles ficam abaixo de tudo o que anda no chão e desviam de
## onde o Giorgino pisa.
##
## Nenhum guarda estado: o lugar de cada um sai do relógio do jogo, numa volta que não
## sai da elipse de água deles. Fora da tela, ninguém é redesenhado.

## Cada grupo: as folhas dele, uma para cada peixe em ordem, os ticks de uma volta
## inteira em cada eixo, o atraso de um para o da frente, em ticks, o quanto cada um
## nada ao lado e a folga até a margem, em pixels do mundo.
const WAYS := {
	"small": [["small"], Vector2(1130.0, 830.0), 11.0, Vector2(15.0, 11.0), 18.0],
	"big": [["big"], Vector2(2300.0, 1510.0), 0.0, Vector2.ZERO, 40.0],
	"koi":
	[["koi_fire", "koi_snow", "koi_gold"], Vector2(2600.0, 1870.0), 370.0, Vector2(9.0, 7.0), 14.0],
	"silver": [["silver"], Vector2(2900.0, 1130.0), 14.0, Vector2(20.0, 13.0), 10.0],
}
## Direções que cada folha tem.
const TURNS := 16
## O que vive no fundo e só às vezes sobe: de tantos em tantos ticks, a parte desse
## tempo em que se vê e quantas vezes mais depressa do que ele nada ele aparece e some.
const DEEP := "big"
const RISE_LAP := 2700.0
const SHOWN := 0.45
const RISE_SPEED := 12.0
## Até onde o passo do Giorgino afasta os peixes, em pixels, e quanto do caminho.
const SCARE := 62.0
const DODGE := 0.7
## Ticks entre os dois pontos que dizem para onde um peixe vai.
const AHEAD := 4.0

var _sheets: Array[SpriteSheet] = []
var _laps := Vector2.ONE
var _lag := 0.0
var _aside := Vector2.ZERO
var _count := 0
var _is_deep := false
## O adiantamento deste grupo, em ticks, para dois não nadarem iguais.
var _lead := 0.0
## Leva o círculo de raio 1 à água deles, já sem a folga da margem, e a volta.
var _water := Transform2D.IDENTITY
var _to_circle := Transform2D.IDENTITY


## Um grupo que nada na elipse a que water leva o círculo de raio 1.
static func of(kind: String, water: Transform2D, count: int) -> Shoal:
	var shoal := Shoal.new()
	var way: Array = WAYS[kind]
	for fish: String in way[0]:
		shoal._sheets.append(load("res://art/fish_%s.res" % fish))
	shoal._laps = way[1]
	shoal._lag = way[2]
	shoal._aside = way[3]
	shoal._count = count
	shoal._is_deep = kind == DEEP
	shoal._lead = 70.0 * RoomDecor.chance(ChapterMap.cell_of(water.origin), 0)
	var size := water.get_scale() - Vector2.ONE * (way[4] as float)
	shoal._water = Transform2D(water.get_rotation(), size, 0.0, water.origin)
	shoal._to_circle = shoal._water.affine_inverse()
	return shoal


func _physics_process(_delta: float) -> void:
	if Stage.view_of(self).intersects(_water * Rect2(-Vector2.ONE, 2.0 * Vector2.ONE)):
		queue_redraw()


func _draw() -> void:
	var depth := _risen() if _is_deep else 1.0
	if depth <= 0.0:
		return
	var player := Player.find(get_tree())
	var danger := player.global_position if player else Vector2.INF
	for i: int in _count:
		_swim(i, danger, depth)


## O quanto quem vive no fundo está perto de cima, de 0 a 1.
func _risen() -> float:
	var turn := fposmod((Clock.tick + _lead) / RISE_LAP, 1.0)
	return clampf(minf(turn, SHOWN - turn) * RISE_SPEED, 0.0, 1.0)


func _swim(order: int, danger: Vector2, depth: float) -> void:
	var sheet := _sheets[order % _sheets.size()]
	var tick := Clock.tick + _lead - order * _lag
	var at := _spot(tick, order, danger)
	var heading := at - _spot(tick - AHEAD, order, danger)
	# As direções vêm em seguida na folha, com o mesmo tanto de quadros.
	var turn := posmod(roundi(heading.angle() / TAU * TURNS), TURNS)
	var beat := sheet.frame(&"swim_0", Clock.tick + order * 9)
	var index := beat + turn * sheet.length(&"swim_0")
	sheet.draw(self, index, ArtTexture.pixel(at), false, Color(Color.WHITE, depth))


## Onde um peixe está num tick, já desviado do Giorgino e sem sair da água.
func _spot(tick: float, order: int, danger: Vector2) -> Vector2:
	var lap := Vector2(sin(tick / _laps.x * TAU), sin(tick / _laps.y * TAU + 1.3))
	# Do quadrado que as duas voltas cobrem para o círculo.
	var turn := lap * Vector2(sqrt(1.0 - lap.y * lap.y / 2.0), sqrt(1.0 - lap.x * lap.x / 2.0))
	var aside := Vector2(sin(order * 2.4), cos(order * 1.7)) * _aside * minf(order, 1.0)
	var at := _water * turn + aside
	var away := at - danger
	if away.length() < SCARE:
		at += away.normalized() * (SCARE - away.length()) * DODGE
	return _water * (_to_circle * at).limit_length()
