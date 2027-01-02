class_name PitFall
extends Node2D
## Queda num buraco: o desenho de quem cai vai para o meio da casa, encolhe em
## degraus e toma a cor do fundo, até sumir. É só desenho: o inimigo e a bomba já
## saíram do jogo quando ela começa. O Giorgino usa as mesmas contas no desenho
## dele (player/player_art.gd). Num buraco negro (world/black_hole.gd), ele é arrastado na
## espiral, cada vez mais depressa, até o escuro do meio.

const TICKS := 24
const SUCKED_TICKS := 60
const HASTE := 1.8
## Até onde vai quem é sugado, em raios da boca, e em quantos ticks quem estava no ar é
## arrancado dele.
const DEEPEST := 0.05
const SNATCH_TICKS := 18
## Tamanhos por que o desenho passa até sumir.
const STEPS := 8
## Quanto ele desce na tela até o fim, em pixels.
const SINK := 14.0

var _body := Sprite2D.new()
var _middle := 0.0
var _depth := Color.BLACK
var _born_tick := 0
var _from := Vector2.ZERO
var _vortex: BlackHole


## Deixa cair o quadro de uma folha no lugar de near, que está saindo do jogo.
## origin é a origem do desenho a partir dele: a casa do buraco é a de near, e o
## desenho pode começar um pouco acima, já fora dela.
static func drop(
	near: Node2D, sheet: SpriteSheet, frame: int, flipped := false, origin := Vector2.ZERO
) -> void:
	var fall := PitFall.new()
	fall._middle = origin.y + sheet.bounds(frame, flipped).get_center().y
	sheet.apply(fall._body, frame, flipped)
	fall._body.position = origin
	FloorEffects.of(near).add_child(fall)
	fall._from = near.global_position
	fall._vortex = BlackHole.under(near.get_tree(), near.global_position)
	fall._depth = depth_under(near)
	fall._place(0.0)


func _ready() -> void:
	_born_tick = Clock.tick
	_body.material = Lighting.BODY
	add_child(_body)


func _physics_process(_delta: float) -> void:
	var fallen := progress(Clock.tick - _born_tick, _vortex)
	if fallen >= 1.0:
		queue_free()
	else:
		_place(fallen)


func _place(fallen: float) -> void:
	global_position = _from + shift(_from, fallen, _middle, _vortex)
	scale = Vector2.ONE * size_at(fallen)
	_body.set_instance_shader_parameter(&"flash", shade(_depth, fallen))


## Os ticks da queda, com o buraco negro em que ela é, se for num.
static func ticks_in(vortex: BlackHole) -> int:
	return SUCKED_TICKS if vortex else TICKS


## Quanto da queda já passou, de 0 a 1, depois destes ticks.
static func progress(ticks: int, vortex: BlackHole) -> float:
	var gone := clampf(float(ticks) / ticks_in(vortex), 0.0, 1.0)
	return pow(gone, HASTE) if vortex else gone


## Quanto da altura do pulo ou do voo ainda resta a quem um buraco negro pegou no ar.
static func height_left(ticks: int) -> float:
	return 1.0 - smoothstep(0.0, SNATCH_TICKS, ticks)


## Tamanho do desenho na fração fallen da queda.
static func size_at(fallen: float) -> float:
	return 1.0 - floorf(clampf(fallen, 0.0, 1.0) * STEPS) / STEPS


## Desvio do desenho de quem caiu em from. O meio do corpo, na altura middle,
## fica no lugar enquanto ele encolhe, e o conjunto vai para o meio da casa e
## desce. Num buraco negro, ele vai na espiral até o meio dela.
static func shift(from: Vector2, fallen: float, middle: float, vortex: BlackHole = null) -> Vector2:
	if vortex:
		return ArtTexture.pixel(vortex.swirl(from, fallen, DEEPEST) - from)
	var tile := ChapterMap.center_of(ChapterMap.cell_of(from))
	var aside := (tile - from) * minf(fallen * 2.0, 1.0)
	return ArtTexture.pixel(aside + Vector2(0.0, middle * (1.0 - size_at(fallen)) + SINK * fallen))


## Cor do fundo em que near cai: o escuro, o céu embaixo da torre suspensa ou a água.
static func depth_under(near: Node2D) -> Color:
	var chapter := Chapter.find(near.get_tree())
	if chapter and chapter.map.flooded.has(ChapterMap.cell_of(near.global_position)):
		return IceCracks.WATER
	return Chapter.theme_under(near, near.global_position).depth


## Quanto do fundo já cobre o desenho.
static func shade(depth: Color, fallen: float) -> Color:
	return Color(depth, 0.9 * fallen)
