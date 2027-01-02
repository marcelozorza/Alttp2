class_name ArtTexture
extends ImageTexture
## Desenho do jogo em resolução maior que a do mundo.
##
## O mundo é medido em pixels lógicos (casa de 32), e a tela é desenhada em
## 960x540, uma vez e meia isso. Um desenho de 48 pixels ocupa então 32 do
## mundo. Este recurso guarda o tamanho lógico e o informa em get_size(),
## então posição, corte e recorte seguem em pixels lógicos no resto do código.
##
## Os arquivos art/*.res saem de art/source/*.png por tools/build_art.gd.

## Pixels de arte por pixel do mundo.
const DENSITY := 1.5
## Lado de um pixel de arte, em pixels do mundo.
const PIXEL := 1.0 / DENSITY

@export var logical_size := Vector2i.ZERO:
	set(value):
		logical_size = value
		if value != Vector2i.ZERO:
			set_size_override(value)


## Cria o recurso a partir da imagem.
static func from_image(source: Image, size: Vector2i) -> ArtTexture:
	var texture := ArtTexture.new()
	texture.set_image(source)
	texture.logical_size = size
	return texture


## Leva um ponto do mundo para o começo de um pixel de arte, que só cai em
## posição inteira de dois em dois pixels do mundo.
static func snap(point: Vector2) -> Vector2:
	return (point / 2.0).floor() * 2.0


## Arredonda para o pixel de arte mais perto, para o que anda pela tela.
static func pixel(point: Vector2) -> Vector2:
	return (point * DENSITY).round() / DENSITY
