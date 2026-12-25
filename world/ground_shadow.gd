class_name GroundShadow
## Sombra no chão sob os pés de um personagem: uma mancha oval macia,
## proporcional à largura dele. Mostra onde ele pisa e, no pulo e no voo, a
## que altura está.

const TEXTURE := preload("res://art/ground_shadow.res")
## A mesma na neve, azul como as outras sombras dela.
const SNOWY := preload("res://art/ground_shadow_snow.res")
## Altura da oval em relação à largura.
const FLATNESS := 0.38
## Altura máxima da oval presa pelo meio. Sem o teto, a sombra de algo largo e
## baixo fica alta demais e ele parece flutuar.
const MAX_HEIGHT := 11.0
## Quanto a oval passa da linha dos pés de um bicho, no mínimo e por pixel de largura: num
## chefe, três pixels sumiam embaixo do corpo.
const PAST_FEET := 3.0
const PAST_SHARE := 0.1


## Desenha a sombra centrada em center, para um desenho com art_width pixels
## de largura. Só pode ser chamado dentro do _draw de canvas.
static func draw(canvas: CanvasItem, center: Vector2, art_width: float) -> void:
	lay(canvas, around(center, art_width))


## O mesmo, com o lugar da sombra já medido.
static func lay(canvas: CanvasItem, place: Rect2) -> void:
	var on_snow := CastShadows.is_on_snow(canvas, place.get_center())
	canvas.draw_texture_rect(SNOWY if on_snow else TEXTURE, place, false)


## Lugar da sombra centrada em center.
static func around(center: Vector2, art_width: float) -> Rect2:
	var size := Vector2(art_width, minf(art_width * FLATNESS, MAX_HEIGHT))
	return Rect2(center - size / 2.0, size)


## Lugar da sombra de quem tem os pés em feet: a beira de baixo aparece logo depois
## deles e o resto fica debaixo do corpo. Presa pelo meio, ela sumia atrás de um bicho
## baixo, e ele parecia flutuar.
static func under(feet: Vector2, art_width: float) -> Rect2:
	var size := Vector2(art_width, art_width * FLATNESS)
	var past := maxf(PAST_FEET, art_width * PAST_SHARE)
	return Rect2(feet + Vector2(-size.x / 2.0, past - size.y), size)
