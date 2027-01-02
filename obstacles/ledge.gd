class_name Ledge
extends StaticBody2D
## Face de um degrau alto, vista de frente. O chão de cima fica ao norte.
##
## Andando, ninguém atravessa a face. O personagem sobe com o pulo da mola, se
## estiver alto o bastante ao encostar nela vindo do sul, e desce num salto ao
## andar contra ela vindo do norte. A travessia fica a cargo do personagem
## (ver player/leap.gd). A face só informa onde ficam as bordas e a altura.
##
## O degrau comum tem 32 pixels. O degrau duplo tem 64, duas casas de face, e
## só o pulo da mola forte chega lá: o pulo comum bate na face e volta. A face
## dupla é mais escura e tem uma fiada saliente no meio, para o jogador ver de
## longe que o degrau é outro. As duas saem da parede do tema da sala.
##
## A origem fica no canto superior esquerdo. O construtor do mapa define o
## tamanho antes de adicionar a face à cena, e a altura dela é a altura do
## degrau.

## Tamanho em pixels. A altura da face é também a altura do degrau.
@export var size := Vector2(32.0, 32.0)

## Atlas do tema da sala, dado pelo capítulo. Fora de um, o de pedra.
var atlas: Texture2D


func _ready() -> void:
	if not atlas:
		atlas = DungeonTheme.stone().atlas
	add_child(BoxShape.make(size, size / 2.0))


## Altura do degrau, em pixels.
func step_height() -> float:
	return size.y


## Posição global da borda de cima da face, onde começa o chão alto.
func top() -> float:
	return global_position.y


## Posição global da borda de baixo da face, onde começa o chão baixo.
func bottom() -> float:
	return global_position.y + size.y


## A que distância do pé se pousa, em pixels, na ordem em que se tenta.
func landings() -> Array[float]:
	return [0.0]


## Degrau duplo: a face tem duas casas de altura.
func is_tall() -> bool:
	return size.y >= 64.0


## Uma face mais alta projeta uma sombra mais longa. É a sombra que faz o
## desnível ser lido como altura.
func _draw() -> void:
	var from := TileAtlas.TALL_LEDGE if is_tall() else TileAtlas.LEDGE
	var strip := Rect2(Vector2(from) * TileAtlas.TILE, Vector2(TileAtlas.TILE, size.y))
	# Os tijolos seguem a casa do mapa, e as faces de um lado e do outro de uma parede se emendam.
	var first := roundi(global_position.x / TileAtlas.TILE)
	for x: int in int(size.x / TileAtlas.TILE):
		var source := strip
		source.position.x += posmod(first + x, TileAtlas.PATTERN) * TileAtlas.TILE
		draw_texture_rect_region(atlas, Rect2(Vector2(x * TileAtlas.TILE, 0.0), strip.size), source)
	BlockArt.draw_shadow(self, size, 1.5 if is_tall() else 1.0)
