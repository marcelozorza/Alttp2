class_name PitRailing
extends StaticBody2D
## O gradil na beira de um buraco: a casa "‡" do mapa, um buraco com lanças de cada lado em que
## encosta no chão. Ninguém passa por ele, nem no pulo mais alto nem voando, e a bola de fogo
## bate nele. O guizo que está atrás dele não sente a espada nem a explosão (shields). Só dois
## vão por cima: o frisbee, porque sobe, e o Giorgino puxado pela guia (items/leash.gd) até um
## gancho mais alto que as lanças.
##
## Guarda a janela de um guizo que só o frisbee alcança. Até 2026-12-26 quem fazia isso eram duas
## piras acesas, e Marcelo as tirou, porque pira promete outra coisa: "a gente bota uma grade
## dessas de lança aí, só para impedir". Com o gradil na beira do buraco, o Giorgino entra no vão,
## vê o guizo de perto e entende que não o alcança.
##
## As lanças são as mesmas do alto das paredes (world/railing.gd), que já dizem que ali não se
## pula. Cada uma se põe entre os personagens pelo pé dela.

const GROUP := &"pit_railings"
## Quanto o pé das lanças entra no chão, em pixels, para elas não nascerem dentro do buraco.
const LIP := 2.0
const HALF := ChapterMap.TILE / 2.0

var _sheet: Texture2D


## As lanças de uma linha: o x de cada uma, a partir do meio da casa.
class Row:
	extends Node2D

	var sheet: Texture2D
	var spots: Array[float] = []
	var links := 0

	func _draw() -> void:
		var from := Rect2(Vector2(Railing.SIZE.x * links, 0.0), Railing.SIZE)
		for x: float in spots:
			var corner := Vector2(x - Railing.SIZE.x / 2.0, -Railing.SIZE.y)
			draw_texture_rect_region(sheet, Rect2(corner, Railing.SIZE), from)


## O gradil de uma casa do mapa, com as lanças do tema da sala.
static func at(map: ChapterMap, cell: Vector2i, sheet: Texture2D) -> PitRailing:
	var railing := PitRailing.new()
	railing._sheet = sheet
	railing.position = ChapterMap.center_of(cell)
	for side: Vector2i in ChapterMap.STEPS:
		if map.is_firm(cell + side):
			railing._line(side)
	return railing


## Se target é um guizo com um gradil entre ele e o ponto de onde sai o golpe.
static func shields(target: Object, from: Vector2) -> bool:
	if not (target is JingleBell or target is DoorBell):
		return false
	var bell := target as Node2D
	return bell.get_tree().get_nodes_in_group(GROUP).any(
		func(railing: PitRailing) -> bool:
			var middle := railing.global_position
			var nearest := Geometry2D.get_closest_point_to_segment(
				middle, from, bell.global_position
			)
			return nearest.distance_to(middle) < HALF
	)


func _init() -> void:
	collision_layer = Layers.SCENERY
	collision_mask = 0
	y_sort_enabled = true
	add_to_group(GROUP)
	add_child(BoxShape.make(Vector2.ONE * ChapterMap.TILE))


## Uma fileira na beira de um lado: deitada, com as travessas até o fim da casa, ou de lado, com
## uma lança atrás da outra, como nas paredes.
func _line(side: Vector2i) -> void:
	var spots: Array[float] = []
	for i: int in Railing.SPOTS:
		spots.append((i + 0.5) * Railing.PITCH - HALF)
	if side.x == 0:
		_plant(spots, side.y * (HALF + LIP), Railing.WEST + Railing.EAST)
		return
	for y: float in spots:
		_plant([side.x * (HALF + LIP)] as Array[float], y, 0)


func _plant(spots: Array[float], y: float, links: int) -> void:
	var row := Row.new()
	row.sheet = _sheet
	row.spots = spots
	row.links = links
	row.position.y = y
	add_child(row)
