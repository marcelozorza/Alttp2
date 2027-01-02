class_name IceField
extends Node2D
## Chão de gelo: as casas "~" do mapa. Nele o personagem escorrega: demora
## a ganhar velocidade, demora a parar e faz curvas abertas, mas o jogador
## não perde o controle (player.gd, on_ice). No ar ou flutuando
## (Player.is_floating), o gelo não age.
##
## A chapa se repete a cada 12 casas, e a neve do piso acaba num barranco baixo na
## beirada dela, com a sombra do lado do lago. A neve passa um pouco para fora e cobre a
## quina das casas, então o campo parece um lago. Ao lado de uma parede, mesmo a rachada que
## ainda está de pé, ela para no pé dela. Tudo vem de uma textura só, a do tema da sala
## (DungeonTheme.ice), desenhada em tools/pixel/frozen.py. No moinho a beirada é de geada.
##
## Um só nó cuida de todas as casas de gelo do capítulo, logo acima do chão das
## salas e abaixo do reflexo (world/mirror.gd). A neve fica num nó à parte, que
## vai por cima do reflexo.

## Lado do padrão da chapa e o das beiradas retas, em casas.
const PATTERN := 12
const RIM_PATTERN := 4
## Quanto a neve passa para fora da casa, em pixels do mundo.
const RIM := 8.0
## Na textura, o canto da casa em volta da qual ficam as peças de cada tipo: as
## beiradas deitadas, as em pé, as quinas de fora, as de dentro e as beiradas que chegam a
## uma quina de dentro, deitadas e em pé, onde a neve já vai fazendo a curva.
const LEVEL := Vector2(384.0, 0.0) + Vector2(0.0, RIM)
const UPRIGHT := Vector2(384.0, 48.0) + Vector2(RIM, 0.0)
const CORNERS := Vector2(432.0, 48.0) + Vector2(RIM, RIM)
const HOLLOWS := Vector2(432.0, 96.0) + Vector2(RIM, RIM)
const LEVEL_BENDS := Vector2(432.0, 144.0) + Vector2(RIM, RIM)
const UPRIGHT_BENDS := Vector2(432.0, 192.0) + Vector2(RIM, RIM)
const QUARTERS: Array[Vector2i] = [
	Vector2i(-1, -1), Vector2i(1, -1), Vector2i(1, 1), Vector2i(-1, 1)
]

## Casas de gelo, as chaves de um dicionário de Vector2i.
var cells := {}
## A neve da beirada. Quem cria o campo a põe na cena.
var snow := Node2D.new()

## Quem monta as salas e sabe que paredes estão de pé.
var _view: MapView


func _init(view: MapView) -> void:
	_view = view
	snow.draw.connect(_paint_snow)
	view.sealed.connect(func(_place: Rect2i) -> void: snow.queue_redraw())


func _physics_process(_delta: float) -> void:
	var player := Player.find(get_tree())
	if player:
		var cell := ChapterMap.cell_of(player.global_position)
		player.on_ice = cells.has(cell) and not player.is_floating()


func _draw() -> void:
	for cell: Vector2i in cells:
		var from := Vector2i(posmod(cell.x, PATTERN), posmod(cell.y, PATTERN))
		TileAtlas.stamp(self, _view.theme_of(cell).ice, from, cell)


func _paint_snow() -> void:
	for cell: Vector2i in cells:
		for side: Vector2i in QUARTERS:
			_paint_rim(cell, side)


## A neve de um quarto da casa. side aponta para a quina dele.
func _paint_rim(cell: Vector2i, side: Vector2i) -> void:
	var beside := cells.has(cell + Vector2i(side.x, 0))
	var ahead := cells.has(cell + Vector2i(0, side.y))
	var beyond := cells.has(cell + side)
	if beside and ahead and beyond:
		return
	var tile := TileAtlas.TILE
	var from := CORNERS
	if beside and ahead:
		from = HOLLOWS
	elif beside:
		var along := Vector2(posmod(cell.x, RIM_PATTERN) * tile, 0.0)
		from = LEVEL_BENDS if beyond else LEVEL + along
	elif ahead:
		var along := Vector2(0.0, posmod(cell.y, RIM_PATTERN) * tile)
		from = UPRIGHT_BENDS if beyond else UPRIGHT + along
	var over := Vector2(_reach(cell + Vector2i(side.x, 0)), _reach(cell + Vector2i(0, side.y)))
	var quarter := Vector2(side.maxi(0))
	var corner := quarter * tile / 2.0 - over * (Vector2.ONE - quarter)
	var size := Vector2(tile, tile) / 2.0 + over
	var place := Rect2(Vector2(cell) * tile + corner, size)
	snow.draw_texture_rect_region(_view.theme_of(cell).ice, place, Rect2(from + corner, size))


## Quanto a neve passa para a casa ao lado: nada no gelo, que emenda, nem na parede.
func _reach(beside: Vector2i) -> float:
	return 0.0 if cells.has(beside) or _view.is_wall(beside) else RIM
