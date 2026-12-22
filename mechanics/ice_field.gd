class_name IceField
extends Node2D
## Chão de gelo: as casas "~" do mapa. Nele o personagem escorrega: demora
## a ganhar velocidade, demora a parar e faz curvas abertas, mas o jogador
## não perde o controle (player.gd, on_ice). No ar ou flutuando
## (Player.is_floating), o gelo não age.
##
## O gelo liso se repete a cada 4 casas, e onde a casa vizinha não tem gelo
## entra a beirada de neve daquele lado. Tudo vem de uma textura só.
##
## Um só nó cuida de todas as casas de gelo do capítulo, na camada dos
## interruptores, acima do chão.

const TEXTURE := preload("res://art/ice_floor.res")
## Lado do padrão, em casas. As beiradas ficam na coluna seguinte.
const PATTERN := 4
## Linha da beirada de cada lado.
const EDGES: Array[Vector2i] = [Vector2i.UP, Vector2i.RIGHT, Vector2i.DOWN, Vector2i.LEFT]

## Casas de gelo, as chaves de um dicionário de Vector2i.
var cells := {}


func _physics_process(_delta: float) -> void:
	var player := get_tree().get_first_node_in_group("player") as Player
	if player:
		var cell := ChapterMap.cell_of(player.global_position)
		player.on_ice = cells.has(cell) and not player.is_floating()


func _draw() -> void:
	for cell: Vector2i in cells:
		var from := Vector2i(posmod(cell.x, PATTERN), posmod(cell.y, PATTERN))
		TileAtlas.stamp(self, TEXTURE, from, cell)
	for cell: Vector2i in cells:
		for row: int in EDGES.size():
			if not cells.has(cell + EDGES[row]):
				TileAtlas.stamp(self, TEXTURE, Vector2i(PATTERN, row), cell)
