class_name GroundShadow
## Sombra no chão sob os pés de um personagem: uma mancha oval macia,
## proporcional à largura dele. Mostra onde ele pisa e, no pulo e no voo, a
## que altura está.
##
## Em cima do céu aberto da torre nada faz sombra, porque ela dizia que ali tinha piso.
## No lugar dela, um pontilhado leve diz onde ele está.

const TEXTURE := preload("res://art/ground_shadow.res")
## A mesma na neve, azul como as outras sombras dela.
const SNOWY := preload("res://art/ground_shadow_snow.res")
## A das caixas, que pisam com a base reta: a oval some atrás delas, e elas parecem flutuar. São
## duas pontas e um meio que estica. As medidas são de tools/pixel/sprites/effects.py.
const BOX := preload("res://art/box_shadow.res")
const SNOWY_BOX := preload("res://art/box_shadow_snow.res")
const BOX_END := 12.0
const BOX_SPILL := 6.0
const BOX_FOOT := 14.0
## O pontilhado, num tamanho para gente e bicho e noutro para chefe.
const TRACE := preload("res://art/air_trace.res")
## A partir desta largura de sombra vale o pontilhado de chefe. Abaixo da outra, a de uma
## bomba ou de um caco no ar, não há nenhum.
const BIG := 48.0
const SMALL := 24.0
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
	if is_over_sky(canvas, place):
		_mark(canvas, place)
		return
	var on_snow := CastShadows.is_on_snow(canvas, place.get_center())
	canvas.draw_texture_rect(SNOWY if on_snow else TEXTURE, place, false)


## A sombra de uma caixa de width pixels de largura, com a origem de canvas no meio da frente da
## base.
static func box(canvas: CanvasItem, width: float) -> void:
	var tall := BOX.get_size().y
	var place := Rect2(-width / 2.0 - BOX_SPILL, -BOX_FOOT, width + BOX_SPILL * 2.0, tall)
	if is_over_sky(canvas, place):
		_mark(canvas, place)
		return
	var sheet := SNOWY_BOX if CastShadows.is_on_snow(canvas, Vector2.ZERO) else BOX
	var ends := Vector2(BOX_END, tall)
	var last := BOX.get_size().x - BOX_END
	var middle := Rect2(
		place.position.x + BOX_END, place.position.y, place.size.x - BOX_END * 2.0, tall
	)
	canvas.draw_texture_rect_region(sheet, Rect2(place.position, ends), Rect2(Vector2.ZERO, ends))
	canvas.draw_texture_rect_region(sheet, middle, Rect2(BOX_END, 0.0, last - BOX_END, tall))
	canvas.draw_texture_rect_region(
		sheet, Rect2(Vector2(middle.end.x, place.position.y), ends), Rect2(Vector2(last, 0.0), ends)
	)


## Verdadeiro se o lugar da sombra já passou da beira do piso, a céu aberto. Vale o alto da
## oval: quem para no último pixel do piso ainda tem sombra.
static func is_over_sky(canvas: CanvasItem, place: Rect2) -> bool:
	return CastShadows.is_over_sky(canvas, Vector2(place.get_center().x, place.position.y))


## O pontilhado, com cada ponto num pixel da tela: fora dele, os pontos se juntavam em listras.
static func _mark(canvas: CanvasItem, place: Rect2) -> void:
	if place.size.x < SMALL:
		return
	var clip := &"big" if place.size.x >= BIG else &"small"
	var here := canvas.get_global_transform().origin
	TRACE.draw(canvas, TRACE.frame(clip, 0), ArtTexture.pixel(here + place.get_center()) - here)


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
