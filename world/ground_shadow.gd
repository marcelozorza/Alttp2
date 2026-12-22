class_name GroundShadow
## Sombra no chão sob os pés de um personagem: uma mancha oval macia,
## proporcional à largura dele. Mostra onde ele pisa e, no pulo e no voo, a
## que altura está.

const TEXTURE := preload("res://art/ground_shadow.res")
## Altura da oval em relação à largura.
const FLATNESS := 0.38
## Altura máxima da oval. Sem o teto, a sombra de um bicho largo e baixo fica
## alta demais e ele parece flutuar.
const MAX_HEIGHT := 11.0

## Parte pintada de cada textura já medida, para não medir a cada quadro.
static var _used := {}


## Desenha a sombra centrada em center, para um desenho com art_width pixels
## de largura. Só pode ser chamado dentro do _draw de canvas.
static func draw(canvas: CanvasItem, center: Vector2, art_width: float) -> void:
	var size := Vector2(art_width, minf(art_width * FLATNESS, MAX_HEIGHT))
	canvas.draw_texture_rect(TEXTURE, Rect2(center - size / 2.0, size), false)


## Retângulo da parte pintada da textura, em pixels do mundo, sem as margens
## transparentes.
static func used_rect(texture: Texture2D) -> Rect2:
	if not _used.has(texture):
		var rect := Rect2(Vector2.ZERO, texture.get_size())
		var image := texture.get_image()
		if image:
			var used := Rect2(image.get_used_rect())
			var density := texture.get_size() / Vector2(image.get_size())
			rect = Rect2(used.position * density, used.size * density)
		_used[texture] = rect
	return _used[texture]
