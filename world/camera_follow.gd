class_name CameraFollow
## Câmera de empurrão, com zona morta. O personagem anda livre pelo meio da
## tela sem a câmera se mexer. Quando ele chega a EDGE_TILES casas da borda da
## tela (pedido de Marcelo em 2026-11-07), a câmera anda junto com ele,
## mantendo essa distância. O centro da câmera fica preso à sala ou ao mundo,
## para nunca mostrar fora deles. Pedido de Marcelo em 2026-11-06: com a
## câmera sempre centrada, parecia que o personagem ficava parado e o mundo é
## que andava.

const HALF_SCREEN := Stage.SCREEN / 2.0
## Altura da barra do HUD, que cobre o alto da tela. A sala e o mundo
## aparecem logo abaixo dela.
const HUD_HEIGHT := 40.0
## Casas entre o personagem e a borda da tela a partir das quais a câmera anda,
## o mesmo nas salas e no mundo. Dos lados eram 6, e Marcelo pediu uma casa antes
## em 2026-12-26. Em cima e embaixo eram 4, e uma casa inteira acabaria com a zona
## morta, porque a tela só mostra 10 de altura: com meia, sobra uma casa livre.
const EDGE_TILES := Vector2(7.0, 4.5)
## As de cima e de baixo na sala do chefe, em que a câmera usa a folga da altura para mostrá-lo
## inteiro. Cada chefe pode ter a sua (view_edge, em enemies/boss.gd).
const SUBJECT_EDGE := 4.0
## Espaço livre acima e abaixo de quem a câmera procura mostrar inteiro.
const SUBJECT_GAP := 12.0


## O alto do que se vê do mundo, logo abaixo da barra do HUD.
static func ceiling(canvas: CanvasItem) -> float:
	return Stage.view_of(canvas).position.y + HUD_HEIGHT


## Câmera centrada no alvo, sem mostrar fora de area, a sala ou o mundo
## inteiro. Serve para o primeiro quadro.
static func centered(target: Vector2, area: Rect2) -> Vector2:
	var low := area.position + HALF_SCREEN - Vector2(0.0, HUD_HEIGHT)
	return target.clamp(low, area.end - HALF_SCREEN)


## Câmera empurrada pelo alvo: só sai de onde está quando ele passa da zona
## morta, que acaba a tantas casas da borda.
static func pushed(camera: Vector2, target: Vector2, area: Rect2, tiles := EDGE_TILES) -> Vector2:
	var edge := tiles * ChapterMap.TILE
	var before := HALF_SCREEN - edge - Vector2(0.0, HUD_HEIGHT)
	var after := HALF_SCREEN - edge
	return centered(camera.clamp(target - after, target + before), area)


## Câmera que usa a folga da zona morta para deixar inteiro na tela, na altura,
## quem ocupa subject. O alvo continua a edge casas da borda de cima e da de baixo.
static func showing(
	camera: Vector2, target: Vector2, subject: Rect2, area: Rect2, edge := SUBJECT_EDGE
) -> Vector2:
	var lowest := subject.end.y + SUBJECT_GAP - HALF_SCREEN.y
	var highest := subject.position.y - SUBJECT_GAP + HALF_SCREEN.y - HUD_HEIGHT
	var shown := Vector2(camera.x, clampf(camera.y, lowest, highest))
	return pushed(shown, target, area, Vector2(EDGE_TILES.x, edge))
