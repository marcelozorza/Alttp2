class_name SwitchDoor
extends Obstacle
## Grade: uma fila de estacas de ferro que sobem do chão pelos buracos de uma soleira.
## Cada estaca é um objeto de pé (obstacles/block_part.gd), e por isso a grade tem a
## perspectiva certa numa passagem de frente e numa lateral, de qualquer comprimento.
##
## Nenhuma ferramenta a abre: qualquer golpe só a faz tremer. Ela abre enquanto um
## interruptor da mesma sala estiver pressionado, e de vez quando um bloco pesado trava
## num interruptor. Ao abrir, as estacas descem, e no buraco sobra a ponta de cada uma.
## Nos dois sentidos as estacas clareiam, o aro dos buracos arde e a luz bate no chão, na cor
## do que a moveu, e dali vem um fio de centelhas (mechanics/spark_thread.gd).
## Fechando com alguém na passagem, elas esperam só com a ponta de fora, batendo de vez em
## quando (warn), e a grade só volta a ser sólida quando a passagem esvazia, para não prender
## ninguém.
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
## Força do clarão das estacas quando a grade se move, e os ticks em que ele dura, em que o aro
## dos buracos arde e em que ele ainda está morno.
const FLASH := 0.85
const FLASH_TICKS := 10.0
const HOT_TICKS := 14
const WARM_TICKS := 34
## Quanto a luz da grade que se move passa das pontas dela, em pixels.
const GLOW_REACH := 60.0
## Os quadros da subida que o aviso mostra, um por tick: a ponta das estacas dá um salto curto e
## volta ao buraco.
const PEEK: Array[int] = [1, 2, 2, 2, 2, 1, 1, 0, 0]
## Ticks entre dois avisos da grade que espera a passagem esvaziar, e os ticks em que ainda se
## ouve cada um: a que um bloco segura aberta não pode bater para sempre.
const KNOCK_TICKS := 30
const KNOCK_HEARD := 300
## Altura da cabeça das estacas, aonde o fio de centelhas chega.
const HEAD_HEIGHT := 14.0
## O tick em que se move a grade, ou se acende a lâmpada dela, que ainda espera a câmera.
const LATER := 1 << 40

var open := false
## Ligado, a passagem corre de leste a oeste, e a fila de estacas, de norte a sul.
var sideways := false

## O meio da base de cada estaca, a partir da origem.
var _spots := PackedVector2Array()
var _posts: Array[BlockPart] = []
## Os ticks do movimento que cada estaca pula quando a grade inverte no meio do caminho.
var _skips := PackedInt32Array()
var _passage := RectangleShape2D.new()
var _move_tick := -1000
var _stir_tick := -1000
var _warn_tick := -1000
## No aviso em curso, a ponta das estacas salta.
var _peeks := false
var _closing := false


func _ready() -> void:
	super()
	var long := size.y if sideways else size.x
	var count := ceili(long / ChapterMap.TILE * (SIDE_POSTS if sideways else POSTS))
	for index: int in count:
		var along := long * (index + 0.5) / count
		var spot := Vector2(size.x / 2.0, along) if sideways else Vector2(along, size.y / 2.0)
		_spots.append(ArtTexture.pixel(spot))
	_skips.resize(count)
	_passage.size = size - Vector2(OCCUPIED_MARGIN, OCCUPIED_MARGIN) * 2.0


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
## a visita aberta. causes são os lugares do que a moveu, de onde sai o fio de centelhas.
func set_open(value: bool, silently := false, causes := PackedVector2Array()) -> void:
	if value == open:
		return
	var heights := range(_skips.size()).map(_height)
	open = value
	_closing = not open
	if open:
		_shape.set_deferred("disabled", true)
	if silently:
		_move_tick = -1000
	else:
		_move_tick = Clock.tick
		for index: int in _skips.size():
			_skips[index] = _skip_to(index, heights[index])
		if open:
			Sfx.play(&"fence_down", self, size)
		_stir()
	for cause: Vector2 in causes:
		SparkThread.run(self, cause, middle() - Vector2(0.0, HEAD_HEIGHT), _style())
	_pose_posts()


## A grade que acaba de abrir em silêncio segue de pé para quem joga, à espera da câmera
## (world/chapter/door_reveal.gd). A passagem já está livre.
func stand_by() -> void:
	if open:
		_move_tick = LATER
	_pose_posts()


## Verdadeiro para a que espera a câmera.
func is_waiting() -> bool:
	return open and _move_tick == LATER


## Mostra agora o que esperava: a grade desce.
func come_down() -> void:
	if not is_waiting():
		return
	_move_tick = Clock.tick
	_skips.fill(0)
	Sfx.play(&"fence_down", self, size)
	_stir()
	_pose_posts()


## Um tick do movimento com o relógio do jogo parado.
func advance() -> void:
	_move_tick -= 1
	_stir_tick -= 1
	_pose_posts()


## Avisa que vai fechar: o aro dos buracos pisca e, com last, a ponta das estacas salta neles e a
## luz bate no chão. Assim a grade de tempo conta as marcas da placa, e a que não consegue subir
## mostra a quem está em cima dela que quer fechar.
func warn(last: bool) -> void:
	_warn_tick = Clock.tick
	_peeks = last
	if last:
		_glow(PEEK.size() * 2)
		if not _closing or Clock.tick - _stir_tick < KNOCK_HEARD:
			Sfx.play(&"fence_knock", self, size)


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
			_skips.fill(0)
			if _is_on_screen() and Clock.tick - maxi(_stir_tick, _warn_tick) >= KNOCK_TICKS:
				warn(true)
		else:
			_closing = false
			# Em silêncio, a grade já está de pé há muito tempo.
			if Clock.tick - _move_tick <= 1:
				Sfx.play(&"fence_up", self, size)
				# A que esperou a passagem esvaziar acende de novo ao subir.
				if Clock.tick - _stir_tick > 1:
					_stir()
			# Adiado, como o abrir: a grade que abre e fecha no mesmo tick acaba sólida.
			_shape.set_deferred("disabled", false)
	var moved := Clock.tick - _move_tick
	if _is_moving() or Clock.tick - _shake_tick <= BlockArt.SHAKE_TICKS:
		_pose_posts()
	# As estacas levantam a poeira ao sair do chão e ao bater no fundo do buraco.
	var landing := FENCE.duration(_clip()) if open else WAVE_TICKS
	if moved == landing and not _closing and _is_on_screen():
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
	return not Probe.new(_passage, global_position + size / 2.0, [get_rid()]).is_clear(self)


## As estacas ainda andam, ou o aro dos buracos ainda esfria.
func _is_moving() -> bool:
	return (
		Clock.tick - _move_tick <= travel_ticks()
		or Clock.tick - _stir_tick <= WARM_TICKS
		or Clock.tick - _warn_tick <= PEEK.size()
	)


func _is_warning() -> bool:
	return Clock.tick - _warn_tick < PEEK.size()


## A grade se move: acende as estacas, os buracos e o chão em volta.
func _stir() -> void:
	_stir_tick = Clock.tick
	_glow(WARM_TICKS)


## A luz dela bate no chão por alguns ticks.
func _glow(ticks: int) -> void:
	if _is_on_screen():
		Lighting.burst(middle(), maxf(size.x, size.y) / 2.0 + GLOW_REACH, _light(), ticks)


## Um guizo pode mover as grades da dungeon inteira, e só as da tela têm luz e poeira.
func _is_on_screen() -> bool:
	return Stage.view_of(self).grow(GLOW_REACH).intersects(Rect2(global_position, size))


## O meio da grade, no chão.
func middle() -> Vector2:
	return global_position + size / 2.0


## Ticks que a câmera fica diante dela depois de come_down.
func show_ticks() -> int:
	return travel_ticks()


## Ticks que a grade inteira leva para subir ou descer.
func travel_ticks() -> int:
	return FENCE.duration(_clip()) + _delay(0)


func _clip() -> StringName:
	return StringName(_style() + ("_down" if open else "_up"))


## Põe cada estaca na altura do momento.
func _pose_posts() -> void:
	var flash := 0.0
	if _is_on_screen():
		flash = FLASH * maxf(1.0 - (Clock.tick - _stir_tick) / FLASH_TICKS, 0.0)
	for index: int in _posts.size():
		var frame := BlockPart.GONE
		if _peeks and _is_warning() and (_closing or _is_buried(index)):
			frame = FENCE.frame(StringName(_style() + "_up"), PEEK[Clock.tick - _warn_tick])
		elif not _is_buried(index):
			frame = FENCE.frame(_clip(), _elapsed(index))
		_posts[index].pose(frame, _shake_offset())
		_posts[index].flash(Color(_light(), flash))
	queue_redraw()


## Verdadeiro para a estaca que já desceu inteira.
func _is_buried(index: int) -> bool:
	return open and _elapsed(index) >= FENCE.duration(_clip())


## Ticks desde que a estaca começou a andar.
func _elapsed(index: int) -> int:
	return Clock.tick - _move_tick - _delay(index) + _skips[index]


## A altura da estaca agora, em pixels.
func _height(index: int) -> float:
	return 0.0 if _is_buried(index) else _height_at(_elapsed(index))


func _height_at(tick: int) -> float:
	return -FENCE.bounds(FENCE.frame(_clip(), tick)).position.y


## Quantos ticks do movimento novo a estaca pula para seguir da altura em que estava. A que
## parte do repouso não pula nenhum e espera a vez dela.
func _skip_to(index: int, height: float) -> int:
	var nearest := 0
	for tick: int in FENCE.duration(_clip()):
		if absf(_height_at(tick) - height) < absf(_height_at(nearest) - height):
			nearest = tick
	return nearest + _delay(index) if nearest else 0


## As estacas do meio andam primeiro.
func _delay(index: int) -> int:
	return int(absf(index - (_spots.size() - 1) / 2.0)) * WAVE_TICKS


## Uma poeira por casa, rente ao chão e atrás das estacas, do meio para as pontas como elas.
func _raise_dust() -> void:
	var tiles := _tiles()
	for tile: int in tiles.size():
		var at := global_position + tiles[tile]
		var wait := roundi(absf(tile - (tiles.size() - 1) / 2.0) * POSTS * WAVE_TICKS)
		OneShot.spawn(self, Chapter.theme_under(self, at).rubble, &"low", at, false, wait)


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
	var hole := SILL.frame(_style(), 0) + _heat() * 2
	for index: int in _spots.size():
		SILL.draw(self, hole + int(_is_buried(index)), _spots[index])


## Quanto o aro dos buracos arde: 2 logo que a grade se move, 1 enquanto esfria e 0 em repouso.
func _heat() -> int:
	var since := Clock.tick - _stir_tick
	if since < HOT_TICKS or _is_warning():
		return 2
	return int(since < WARM_TICKS)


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


## A cor do que a move: o ouro do interruptor aceso.
func _light() -> Color:
	return Lighting.GOLD
