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
## Casas entre o personagem e a borda da tela a partir das quais a câmera anda.
## Nas salas, 6 dos lados e 4 em cima e embaixo, o mesmo do mundo: Marcelo
## mostrou numa captura, em 2026-11-13, a sexta casa a partir da borda. Na
## vertical, 4 é o mais perto de 6 que a tela de 10 casas de altura permite sem
## perder a zona morta.
const EDGE_TILES := Vector2i(6, 4)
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
## morta.
static func pushed(camera: Vector2, target: Vector2, area: Rect2) -> Vector2:
	var edge := Vector2(EDGE_TILES * ChapterMap.TILE)
	var before := HALF_SCREEN - edge - Vector2(0.0, HUD_HEIGHT)
	var after := HALF_SCREEN - edge
	return centered(camera.clamp(target - after, target + before), area)


## Câmera que usa a folga da zona morta para deixar inteiro na tela, na altura,
## quem ocupa subject. O alvo continua a EDGE_TILES casas da borda.
static func showing(camera: Vector2, target: Vector2, subject: Rect2, area: Rect2) -> Vector2:
	var lowest := subject.end.y + SUBJECT_GAP - HALF_SCREEN.y
	var highest := subject.position.y - SUBJECT_GAP + HALF_SCREEN.y - HUD_HEIGHT
	return pushed(Vector2(camera.x, clampf(camera.y, lowest, highest)), target, area)
