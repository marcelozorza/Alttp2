class_name HoleField
extends Node2D
## Buracos no chão: as casas "," de um capítulo (pedido de Marcelo em
## 2026-12-04, junto das orelhas de voo: "a gente vai abrir mais buracos no
## chão, como um perigo também").
##
## O buraco não tem colisão para o personagem nem para os inimigos comuns. O
## Giorgino cai quando o centro dos pés fica sobre um buraco e ele não está
## flutuando (Player.is_floating: pulo, orelhas de voo ou puxão da guia).
## Caindo, encolhe, perde vida e volta à última casa firme em que pisou (ver
## Player.fall_into_hole). Uma bomba que cai some, e um inimigo comum que cai
## morre sem deixar ossinho. Quem voa (Enemy.hover) passa por cima.
##
## Os chefes nunca entram: as casas de buraco são paredes na camada HOLE
## (physics/layers.gd), que só os chefes veem.
##
## O buraco fica num nível de chão e liga só regiões do mesmo nível, como o
## chão comum (tools/check_chapter.py confere). Flutuando sobre um buraco
## entre dois chãos altos, o Giorgino segue no alto e desce no chão alto do
## outro lado. O desenho é do MapView, pintado com o resto do mapa.
##
## O abismo ("`", 2026-12-04) é um buraco em que as orelhas não seguram: a
## corrente puxa para baixo. Quem flutua sobre ele cai do mesmo jeito, seja
## pelas orelhas, pelo pulo ou pelo puxão da guia. Só o voo planado da coleira
## de fusão (Fusion.is_gliding) passa por cima. Para o resto, inclusive bombas,
## inimigos e chefes, é um buraco comum.
##
## Um só nó por capítulo, criado só quando o mapa tem buraco ou abismo.

## Caracteres do buraco e do abismo no mapa.
const HOLE := ","
const ABYSS := "`"
## Grupo do nó, para o voo planado (items/fusion.gd) achar os buracos.
const GROUP := &"hole_fields"

## Casas de buraco e de abismo, as chaves de um dicionário de Vector2i.
var cells := {}
## Só as casas de abismo.
var abyss_cells := {}

var _rooms: ChapterRooms
## Centro da última casa firme em que o personagem pisou.
var _last_firm := Vector2.INF


## Cria o nó dos buracos do mapa, com as paredes que seguram os chefes, ou
## nada se o mapa não tem buraco.
static func build(map: ChapterMap, rooms: ChapterRooms) -> HoleField:
	var field: HoleField = null
	for y: int in map.height:
		for x: int in map.width:
			var character := map.tile(Vector2i(x, y))
			if character != HOLE and character != ABYSS:
				continue
			if not field:
				field = HoleField.new()
			field.cells[Vector2i(x, y)] = true
			if character == ABYSS:
				field.abyss_cells[Vector2i(x, y)] = true
	if not field:
		return null
	field._rooms = rooms
	var body := StaticBody2D.new()
	body.collision_layer = Layers.HOLE
	body.collision_mask = 0
	MapWalls.build(map, body, HOLE + ABYSS)
	field.add_child(body)
	return field


func _ready() -> void:
	add_to_group(GROUP)


func is_hole(point: Vector2) -> bool:
	return cells.has(ChapterMap.cell_of(point))


func _physics_process(_delta: float) -> void:
	_check_player()
	for bomb: Node in get_tree().get_nodes_in_group("bombs"):
		var body := bomb as Node2D
		if body and is_hole(body.global_position):
			body.remove_from_group("bombs")
			body.queue_free()
			Sfx.play(&"fall")
	if not _rooms:
		return
	for actor: Node in _rooms.actors.get(_rooms.current, []):
		var enemy := actor as Enemy
		if not enemy or enemy.hover or enemy.is_dead() or not enemy.visible:
			continue
		if is_hole(enemy.global_position):
			enemy.fall_into_hole()


func _check_player() -> void:
	var player := get_tree().get_first_node_in_group("player") as Player
	if not player or player.is_dead():
		return
	var cell := ChapterMap.cell_of(player.global_position)
	if not cells.has(cell):
		if not player.is_airborne():
			_last_firm = (Vector2(cell) + Vector2(0.5, 0.5)) * ChapterMap.TILE
		return
	if player.is_floating() and not abyss_cells.has(cell):
		return
	if abyss_cells.has(cell) and Fusion.is_gliding(player):
		return
	var back := _last_firm if _last_firm != Vector2.INF else player.global_position
	player.fall_into_hole(back)
