class_name Fonts
## As três fontes de pixel do jogo, geradas por tools/pixel/font.py: a pequena,
## com maiúsculas de 14 pixels de arte, a grande, com 21, e a dos títulos, com 28.
## As três já trazem a sombra no desenho, e a dos títulos, também o contorno. São de
## tamanho fixo.

const SMALL := preload("res://ui/font/giorgino.fnt")
const BIG := preload("res://ui/font/giorgino_big.fnt")
const TITLE := preload("res://ui/font/giorgino_title.fnt")
const SMALL_SIZE := 16
const BIG_SIZE := 24
const TITLE_SIZE := 32


## Tamanho em que cada fonte é desenhada.
static func size_of(font: Font) -> int:
	match font:
		TITLE:
			return TITLE_SIZE
		BIG:
			return BIG_SIZE
	return SMALL_SIZE


## Largura de um texto de uma linha.
static func width_of(font: Font, text: String) -> float:
	return font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, size_of(font)).x
