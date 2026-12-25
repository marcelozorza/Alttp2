class_name SwitchDoor
extends Obstacle
## Grade: uma fila de estacas de ferro que sobem do chão pelos buracos de uma soleira.
## Cada estaca é um objeto de pé (obstacles/block_part.gd), e por isso a grade tem a
## perspectiva certa numa passagem de frente e numa lateral, de qualquer comprimento.
##
## Nenhuma ferramenta a abre: qualquer golpe só a faz tremer. Ela abre enquanto um
## interruptor da mesma sala estiver pressionado, e de vez quando um bloco pesado trava
## num interruptor. Ao abrir, as estacas descem, e no buraco sobra a ponta de cada uma.
## Fechando com alguém na passagem, elas esperam só com a ponta de fora, e a grade só
## volta a ser sólida quando a passagem esvazia, para não prender ninguém.
##
## A origem fica no canto superior esquerdo. O construtor do mapa define o tamanho antes
## de adicionar a grade à cena e depois chama plant.

const SILL := preload("res://art/fence_sill.res")
const FENCE := preload("res://art/fence.res")
## Largura da sombra de cada estaca no chão.
const POST_SHADOW := 14.0
## Estacas por casa. De lado, elas ficam uma atrás da outra e pedem mais espaço, para a
## coluna de cada uma aparecer.
const POSTS := 2.0
const SIDE_POSTS := 1.5
## Ticks entre uma estaca começar a andar e a vizinha dela, do meio para as pontas.
const WAVE_TICKS := 2
## Folga, em pixels, entre a borda da grade e a área que confere a passagem.
const OCCUPIED_MARGIN := 2.0

var open := false
## Ligado, a passagem corre de leste a oeste, e a fila de estacas, de norte a sul.
var sideways := false

## O meio da base de cada estaca, a partir da origem.
var _spots := PackedVector2Array()
var _posts: Array[BlockPart] = []
var _move_tick := -1000
var _closing := false


func _ready() -> void:
	super()
	var long := size.y if sideways else size.x
	var count := ceili(long / ChapterMap.TILE * (SIDE_POSTS if sideways else POSTS))
	for index: int in count:
		var along := long * (index + 0.5) / count
		var spot := Vector2(size.x / 2.0, along) if sideways else Vector2(along, size.y / 2.0)
		_spots.append(ArtTexture.pixel(spot))


## Põe as estacas em layer, a camada dos personagens.
func plant(layer: Node2D) -> void:
	for spot: Vector2 in _spots:
		var post := BlockPart.new(FENCE, Vector2.ZERO, POST_SHADOW)
		post.position = position + spot
		post.row = Vector2.DOWN if sideways else Vector2.RIGHT
		layer.add_child(post)
		_posts.append(post)
	_pose_posts()


## Abre ou fecha. Em silêncio, sem som nem animação, para a grade que já começa
## a visita aberta.
func set_open(value: bool, silently := false) -> void:
	if value == open:
		return
	open = value
	_closing = not open
	if open:
		_shape.set_deferred("disabled", true)
	if silently:
		_move_tick = -1000
	else:
		_move_tick = Clock.tick
		if open:
			Sfx.play(&"fence_down", self, size)
	_pose_posts()


## Aberta, a grade não reage a golpes. Fechada, só treme, como todo bloqueio
## com o golpe errado.
func take_hit(amount: int, direction: Vector2, kind := Hit.Kind.SWORD) -> void:
	if open:
		return
	super(amount, direction, kind)


func _physics_process(_delta: float) -> void:
	if _closing:
		if _occupied():
			_move_tick = Clock.tick
		else:
			_closing = false
			# Em silêncio, a grade já está de pé há muito tempo.
			if Clock.tick - _move_tick <= 1:
				Sfx.play(&"fence_up", self, size)
			# Adiado, como o abrir: a grade que abre e fecha no mesmo tick acaba sólida.
			_shape.set_deferred("disabled", false)
	var moved := Clock.tick - _move_tick
	if moved <= _travel_ticks() or Clock.tick - _shake_tick <= BlockArt.SHAKE_TICKS:
		_pose_posts()
	if moved == WAVE_TICKS and not open and not _closing:
		_raise_dust()


func _deny_sound() -> StringName:
	return &"deny_iron"


## Nenhum golpe abre a grade.
func _opens_with(_kind: Hit.Kind) -> bool:
	return false


## Diz se algum corpo está na passagem da grade. A área conferida é um pouco
## menor que a grade: do tamanho exato, ela encosta nas paredes vizinhas, a
## passagem parecia sempre ocupada e a grade nunca voltava a ser sólida.
func _occupied() -> bool:
	var inner := RectangleShape2D.new()
	inner.size = size - Vector2(OCCUPIED_MARGIN, OCCUPIED_MARGIN) * 2.0
	return not Probe.new(inner, global_position + size / 2.0, [get_rid()]).is_clear(self)


## Ticks que a grade inteira leva para subir ou descer.
func _travel_ticks() -> int:
	return FENCE.duration(_clip()) + _delay(0)


func _clip() -> StringName:
	return StringName(_style() + ("_down" if open else "_up"))


## Põe cada estaca na altura do momento.
func _pose_posts() -> void:
	for index: int in _posts.size():
		var frame := BlockPart.GONE
		if not _is_buried(index):
			frame = FENCE.frame(_clip(), _elapsed(index))
		_posts[index].pose(frame, _shake_offset())
	queue_redraw()


## Verdadeiro para a estaca que já desceu inteira.
func _is_buried(index: int) -> bool:
	return open and _elapsed(index) >= FENCE.duration(_clip())


## Ticks desde que a estaca começou a andar.
func _elapsed(index: int) -> int:
	return Clock.tick - _move_tick - _delay(index)


## As estacas do meio andam primeiro.
func _delay(index: int) -> int:
	return int(absf(index - (_spots.size() - 1) / 2.0)) * WAVE_TICKS


## Uma poeira por casa, rente ao chão e atrás das estacas.
func _raise_dust() -> void:
	for middle: Vector2 in _tiles():
		var at := global_position + middle
		OneShot.spawn(self, Chapter.theme_under(self, at).rubble, &"low", at, false)


## O meio de cada casa da soleira, a partir da origem.
func _tiles() -> Array[Vector2]:
	var middles: Array[Vector2] = []
	var step := (Vector2.DOWN if sideways else Vector2.RIGHT) * ChapterMap.TILE
	for tile: int in roundi((size.y if sideways else size.x) / ChapterMap.TILE):
		middles.append(Vector2.ONE * ChapterMap.TILE / 2.0 + step * tile)
	return middles


## A soleira, com o buraco de cada estaca. A recolhida mostra a ponta nele.
func _draw() -> void:
	var plate := SILL.frame(&"side" if sideways else &"front", 0)
	var tiles := _tiles()
	for tile: int in tiles.size():
		SILL.draw(self, plate + _part(tile, tiles.size()), tiles[tile])
	var hole := SILL.frame(_style(), 0)
	for index: int in _spots.size():
		SILL.draw(self, hole + int(_is_buried(index)), _spots[index])


## O pedaço da soleira em cada casa: inteira, o começo, o meio ou o fim.
static func _part(tile: int, tiles: int) -> int:
	if tiles == 1:
		return 0
	if tile == 0:
		return 1
	return 3 if tile == tiles - 1 else 2


## Começo do nome dos desenhos deste tipo de grade.
func _style() -> StringName:
	return &"gate"
