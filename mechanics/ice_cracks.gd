class_name IceCracks
extends Node2D
## O gelo do chão que cede a quem pula nele (2026-12-27, ideia de Marcelo: "se a pessoa pular uma
## vez em cima do gelo, ele fica quebradinho. Se ele pular de novo no mesmo lugar, quebra").
##
## O primeiro pulo racha a casa em que as patas encostam, e a rachadura fica à vista. O segundo
## na mesma casa a quebra: ela vira um buraco de água (HoleField.flood), e o Giorgino cai, perde
## um coração, volta ao lado e passa um segundo congelado (Player.FREEZE_TICKS). Só conta o pulo
## da mola. Andar, escorregar, descer um degrau e pousar do voo não racham nada, então ninguém
## cai sem ter pulado.
##
## No castelo final não há água embaixo, só o piso. Lá a casa racha no primeiro pulo e fica rachada,
## por mais que ele pule nela (opens).
##
## O gelo se refaz quando ele sai da sala e volta, junto com os inimigos dela. Como o buraco tem
## uma casa só e um pulo cruza duas, nenhum caminho se fecha, nem para quem quebra tudo em volta.
##
## Um só nó por capítulo, ao lado do gelo (mechanics/ice_field.gd): por cima do reflexo, que não
## aparece no buraco, e por baixo da neve da beirada.

const GROUP := &"ice_cracks"
const SHEET := preload("res://art/ice_hole.res")
## Quantos desenhos há da rachadura, que se revezam de casa em casa.
const LOOKS := 3
## A cor da água funda, que cobre quem afunda nela: a mesma do fundo do buraco no desenho.
const WATER := Color("#152750")

## Se o segundo pulo na mesma casa a quebra (DungeonTheme.ice_opens).
var opens := true

## Desde que tick cada casa está rachada, e cada uma quebrada.
var _cracked: Dictionary[Vector2i, int] = {}
var _broken: Dictionary[Vector2i, int] = {}
var _ice: IceField
var _holes: HoleField
var _rooms: ChapterRooms
## Até que tick algum desenho ainda muda.
var _moves_until := 0


func _init(ice: IceField, holes: HoleField, rooms: ChapterRooms) -> void:
	_ice = ice
	_holes = holes
	_rooms = rooms
	add_to_group(GROUP)


## O Giorgino acaba de cair de um pulo. Se é no gelo, a casa embaixo dele racha ou quebra.
static func pound(player: Player) -> void:
	var cracks := player.get_tree().get_first_node_in_group(GROUP) as IceCracks
	if cracks:
		cracks._give(ChapterMap.cell_of(player.global_position), player)


func _give(cell: Vector2i, player: Player) -> void:
	if not _ice.cells.has(cell) or _broken.has(cell):
		return
	if not opens and _cracked.has(cell):
		Sfx.play(&"ice_crack", player)
		return
	var breaks := _cracked.erase(cell)
	(_broken if breaks else _cracked)[cell] = Clock.tick
	if breaks:
		_holes.flood(cell)
	Sfx.play(&"ice_break" if breaks else &"ice_crack", player)
	_moves_until = Clock.tick + SHEET.duration(&"break" if breaks else _look_of(cell))
	queue_redraw()


## O Giorgino entrou numa sala com gelo (ChapterRooms.activate): o que ele tinha quebrado nela
## está inteiro.
func set_active(active: bool) -> void:
	if not active:
		return
	for cells: Dictionary[Vector2i, int] in [_cracked, _broken]:
		for cell: Vector2i in cells.keys():
			if _rooms.of_cell(cell) == _rooms.current:
				cells.erase(cell)
				_holes.dry(cell)
	queue_redraw()


func _physics_process(_delta: float) -> void:
	if Clock.tick <= _moves_until:
		queue_redraw()


func _draw() -> void:
	for cell: Vector2i in _cracked:
		_stamp(_look_of(cell), cell, _cracked[cell])
	for cell: Vector2i in _broken:
		_stamp(&"break", cell, _broken[cell])


func _stamp(clip: StringName, cell: Vector2i, since: int) -> void:
	SHEET.draw(self, SHEET.frame(clip, Clock.tick - since), ChapterMap.center_of(cell))


static func _look_of(cell: Vector2i) -> StringName:
	return StringName("crack_%d" % posmod(cell.x + 2 * cell.y, LOOKS))
