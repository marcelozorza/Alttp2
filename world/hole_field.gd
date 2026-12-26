class_name HoleField
extends Node2D
## Buracos no chão: as casas "," de um capítulo (pedido de Marcelo em
## 2026-12-04, junto das orelhas de voo: "a gente vai abrir mais buracos no
## chão, como um perigo também").
##
## O buraco não tem colisão para o personagem nem para os inimigos comuns. O
## Giorgino cai quando o centro dos pés fica sobre um buraco e ele não está
## flutuando (Player.is_floating: pulo, orelhas de voo ou puxão da guia).
## Caindo, encolhe, perde vida e volta à última casa de chão em que pisou (ver
## Player.fall_into_hole). Uma bomba que cai some, e um inimigo comum que cai
## morre sem deixar ossinho. Quem voa (Enemy.hover) passa por cima.
##
## Os chefes nunca entram: as casas de buraco são paredes na camada HOLE
## (physics/layers.gd), que só os chefes veem.
##
## O buraco fica num nível de chão e liga só regiões do mesmo nível, como o
## chão comum (tools/check_chapter.py confere). Flutuando sobre um buraco
## entre dois chãos altos, o Giorgino segue no alto e desce no chão alto do
## outro lado. O desenho é do RoomPainter, pintado com o resto da sala.
##
## O abismo ("`", 2026-12-04) é um buraco em que as orelhas não seguram: a
## corrente puxa para baixo. Quem flutua sobre ele cai do mesmo jeito, seja
## pelas orelhas, pelo pulo ou pelo puxão da guia. Só o voo planado da coleira
## de fusão (Fusion.is_gliding) passa por cima. Para o resto, inclusive bombas,
## inimigos e chefes, é um buraco comum.
##
## O buraco que leva ao andar de baixo ("▽", 2026-12-24) derruba como o comum, mas
## sem dano: o Giorgino cai na casa que fica embaixo dele, no outro andar (DROPS, nos
## dados do capítulo).
##
## Um só nó por capítulo, criado só quando o mapa tem buraco ou abismo.

## Grupo do nó, para o voo planado (items/fusion.gd) achar os buracos.
const GROUP := &"hole_fields"

## Casas de buraco e de abismo, as chaves de um dicionário de Vector2i.
var cells := {}
## Só as casas de abismo.
var abyss_cells := {}
## A casa do andar de baixo, por casa de buraco que leva a ele.
var landings: Dictionary[Vector2i, Vector2i] = {}

var _map: ChapterMap
var _rooms: ChapterRooms
## Centro da última casa de chão em que o personagem pisou, das que servem para voltar
## (_is_safe).
var _last_firm := Vector2.INF


## Cria o nó dos buracos do mapa, com as paredes que seguram os chefes, ou
## nada se o mapa não tem buraco. drops é o DROPS dos dados.
static func build(map: ChapterMap, rooms: ChapterRooms, drops := {}) -> HoleField:
	var field := HoleField.new()
	field.landings = rooms.drop_landings(map, drops)
	for cell: Vector2i in map.find_all(MapLegend.ABYSS):
		field.abyss_cells[cell] = true
	field.cells = field.abyss_cells.duplicate()
	for cell: Vector2i in map.find_all(MapLegend.HOLE) + map.find_all(MapLegend.DROP):
		field.cells[cell] = true
	if field.cells.is_empty():
		field.free()
		return null
	field._map = map
	field._rooms = rooms
	var body := StaticBody2D.new()
	body.collision_layer = Layers.HOLE
	body.collision_mask = 0
	MapWalls.build(map.cells.filter(map.is_pit), body)
	field.add_child(body)
	return field


func _ready() -> void:
	add_to_group(GROUP)


func is_hole(point: Vector2) -> bool:
	return cells.has(ChapterMap.cell_of(point))


func _physics_process(_delta: float) -> void:
	_check_player()
	for bomb: Bomb in get_tree().get_nodes_in_group("bombs"):
		if is_hole(bomb.global_position):
			bomb.fall_into_hole()
	if not _rooms:
		return
	for actor: Node in _rooms.actors.get(_rooms.current, []):
		var enemy := actor as Enemy
		if not enemy or enemy.hover or enemy.is_dead() or not enemy.visible:
			continue
		if is_hole(enemy.global_position):
			enemy.fall_into_hole()


func _check_player() -> void:
	var player := Player.find(get_tree())
	if not player or player.is_dead():
		return
	var cell := ChapterMap.cell_of(player.global_position)
	if not cells.has(cell):
		if not player.is_airborne() and _is_safe(cell):
			_last_firm = ChapterMap.center_of(cell)
		return
	if player.is_floating() and not abyss_cells.has(cell):
		return
	if abyss_cells.has(cell) and Fusion.is_gliding(player):
		return
	if landings.has(cell):
		# Quem cai logo depois num buraco comum volta para o andar em que está agora.
		_last_firm = ChapterMap.center_of(landings[cell])
		player.fall_into_hole(_last_firm, true)
		return
	var back := _last_firm if _last_firm != Vector2.INF else player.global_position
	player.fall_into_hole(back)


## Diz se dá para voltar à casa depois de cair. A de uma porta aberta não serve: ela
## pode fechar durante a queda, e ele voltaria para dentro das barras. A que está no
## vento também não: ele seria levado de novo para o buraco, sem parar.
func _is_safe(cell: Vector2i) -> bool:
	if ChapterMap.is_slot(_map.tile(cell)):
		return false
	var center := ChapterMap.center_of(cell)
	for fan: Fan in get_tree().get_nodes_in_group(Fan.GROUP):
		if fan.reaches(center):
			return false
	return true
