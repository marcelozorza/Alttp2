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
## O buraco negro ("`", 2026-12-27) suga quem passa por cima, seja no pulo, no puxão da
## guia ou voando com as orelhas comuns: ele cai do mesmo jeito. Só as Orelhas x2
## (Toolbelt.is_soaring) vencem o puxão, e mais devagar (Ears.pulled). Para o resto,
## inclusive bombas, inimigos e chefes, é um buraco comum. Até então o lugar dele era de um
## abismo que só o voo planado da coleira de fusão cruzava, e Marcelo, jogando, não soube
## por que caía: por isso ele tem de se ver como o que é, um redemoinho que puxa.
##
## O buraco que leva ao andar de baixo ("▽", 2026-12-24) derruba como o comum, mas
## sem dano: o Giorgino cai na casa que fica embaixo dele, no outro andar (DROPS, nos
## dados do capítulo).
##
## O gelo do chão que o Giorgino quebra pulando (mechanics/ice_cracks.gd, 2026-12-27) abre um
## buraco de água (flood) até se refazer (dry). Quem cai nele volta à casa firme mais perto, e não
## à última em que pisou, que seria a mesma do buraco, e volta congelado.
##
## O chão que a gárgula derruba (world/floor_crater.gd, 2027-01-02) abre um buraco comum (drop) até
## a luta recomeçar (mend). Ali também se volta à casa firme mais perto, se a última em que o
## Giorgino pisou caiu junto.
##
## Um só nó por capítulo, criado só quando o mapa tem buraco ou gelo.

## O chão desta casa abriu ou se refez.
signal changed(cell: Vector2i)

## Casas de buraco de todo tipo, as chaves de um dicionário de Vector2i.
var cells := {}
## Só as de buraco negro.
var black_cells := {}
## A casa do andar de baixo, por casa de buraco que leva a ele.
var landings: Dictionary[Vector2i, Vector2i] = {}
## As casas rachadas, que vão cair: ninguém volta de uma queda para elas.
var doomed: Dictionary[Vector2i, bool] = {}

var _map: ChapterMap
var _rooms: ChapterRooms
## As paredes que seguram os chefes, e as das casas que se abriram depois.
var _body := StaticBody2D.new()
var _opened: Dictionary[Vector2i, CollisionShape2D] = {}
## Centro da última casa de chão em que o personagem pisou, das que servem para voltar
## (_is_safe).
var _last_firm := Vector2.INF


## Cria o nó dos buracos do mapa, com as paredes que seguram os chefes, ou
## nada se o mapa não tem buraco nem gelo. drops é o DROPS dos dados.
static func build(map: ChapterMap, rooms: ChapterRooms, drops := {}) -> HoleField:
	var field := HoleField.new()
	# Antes do free de baixo, que leva junto só o que já é filho.
	field.add_child(field._body)
	field.landings = rooms.drop_landings(map, drops)
	for cell: Vector2i in map.find_all(MapLegend.BLACK_HOLE):
		field.black_cells[cell] = true
	field.cells = field.black_cells.duplicate()
	for cell: Vector2i in map.find_all(MapLegend.HOLE) + map.find_all(MapLegend.DROP):
		field.cells[cell] = true
	if field.cells.is_empty() and map.find_all(MapLegend.ICE).is_empty():
		field.free()
		return null
	field._map = map
	field._rooms = rooms
	field._body.collision_layer = Layers.HOLE
	field._body.collision_mask = 0
	MapWalls.build(map.cells.filter(map.is_pit), field._body)
	return field


## Abre um buraco de água nesta casa.
func flood(cell: Vector2i) -> void:
	_map.flooded[cell] = true
	_open(cell)


## Fecha o buraco de água desta casa, se houver um.
func dry(cell: Vector2i) -> void:
	_map.flooded.erase(cell)
	_close(cell)


## Derruba o chão desta casa.
func drop(cell: Vector2i) -> void:
	_map.drop(cell)
	_open(cell)


## Refaz o chão desta casa, se ele caiu.
func mend(cell: Vector2i) -> void:
	_map.mend(cell)
	_close(cell)


func _open(cell: Vector2i) -> void:
	var place := ChapterMap.pixels_of(Rect2i(cell, Vector2i.ONE))
	_opened[cell] = BoxShape.make(place.size, place.get_center())
	_body.add_child(_opened[cell])
	cells[cell] = true
	changed.emit(cell)


func _close(cell: Vector2i) -> void:
	if not _opened.has(cell):
		return
	_opened[cell].queue_free()
	_opened.erase(cell)
	cells.erase(cell)
	changed.emit(cell)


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
	if player.belt.ears:
		player.belt.ears.pulled = black_cells.has(cell)
	if not cells.has(cell):
		if not player.is_airborne() and _is_safe(cell):
			_last_firm = ChapterMap.center_of(cell)
		return
	if player.is_floating() and (player.belt.is_soaring() or not black_cells.has(cell)):
		return
	if landings.has(cell):
		# Quem cai logo depois num buraco comum volta para o andar em que está agora.
		_last_firm = ChapterMap.center_of(landings[cell])
		player.fall_into_hole(_last_firm, Player.Pit.THROUGH)
		return
	if _map.flooded.has(cell):
		player.fall_into_hole(_shore(cell, player), Player.Pit.WATER)
		return
	var back := _last_firm if _last_firm != Vector2.INF else player.global_position
	var home := ChapterMap.cell_of(back)
	if _map.fallen.has(home) or doomed.has(home):
		back = _shore(home, player)
	player.fall_into_hole(back)


## O meio da casa firme mais perto de uma que se abriu, de preferência do lado de onde o
## Giorgino veio. A que tem algo sólido ou um inimigo não serve.
func _shore(hole: Vector2i, player: Player) -> Vector2:
	var steps: Array = ChapterMap.STEPS.duplicate()
	steps.sort_custom(
		func(one: Vector2i, other: Vector2i) -> bool:
			return player.facing.dot(one) < player.facing.dot(other)
	)
	var line: Array[Vector2i] = [hole]
	var index := 0
	while index < line.size():
		var center := ChapterMap.center_of(line[index])
		var is_dry := not _opened.has(line[index]) and _is_safe(line[index])
		if is_dry and player.leap.feet_fit(center, Layers.SCENERY | Layers.ENEMY):
			return center
		for step: Vector2i in steps:
			var next := line[index] + step
			var is_floor := _opened.has(next) or _map.is_firm(next)
			if is_floor and not ChapterMap.is_slot(_map.tile(next)) and next not in line:
				line.append(next)
		index += 1
	return _last_firm


## Diz se dá para voltar à casa depois de cair. A de uma porta aberta não serve: ela
## pode fechar durante a queda, e ele voltaria para dentro das barras. A que está no
## vento também não: ele seria levado de novo para o buraco, sem parar.
## Nem a do chão que machuca, que tiraria mais vida a cada volta, nem a que vai cair.
func _is_safe(cell: Vector2i) -> bool:
	if doomed.has(cell):
		return false
	if ChapterMap.is_slot(_map.tile(cell)) or _map.tile(cell) == MapLegend.HURT_FLOOR:
		return false
	var center := ChapterMap.center_of(cell)
	for fan: Fan in get_tree().get_nodes_in_group(Fan.GROUP):
		if fan.reaches(center):
			return false
	return true
