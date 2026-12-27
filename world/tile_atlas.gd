class_name TileAtlas
## As posições de cada desenho no atlas de um tema, em casas. Todo tema usa a
## mesma ordem, a de tools/pixel/themes.py. Com um atlas só, a sala inteira
## vai para a placa de vídeo num pedido de desenho.

## As viradas de uma parede do lado: reta, a quina com a face do norte ou com a do sul, e
## o canto de dentro com cada uma.
enum Turn { STRAIGHT, FRONT_CORNER, BACK_CORNER, FRONT_NOOK, BACK_NOOK }
## As tiras da face baixa: a do meio da parede, a quina com a face do lado e o canto de dentro
## com ela. Nas duas, primeiro a estreita e depois a larga, com chão a oeste e a leste.
enum Low { PLAIN = 0, CORNER = 1, NOOK = 4 }

## As beiras de um buraco além da do norte (tools/pixel/brinks.py), a partir de BRINKS, duas por
## linha. A face dos lados tem quatro casas que se repetem, o canto com a do norte, de uma casa
## ou de duas, a quina do piso para dentro do buraco, também, e o canto com a do sul. Nessas, a
## do oeste fica na esquerda da casa, e a do leste, na direita. Depois vêm a face do sul, em
## quatro casas, e as lascas da borda do piso, duas para cada um dos CHIPPED.
enum Brink {
	SIDE = 0, CORNER = 4, DEEP_CORNER = 5, BEND = 7, DEEP_BEND = 8, FOOT = 10, NEAR = 11, CHIPS = 15
}

const TILE := float(ChapterMap.TILE)
## Lado do padrão que se repete no chão e no topo das paredes, em casas.
const PATTERN := 4
## Chão comum, alto e mais alto, e o tamanho do padrão de cada um. O do comum
## é um pouco maior que a sala, então nada se repete dentro dela e a sala ao
## lado mostra outro pedaço, sem emenda.
const FLOORS: Array[Vector2i] = [Vector2i(0, 12), Vector2i(0, 24), Vector2i(12, 24)]
const FLOOR_PATTERNS: Array[Vector2i] = [Vector2i(22, 12), Vector2i(12, 12), Vector2i(12, 12)]
const CAP := Vector2i(12, 0)
## A laje de um bloco solto e baixo, e a quina em volta dela: a dos lados, a do alto e as
## duas juntas.
const LID := Vector2i(5, 0)
const LID_RIMS := Vector2i(9, 0)
const FACES: Array[Vector2i] = [Vector2i(0, 4), Vector2i(4, 4)]
## O breu que toma aos poucos o topo de uma parede grossa: 16 peças, cada uma
## no encontro de quatro casas (tools/pixel/masonry.py, gloom_pieces).
const GLOOM := Vector2i(8, 4)
## A parede dos buracos, quatro casas que se repetem: a que some numa casa só e
## a que desce duas.
const HOLE_FACE := Vector2i(12, 4)
const DEEP_FACE := Vector2i(12, 5)
## Na torre, o pé do que está solto no céu, no lugar da que desce duas: doze casas que se
## repetem, guardadas de duas em duas, e as mesmas doze para as pontas, um par embaixo do
## outro, em que cada metade da casa some para fora.
const FEET: Array[Vector2i] = [
	Vector2i(12, 5),
	Vector2i(14, 5),
	Vector2i(20, 5),
	Vector2i(22, 5),
	Vector2i(20, 0),
	Vector2i(22, 0),
]
const FOOT_ENDS := Vector2i(22, 12)
## O pé que cabe numa casa só, o do meio e o das pontas, quatro casas que se repetem.
const LOW_FOOT := Vector2i(12, 7)
const LOW_FOOT_ENDS := Vector2i(20, 7)
## O chão das ilhas estreitas da torre, duas casas por duas, sem a cruz de ouro.
const ISLET_FLOOR := Vector2i(20, 2)
const BRINKS := Vector2i(22, 12)
const BRINK_WIDTH := 18.0 * ArtTexture.PIXEL
## A parede do buraco negro, que é a do comum com o pé na luz violeta que sobe dele: a do norte,
## que desce duas casas, e, desde BLACK_BRINKS, quatro por linha, as outras peças de Brink que ele
## usa. No lugar vazio fica FRAME_INNER. Só no castelo final, o único que tem um.
const BLACK_FACE := Vector2i(20, 4)
const BLACK_BRINKS := Vector2i(20, 6)
const BLACK_PIECES: Array[int] = [0, 1, 2, 3, 5, 6, Brink.FOOT, 11, -1, 12, 13, 14]
const CHIPPED: Array[Vector2i] = [Vector2i.DOWN, Vector2i.LEFT, Vector2i.UP, Vector2i.RIGHT]
const CHIP_COUNT := 2
## Um enfeite para cada casa de cada face, na ordem delas.
const WALL_DETAILS := Vector2i(0, 6)
## As marcas do piso e, delas, as que são uma mancha de meia casa: palha, neve, musgo, farinha.
const DECALS := Vector2i(0, 0)
const DECAL_COUNT := 16
const STAINS: Array[Vector2i] = [Vector2i(1, 1), Vector2i(2, 1), Vector2i(1, 3), Vector2i(2, 3)]
const NO_DECAL := Vector2i(-1, -1)
## Quanto da casa ocupa a parede de um lado: a larga tem a altura da do norte, e a
## estreita cabe em meia casa.
const WIDE := 40.0 * ArtTexture.PIXEL
const NARROW := TILE / 2.0
## As paredes dos lados (tools/pixel/sides.py), quatro casas que se repetem para cada
## virada, na ordem de Turn. Duas estreitas dividem a casa: a com chão a oeste fica na
## metade da esquerda, e a com chão a leste, na da direita. As largas têm uma linha para
## cada lado, nessa ordem.
const NARROW_SIDES: Array[Vector2i] = [
	Vector2i(4, 9), Vector2i(8, 9), Vector2i(12, 9), Vector2i(8, 10), Vector2i(12, 10)
]
const WIDE_SIDES := Vector2i(0, 36)
## A face de dentro da parede do sul, em duas versões de quatro casas, e a baixa, da parede
## fina, em tiras de LOW de altura, na ordem de Low: quatro em cada casa, e quatro casas que se
## repetem.
const BACKS: Array[Vector2i] = [Vector2i(8, 11), Vector2i(12, 11)]
const LOW_BACKS := Vector2i(0, 8)
const LOW := 12.0 * ArtTexture.PIXEL
const LOW_STRIPS := 4
## A sombra de quem fica ao lado do canto de outra sala: a do leste e a do oeste.
const BACK_ENDS := Vector2i(0, 5)
const BACK_END := 3.0 * ArtTexture.PIXEL
const SHADOW_N := Vector2i(8, 8)
const SHADOW_E := Vector2i(9, 8)
const SHADOW_S := Vector2i(10, 8)
const SHADOW_W := Vector2i(11, 8)
const SHADOW_NE := Vector2i(12, 8)
const SHADOW_SE := Vector2i(13, 8)
const SHADOW_SW := Vector2i(14, 8)
const SHADOW_NW := Vector2i(15, 8)
## Onde a sombra do norte e a do oeste começam, na ponta do muro, nos temas em que ela se inclina
## (DungeonTheme.slants_shade).
const SHADOW_STARTS := {
	Vector2i.UP: Vector2i(21, 8),
	Vector2i.LEFT: Vector2i(22, 8),
}
const LIPS := {
	Vector2i.UP: Vector2i(0, 9),
	Vector2i.RIGHT: Vector2i(1, 9),
	Vector2i.DOWN: Vector2i(2, 9),
	Vector2i.LEFT: Vector2i(3, 9),
}
## A coluna da parede.
const PIER := Vector2i(4, 0)
## As peças do centro da sala, duas por tema.
const EMBLEMS: Array[Vector2i] = [Vector2i(16, 0), Vector2i(16, 4)]
## Moldura do chão, em quartos de casa: a tira de cima e a de baixo dividem uma
## linha, as dos lados dividem outra, e cada quina ocupa um quarto.
const FRAME_ALONG := Vector2i(16, 8)
const FRAME_DOWN := Vector2i(16, 9)
const FRAME_INNER := Vector2i(20, 8)
const FRAME_OUTER := Vector2i(20, 9)
## Faces de degrau, quatro casas que se repetem. A dupla tem duas de altura.
const LEDGE := Vector2i(0, 10)
const TALL_LEDGE := Vector2i(4, 10)
## O lance de degraus que cabe em cada uma: a ponta do oeste, duas casas que se revezam no
## meio e a ponta do leste. O mais estreito tem só as pontas.
const STAIRS := Vector2i(20, 10)
const TALL_STAIRS := Vector2i(16, 10)
## O escuro que cerca o andar de baixo, visto pelo buraco que leva a ele: o dos lados e o das
## quinas onde o buraco dobra.
const WELL_SHADES := {
	Vector2i.UP: Vector2i(20, 11),
	Vector2i.RIGHT: Vector2i(21, 11),
	Vector2i.DOWN: Vector2i(22, 11),
	Vector2i.LEFT: Vector2i(23, 11),
	Vector2i(1, -1): Vector2i(0, 11),
	Vector2i(1, 1): Vector2i(1, 11),
	Vector2i(-1, 1): Vector2i(2, 11),
	Vector2i(-1, -1): Vector2i(3, 11),
}


## A marca que o sorteio dá ao piso de uma casa, com tantas chances em cem de haver uma, ou
## NO_DECAL.
static func decal_of(cell: Vector2i, chance: int) -> Vector2i:
	if CellLot.chance(cell, 4) >= chance:
		return NO_DECAL
	var index := CellLot.chance(cell, 9) % DECAL_COUNT
	return DECALS + Vector2i(index % 4, index / 4)


## Região de uma casa do atlas.
static func region(from: Vector2i) -> Rect2:
	return Rect2(Vector2(from) * TILE, Vector2(TILE, TILE))


## Desenha uma casa do atlas numa casa do mapa.
static func stamp(
	canvas: CanvasItem, atlas: Texture2D, from: Vector2i, cell: Vector2i, tint := Color.WHITE
) -> void:
	stamp_at(canvas, atlas, from, Vector2(cell) * TILE, tint)


## Desenha uma casa do atlas com o canto num ponto qualquer do mundo.
static func stamp_at(
	canvas: CanvasItem, atlas: Texture2D, from: Vector2i, corner: Vector2, tint := Color.WHITE
) -> void:
	canvas.draw_texture_rect_region(atlas, Rect2(corner, Vector2(TILE, TILE)), region(from), tint)


## Desenha só um quarto da casa. side aponta para a quina dele: (-1, -1) é a de
## cima e da esquerda. source é o quarto do desenho, quando não é o mesmo.
static func stamp_quarter(
	canvas: CanvasItem,
	atlas: Texture2D,
	from: Vector2i,
	cell: Vector2i,
	side: Vector2i,
	source := Vector2i.ZERO,
	tint := Color.WHITE
) -> void:
	var half := Vector2(TILE, TILE) / 2.0
	var corner := Vector2((source if source else side).maxi(0)) * half
	canvas.draw_texture_rect_region(
		atlas,
		Rect2(Vector2(cell) * TILE + Vector2(side.maxi(0)) * half, half),
		Rect2(Vector2(from) * TILE + corner, half),
		tint
	)


## Desenha só a parte da casa que fica de um lado, com a largura dada: -1 é o de oeste e 1
## o de leste. skip é quanto do alto dela fica de fora, em pixels do mundo, e until, onde ela
## acaba.
static func stamp_side(
	canvas: CanvasItem,
	atlas: Texture2D,
	from: Vector2i,
	cell: Vector2i,
	side: int,
	width: float,
	skip := 0.0,
	until := TILE,
	tint := Color.WHITE
) -> void:
	var corner := Vector2((TILE - width) * maxi(side, 0), skip)
	var size := Vector2(width, until - skip)
	var source := Rect2(Vector2(from) * TILE + corner, size)
	canvas.draw_texture_rect_region(atlas, Rect2(Vector2(cell) * TILE + corner, size), source, tint)


## Desenha uma tira da face baixa, no alto da casa: a parte que fica de um lado, com a largura
## dada. height é quanto dela aparece.
static func stamp_low(
	canvas: CanvasItem,
	atlas: Texture2D,
	strip: int,
	cell: Vector2i,
	side: int,
	width: float,
	height := LOW,
	tint := Color.WHITE
) -> void:
	var column := strip / LOW_STRIPS * PATTERN + posmod(cell.x, PATTERN)
	var from := Vector2(LOW_BACKS + Vector2i(column, 0)) * TILE
	from.y += strip % LOW_STRIPS * LOW
	var corner := Vector2((TILE - width) * maxi(side, 0), 0.0)
	var size := Vector2(width, height)
	canvas.draw_texture_rect_region(
		atlas, Rect2(Vector2(cell) * TILE + corner, size), Rect2(from + corner, size), tint
	)


## Desenha a sombra em que a face inteira do sul acaba, encostada no canto de outra sala, que
## ocupa nook da casa, de um lado dela.
static func stamp_end(
	canvas: CanvasItem, atlas: Texture2D, cell: Vector2i, side: int, nook: float
) -> void:
	var size := Vector2(BACK_END, TILE)
	var corner := Vector2(TILE - nook - BACK_END if side > 0 else nook, 0.0)
	var from := Vector2(BACK_ENDS) * TILE + Vector2((TILE - BACK_END) * maxi(side, 0), 0.0)
	canvas.draw_texture_rect_region(
		atlas, Rect2(Vector2(cell) * TILE + corner, size), Rect2(from, size)
	)


## Onde está uma peça das beiras dos buracos, na ordem de Brink. lit pede a do buraco negro.
static func brink(piece: int, lit := false) -> Vector2i:
	var place := BLACK_PIECES.find(piece) if lit else -1
	if place >= 0:
		return BLACK_BRINKS + Vector2i(place % PATTERN, place / PATTERN)
	return BRINKS + Vector2i(piece % 2, piece / 2)


## A casa do pé das ilhas que fica nesta altura do desenho dele, do meio ou das pontas. row é a
## de cima, 0, ou a de baixo, 1.
static func foot(along: int, row: int, is_end: bool) -> Vector2i:
	var pair := along / 2 % FEET.size()
	var from := FOOT_ENDS + Vector2i(0, pair * 2) if is_end else FEET[pair]
	return from + Vector2i(along % 2, row)


## A casa do padrão que cabe nesta casa do mapa.
static func pattern(from: Vector2i, cell: Vector2i, size := Vector2i(PATTERN, PATTERN)) -> Vector2i:
	return from + Vector2i(posmod(cell.x, size.x), posmod(cell.y, size.y))
