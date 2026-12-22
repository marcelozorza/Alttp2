class_name Fonts
## As duas fontes de pixel do jogo, geradas por tools/pixel/font.py: a pequena,
## com maiúsculas de 14 pixels de arte, e a grande, com 21. As duas já trazem a
## sombra no desenho. São de tamanho fixo: o tamanho pedido só escolhe uma.

const SMALL := preload("res://ui/font/giorgino.fnt")
const BIG := preload("res://ui/font/giorgino_big.fnt")
## Tamanho de fonte a partir do qual vale a grande.
const BIG_FROM := 20
const SMALL_SIZE := 16
const BIG_SIZE := 24


static func for_size(font_size: int) -> Font:
	return BIG if font_size >= BIG_FROM else SMALL


## Tamanho real da fonte escolhida para um tamanho pedido.
static func real_size(font_size: int) -> int:
	return BIG_SIZE if font_size >= BIG_FROM else SMALL_SIZE
