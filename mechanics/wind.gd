class_name Wind
## Faixa de vento do ventilador (mechanics/fan.gd). O vento empurra o
## personagem sem ferir e carrega as bombas soltas no chão, o que leva uma
## bomba até onde não se chega a pé. Para o vento carregar outra coisa, é
## aqui que ela entra (push).

## Quanto a faixa pega para cada lado da linha do ventilador, em pixels: a meia casa do vento e o
## meio corpo de quem pisa nela.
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
const GUST_TICKS := 3
const GUST_START := 14.0
## Quanto o desenho do risco sobe e desce em volta da linha dele, em pixels.
const GUST_SWAY := 4.0
## Passos que espalham os riscos por igual (sequência R2). As duas contas não podem se completar:
## até 2026-12-26 eram 0,382 e 0,618, que somam 1, e os riscos nasciam todos em cima de uma
## diagonal, de um lado perto do ventilador e do outro longe dele.
const SPREAD := Vector2(0.7548776662, 0.5698402910)
## Cor do risco em cima de um buraco escuro, onde o branco chamava mais que o Giorgino.
const OVER_PIT := Color(0.61, 0.675, 0.784)


## A faixa de um ventilador do mapa, em pixels, para quem olha do meio dele para onde ele sopra: x
## para a frente e y para a direita. Com outro igual ao lado, cada um vai até o meio do caminho,
## para o vento emendar sem empurrar duas vezes.
static func band_of(map: ChapterMap, fan: Vector2i) -> Rect2:
	var way: Vector2i = FanWind.WAYS[map.tile(fan)]
	var right := Vector2i(-way.y, way.x)
	var left := _side_of(map, fan, -right)
	var reach := (FanWind.reach_of(map, fan) + 0.5) * ChapterMap.TILE
	return Rect2(0.0, -left, reach, left + _side_of(map, fan, right))


static func _side_of(map: ChapterMap, fan: Vector2i, side: Vector2i) -> float:
	var gap := FanWind.twin_at(map, fan, side)
	return gap * ChapterMap.TILE / 2.0 if gap else HALF_WIDTH


## Diz se o ponto está na faixa que sai de origin na direção dada (band_of).
static func covers(origin: Vector2, direction: Vector2, band: Rect2, point: Vector2) -> bool:
	var offset := point - origin
	return band.has_point(Vector2(offset.dot(direction), offset.dot(-direction.orthogonal())))


## Empurra o personagem e as bombas que estão na faixa.
static func push(
	tree: SceneTree, origin: Vector2, direction: Vector2, band: Rect2, delta: float
) -> void:
	var player := Player.find(tree)
	if player and not player.is_airborne():
		if covers(origin, direction, band, player.global_position):
			player.shove(direction * PUSH_SPEED * delta)
	for bomb: Bomb in tree.get_nodes_in_group("bombs"):
		if bomb.blown_tick != Clock.tick and covers(origin, direction, band, bomb.global_position):
			bomb.velocity = direction * BOMB_SPEED


## Riscos correndo pela faixa do ventilador, a partir da origem do nó, dentro da casa dele e, com
## outro igual ao lado, até onde os dois se encontram. Dois ventiladores vizinhos não sopram
## iguais. Com o mapa, o risco escurece em cima dos buracos.
static func draw(canvas: Node2D, direction: Vector2, band: Rect2, map: ChapterMap) -> void:
	var newest := Clock.tick / GUST_TICKS
	var other := int(canvas.global_position.x + canvas.global_position.y) / int(ChapterMap.TILE)
	var edge := ChapterMap.TILE / 2.0 - GUST_SWAY
	var left := edge if -band.position.y == HALF_WIDTH else -band.position.y
	var right := edge if band.end.y == HALF_WIDTH else band.end.y
	var room := maxf(band.end.x - GUST_TRAVEL - GUST_START, 0.0)
	for number: int in range(newest - GUST_LIFE / GUST_TICKS + 1, newest + 1):
		var luck := number + other * 5
		var along := fposmod(luck * SPREAD.x, 1.0) * room
		var aside := lerpf(-left, right, fposmod(luck * SPREAD.y, 1.0))
		var at := Vector2(GUST_START + along, aside)
		streak(canvas, direction, luck, Clock.tick - number * GUST_TICKS, at, 0.0, map)
	canvas.draw_set_transform_matrix(Transform2D.IDENTITY)


## Um risco de vento de tantos ticks de idade, que sai de at e se abre para o
## lado conforme slope. O desenho aponta para a direita e gira para a direção
## do sopro, na altura do corpo. Quem chama desfaz a transformação no fim.
static func streak(
	canvas: Node2D,
	direction: Vector2,
	number: int,
	age: int,
	at: Vector2,
	slope := 0.0,
	map: ChapterMap = null
) -> void:
	var turn := Transform2D(direction.angle(), Vector2(0.0, -10.0))
	var side := Vector2.DOWN if number % 2 else Vector2.UP
	var place := turn * Transform2D(Vector2(1.0, slope), side, ArtTexture.pixel(at))
	canvas.draw_set_transform_matrix(place)
	var index := GUST.frame(GUST_CLIPS[posmod(number, GUST_CLIPS.size())], age)
	if map:
		_draw_over(canvas, index, canvas.global_position + place.origin, direction, map)
	else:
		GUST.draw(canvas, index)


## O risco reto que sai de tail, em pedaços: um para cada trecho de chão ou de buraco do mapa.
static func _draw_over(
	canvas: Node2D, index: int, tail: Vector2, direction: Vector2, map: ChapterMap
) -> void:
	var part := GUST.painted[index]
	# Conta ao longo do sopro, a partir de tail. A primeira beira de casa fica atrás dele.
	var from := -fposmod(tail.dot(direction), ChapterMap.TILE)
	var to := from
	var tint := Color.WHITE
	while to < part.end.x:
		var middle := tail + direction * (to + ChapterMap.TILE / 2.0)
		var next := OVER_PIT if map.is_pit(ChapterMap.cell_of(middle)) else Color.WHITE
		if next != tint:
			_draw_piece(canvas, index, from, to, tint)
			from = to
			tint = next
		to += ChapterMap.TILE
	_draw_piece(canvas, index, from, to, tint)


static func _draw_piece(canvas: Node2D, index: int, from: float, to: float, tint: Color) -> void:
	var part := GUST.painted[index]
	GUST.draw_part(canvas, index, Rect2(from, part.position.y, to - from, part.size.y), tint)
