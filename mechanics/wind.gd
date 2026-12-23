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
## Desenhos dos riscos de vento, na ordem em que saem: o caracol é o mais raro.
const GUST_CLIPS: Array[StringName] = [&"wave_0", &"wave_1", &"wave_2", &"curl", &"wave_1"]
## Quanto um risco vive, em ticks, e quanto ele anda nesse tempo, em pixels.
const GUST_LIFE := 24
const GUST_TRAVEL := 100.0
## Ticks entre um risco e outro na faixa do ventilador, e onde ela começa.
const GUST_TICKS := 2
const GUST_START := 14.0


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


## Riscos correndo pela faixa do ventilador, a partir da origem do nó. A
## posição de cada um segue a razão áurea, que não forma fileiras, e dois
## ventiladores vizinhos não sopram iguais.
static func draw(canvas: Node2D, direction: Vector2) -> void:
	var newest := Clock.tick / GUST_TICKS
	var other := int(canvas.global_position.x + canvas.global_position.y) / int(ChapterMap.TILE)
	for number: int in range(newest - GUST_LIFE / GUST_TICKS + 1, newest + 1):
		var luck := number + other * 5
		var along := fposmod(luck * 0.382, 1.0) * (REACH - GUST_TRAVEL - GUST_START)
		var aside := (fposmod(luck * 0.618, 1.0) * 2.0 - 1.0) * (HALF_WIDTH - 4.0)
		var at := Vector2(GUST_START + along, aside)
		streak(canvas, direction, luck, Clock.tick - number * GUST_TICKS, at)
	canvas.draw_set_transform_matrix(Transform2D.IDENTITY)


## Um risco de vento de tantos ticks de idade, que sai de at e se abre para o
## lado conforme slope. O desenho aponta para a direita e gira para a direção
## do sopro, na altura do corpo. Quem chama desfaz a transformação no fim.
static func streak(
	canvas: CanvasItem, direction: Vector2, number: int, age: int, at: Vector2, slope := 0.0
) -> void:
	var turn := Transform2D(direction.angle(), Vector2(0.0, -10.0))
	var side := Vector2.DOWN if number % 2 else Vector2.UP
	canvas.draw_set_transform_matrix(
		turn * Transform2D(Vector2(1.0, slope), side, ArtTexture.pixel(at))
	)
	GUST.draw(canvas, GUST.frame(GUST_CLIPS[posmod(number, GUST_CLIPS.size())], age))
