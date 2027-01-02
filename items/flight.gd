class_name Flight
## O desenho do que voa reto a partir da palma do Giorgino: a bola de fogo e o foguete da
## Bomba x3. O corpo sai da palma (from) e chega à linha do voo, acima da sombra.

## Altura do desenho acima do chão, em pixels.
const HEIGHT := 12.0


## Desenha node, nascido no tick born, com o quadro de voo de sheet na direção dada e a
## sombra da largura shade. Fogo é luz: a tocha não estica a sombra dele.
static func draw(
	node: Node2D, sheet: SpriteSheet, from: Vector2, born: int, direction: Vector2, shade: float
) -> void:
	var age := Clock.tick - born
	var at := ArtTexture.pixel(Vector2(0.0, -HEIGHT) + PlayerArt.drift(from, age))
	GroundShadow.draw(node, Vector2(at.x, 0.0), shade)
	var index := sheet.frame(sheet.clip_for(&"fly", direction), age)
	Footing.paint(node, sheet, index, at, direction.x < 0.0)
	Footing.shade_apart(node)
