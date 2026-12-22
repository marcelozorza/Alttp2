class_name Wind
## Faixa de vento do ventilador (mechanics/fan.gd). O vento empurra o
## personagem sem ferir e carrega as bombas soltas no chão, o que leva uma
## bomba até onde não se chega a pé. Para o vento carregar outra coisa, é
## aqui que ela entra (push).

## Alcance e meia largura da faixa, em pixels.
const REACH := 240.0
const HALF_WIDTH := 30.0
## Velocidade do empurrão no personagem, em pixels por segundo. Abaixo da do
## andar: dá para avançar contra o vento, devagar.
const PUSH_SPEED := 150.0
## Velocidade com que o vento carrega uma bomba.
const BOMB_SPEED := 170.0
const GUST := preload("res://art/gust.res")
const GUST_SPACING := 60.0
const GUST_SPEED := 5.0


## Diz se o ponto está na faixa que sai de origin na direção dada.
static func covers(origin: Vector2, direction: Vector2, point: Vector2) -> bool:
	var offset := point - origin
	var along := offset.dot(direction)
	var aside := absf(offset.dot(direction.orthogonal()))
	return along > 0.0 and along <= REACH and aside <= HALF_WIDTH


## Empurra o personagem e as bombas que estão na faixa.
static func push(tree: SceneTree, origin: Vector2, direction: Vector2, delta: float) -> void:
	var player := tree.get_first_node_in_group("player") as Player
	if player and not player.is_airborne() and covers(origin, direction, player.global_position):
		player.shove(direction * PUSH_SPEED * delta)
	for bomb: Bomb in tree.get_nodes_in_group("bombs"):
		if covers(origin, direction, bomb.global_position):
			bomb.velocity = direction * BOMB_SPEED


## Rajadas correndo pela faixa, a partir da origem do nó.
static func draw(canvas: CanvasItem, direction: Vector2) -> void:
	canvas.draw_set_transform(Vector2(0.0, -10.0), direction.angle())
	for lane: int in [-1, 1, 0]:
		var along := fmod(Clock.tick * GUST_SPEED + lane * 20.0 + 20.0, GUST_SPACING) + 40.0
		while along < REACH - GUST.cell.x / 4.0:
			var index := GUST.frame(&"blow", Clock.tick + lane * 5)
			GUST.draw(canvas, index, ArtTexture.pixel(Vector2(along, lane * 18.0)))
			along += GUST_SPACING
	canvas.draw_set_transform(Vector2.ZERO)
