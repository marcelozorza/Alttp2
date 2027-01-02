class_name Perch
extends StaticBody2D
## Pilar largo com chão em cima: as casas "Π" do mapa, na sala do gorila (enemies/gorilla.gd),
## desde 2026-12-27.
##
## O alto dele é o de um degrau duplo, e só o pulo da mola forte chega lá. O degrau só se sobe
## pelo sul. O pilar, solto no meio da sala, se sobe e se desce por qualquer lado, porque quem foge
## do tapa do gorila corre para a beira mais perto. A travessia fica a cargo do personagem
## (player/leap.gd): o pilar só informa onde é o chão de cima e onde fica a beira.
##
## As casas do mapa são as que ele ocupa na tela: o chão de cima e, embaixo dele, a face, vista de
## frente. Em volta do chão de cima corre uma borda baixa, que segura quem anda sem querer sair.

const GROUP := &"perches"
## Os dois desenhos, para quatro pilares numa sala não serem todos iguais.
const LOOKS: Array[Texture2D] = [preload("res://art/perch.res"), preload("res://art/perch_b.res")]
## Altura do chão de cima, em pixels, que é a da face.
const STEP := 64.0
## Largura da borda em volta do chão de cima.
const RIM := 4.0
## Folga entre os pés e a borda, ou a face, de quem acaba de passar por ela.
const CLEAR := 2.0
## Altura de que se cai para o norte: o chão de baixo daquele lado fica atrás do pilar.
const BACK_STEP := 24.0

## Tamanho em pixels, com a face.
@export var size := Vector2(160.0, 192.0)
## Qual dos LOOKS ele usa.
@export_range(0, 1, 1) var look := 0


## O pilar em cima do qual node está, ou null.
static func under(node: Node2D) -> Perch:
	for perch: Perch in all(node):
		if perch.floor_area().has_point(node.global_position):
			return perch
	return null


static func all(node: Node) -> Array[Perch]:
	var found: Array[Perch] = []
	found.assign(node.get_tree().get_nodes_in_group(GROUP))
	return found


func _init() -> void:
	collision_layer = Layers.SCENERY
	collision_mask = 0
	add_to_group(GROUP)


func _ready() -> void:
	var top := Vector2(size.x, size.y - STEP)
	add_child(BoxShape.make(Vector2(size.x, STEP), Vector2(size.x / 2.0, size.y - STEP / 2.0)))
	add_child(BoxShape.make(Vector2(size.x, RIM), Vector2(size.x / 2.0, RIM / 2.0)))
	for x: float in [RIM / 2.0, size.x - RIM / 2.0]:
		add_child(BoxShape.make(Vector2(RIM, top.y), Vector2(x, top.y / 2.0)))


## O chão de cima, com a borda, no mundo.
func floor_area() -> Rect2:
	return Rect2(global_position, Vector2(size.x, size.y - STEP))


## Onde param os pés, de metade half, de quem sobe empurrando para push a partir de from.
func way_up(from: Vector2, push: Vector2, half: Vector2) -> Vector2:
	var room := floor_area().grow_individual(-RIM, -RIM, -RIM, 0.0)
	room = room.grow_individual(-half.x, -half.y, -half.x, -half.y).grow(-CLEAR)
	# Dos lados, quem está ao pé dele sobe a altura da face.
	var to := from if push.y != 0.0 else from - Vector2(0.0, STEP)
	return to.clamp(room.position, room.end)


## Onde param os pés de quem desce empurrando para push.
func way_down(from: Vector2, push: Vector2, half: Vector2) -> Vector2:
	var outside := Rect2(global_position, size).grow_individual(half.x, half.y, half.x, half.y)
	outside = outside.grow(CLEAR)
	if push.x != 0.0:
		return Vector2(outside.end.x if push.x > 0.0 else outside.position.x, from.y + STEP)
	return Vector2(from.x, outside.end.y if push.y > 0.0 else outside.position.y)


func _draw() -> void:
	BlockArt.draw_shadow(self, size, 1.5)
	draw_texture_rect(LOOKS[look], Rect2(Vector2.ZERO, size), false)
