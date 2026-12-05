class_name IceField
extends Node2D
## Chão de gelo: as casas "~" do mapa. Nele o personagem escorrega: demora
## a ganhar velocidade, demora a parar e faz curvas abertas, mas o jogador
## não perde o controle (player.gd, on_ice). No ar ou flutuando
## (Player.is_floating), o gelo não age.
##
## Arte de tools/art/gba_mecanismos.py: dois ladrilhos de gelo liso em
## tabuleiro, que emendam em 32 px (o reflexo comprido corre de quina a quina
## pelas casas de mesma cor), e, onde a casa vizinha não tem gelo, a beirada
## da placa daquele lado.
##
## Um só nó cuida de todas as casas de gelo do capítulo, na camada dos
## interruptores, acima do chão.

const TEXTURE := preload("res://art/ice_floor.svg")
const ALT_TEXTURE := preload("res://art/ice_floor_alt.svg")
## Beiradas, pela direção da casa vizinha sem gelo.
const EDGES := {
	Vector2i.UP: preload("res://art/ice_floor_edge_top.svg"),
	Vector2i.DOWN: preload("res://art/ice_floor_edge_bottom.svg"),
	Vector2i.LEFT: preload("res://art/ice_floor_edge_left.svg"),
	Vector2i.RIGHT: preload("res://art/ice_floor_edge_right.svg"),
}

## Casas de gelo, as chaves de um dicionário de Vector2i.
var cells := {}


func _physics_process(_delta: float) -> void:
	var player := get_tree().get_first_node_in_group("player") as Player
	if player:
		var cell := ChapterMap.cell_of(player.global_position)
		player.on_ice = cells.has(cell) and not player.is_floating()


func _draw() -> void:
	var tile := float(ChapterMap.TILE)
	for cell: Vector2i in cells:
		var texture := ALT_TEXTURE if posmod(cell.x + cell.y, 2) == 1 else TEXTURE
		draw_texture(texture, Vector2(cell) * tile)
	for cell: Vector2i in cells:
		var corner := Vector2(cell) * tile
		for side: Vector2i in EDGES:
			if not cells.has(cell + side):
				draw_texture(EDGES[side], corner)
