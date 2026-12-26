class_name Debris
extends Node2D
## Pedaços que voam, giram, quicam e param no chão, com a poeira que sobe e se
## desfaz. É só desenho, sem efeito no jogo.
##
## Os de uma parede que uma explosão abriu (burst) ficam dentro dela, e não nos
## efeitos do chão, para o entulho não sumir quando o jogador atravessa a
## passagem e a sala troca. Os miúdos dela e tudo o que um golpe arranca do piso
## (spout) somem pouco depois de parar.
##
## O pedaço no chão fica por baixo dos personagens. No ar, por cima deles e da
## bola de fogo. A poeira fica entre os personagens e a bola de fogo.

const GRAVITY := 0.26
## O que sobra da velocidade a cada tick no ar: o pedaço sai rápido e perde força
## no caminho, e pousa espalhado.
const AIR_DRAG := 0.94
## Quanto da velocidade sobra depois de cada quique, para cima e para o lado.
const BOUNCE := 0.36
const DRAG := 0.55
## Abaixo desta velocidade de queda, o pedaço para em vez de quicar.
const REST_SPEED := 0.9
const DUST_LAYER := 49
const AIR_LAYER := 51
## Altura em que o pedaço passa para a frente dos personagens.
const AIR_HEIGHT := 5.0
## Quadros de uma volta inteira de um pedaço.
const TURNS := 8
## Pedaços por casa da parede.
const COUNTS := {&"big": 3, &"mid": 5, &"small": 9}
## Pedaços pequenos em que um grande se parte ao cair.
const CRUMBS := 3
const PUFFS := 3
## Até onde os pedaços vão, contado da borda da parede, em pixels.
const REACH := 48.0
## Ticks que um pedaço solto ou miúdo fica parado antes de encolher e antes de sumir.
const SHRINK_TICKS := 40
const LINGER_TICKS := 70

var _sheet: SpriteSheet
## Área por onde os pedaços podem passar: a passagem e um pouco além dela. Sem
## área, eles vão para qualquer lado.
var _bounds := Rect2()
## Mapa em que os pedaços soltos caem: o que passa da beira some no buraco.
var _map: ChapterMap
var _passing := false
var _veil := true
var _pieces: Array[Piece] = []
var _puffs: Array[Puff] = []
var _dust: Node2D
var _air: Node2D


## Um pedaço. A posição é a do pé dele no chão, a partir do canto da parede, e
## height, a altura no ar.
class Piece:
	## A sequência dele na folha e, nela, o primeiro quadro da volta que ele dá.
	var clip := &""
	var first := 0
	var at := Vector2.ZERO
	var speed := Vector2.ZERO
	var height := 0.0
	var rise := 0.0
	var turn := 0.0
	var spin := 0.0
	var crumbles := false
	var resting := false
	## Ticks parado no chão, só dos que somem.
	var still := 0
	var gone := false


## Uma nuvem de poeira, que nasce no tick born.
class Puff:
	var clip := &""
	var at := Vector2.ZERO
	var speed := Vector2.ZERO
	var born := 0
	var flipped := false


## Parte a parede de size pixels que tem o canto no nó wall. push é o sentido
## em que a explosão empurra, ao longo da passagem.
static func burst(wall: Node2D, sheet: SpriteSheet, size: Vector2, push: Vector2) -> void:
	var debris := Debris.new()
	debris._sheet = sheet
	var margin := push.abs() * REACH
	debris._bounds = Rect2(-margin, size + margin * 2.0)
	var tiles := int(size.x * size.y / (ChapterMap.TILE * ChapterMap.TILE))
	for clip: StringName in COUNTS:
		for i: int in COUNTS[clip] * tiles:
			debris._throw(clip, size, push)
	if sheet.clips.has(&"dust_0"):
		for i: int in PUFFS * tiles:
			debris._puff(size, push, i)
	wall.add_child(debris)


## Joga pedaços do piso da sala, na camada dos efeitos do chão, de um ponto para
## todo lado. counts diz quantos de cada tamanho, puffs, quantas nuvens de
## poeira, e force, a força do estouro. Com height, o estouro é numa parede, a
## essa altura do chão, e os pedaços são dela. Com veil, a poeira cobre quem está
## ali. Sem, ela sobe por trás.
static func spout(
	near: Node2D,
	at: Vector2,
	counts: Dictionary,
	puffs: int,
	force := 1.0,
	height := 0.0,
	veil := true
) -> void:
	var debris := Debris.new()
	debris._passing = true
	debris._veil = veil
	var chapter := Chapter.find(near.get_tree())
	if chapter:
		debris._map = chapter.map
	var theme := Chapter.theme_under(near, at)
	debris._sheet = theme.breach if height > 0.0 else theme.rubble
	for clip: StringName in counts:
		for i: int in counts[clip]:
			debris._toss(clip, force, height)
	for i: int in puffs:
		var way := Vector2.from_angle(TAU * (i + randf()) / puffs) * Vector2(1.0, 0.6)
		var from := way * 16.0 * force - Vector2(0.0, height)
		debris._add_puff(from, way * randf_range(0.3, 0.8) * force, 0)
	FloorEffects.of(near).add_child(debris)
	debris.global_position = at


func _ready() -> void:
	_dust = _layer(DUST_LAYER if _veil else 0, _draw_dust)
	_air = _layer(AIR_LAYER, _draw_air)


func _layer(depth: int, painter: Callable) -> Node2D:
	var layer := Node2D.new()
	layer.z_as_relative = false
	layer.z_index = depth
	layer.draw.connect(painter)
	add_child(layer)
	return layer


## Lança um pedaço de um ponto qualquer da parede. A maioria vai no sentido da
## explosão, e o resto volta.
func _throw(clip: StringName, size: Vector2, push: Vector2) -> void:
	var way := push if randf() < 0.68 else -push
	var piece := _piece(clip)
	piece.at = Vector2(randf(), randf()) * size
	piece.speed = way * randf_range(0.6, 3.6) + way.orthogonal() * randf_range(-0.8, 0.8)
	piece.height = randf_range(2.0, 24.0)
	piece.rise = randf_range(1.2, 3.8)
	piece.crumbles = clip == &"big"
	_pieces.append(piece)


## Joga um pedaço solto da origem.
func _toss(clip: StringName, force: float, height: float) -> void:
	var piece := _piece(clip)
	var way := Vector2.from_angle(randf() * TAU) * Vector2(1.0, 0.6)
	piece.at = way * randf_range(2.0, 20.0) * force
	piece.speed = way * randf_range(0.6, 2.8) * force
	piece.height = randf_range(0.0, 2.0) * height
	piece.rise = randf_range(1.8, 4.6) * force
	_pieces.append(piece)


func _piece(clip: StringName) -> Piece:
	var data: PackedInt32Array = _sheet.clips[clip]
	var piece := Piece.new()
	piece.clip = clip
	piece.first = data[0] + randi_range(0, data[1] / TURNS - 1) * TURNS
	piece.turn = randf() * TURNS
	piece.spin = randf_range(0.14, 0.42) * (1.0 if randf() < 0.5 else -1.0)
	return piece


## As primeiras nuvens cobrem a parede na hora em que ela some, e as outras
## saem um pouco depois, mais longe.
func _puff(size: Vector2, push: Vector2, order: int) -> void:
	var late := order % PUFFS
	var at := Vector2(randf(), randf()) * size + push * 9.0 * late
	var way := push if randf() < 0.65 else -push
	_add_puff(at, way * randf_range(0.1, 0.6), late * 4)


func _add_puff(at: Vector2, speed: Vector2, late: int) -> void:
	var puff := Puff.new()
	puff.clip = &"dust_0" if randf() < 0.5 else &"dust_1"
	puff.flipped = randf() < 0.5
	puff.at = at
	puff.speed = speed
	puff.born = Clock.tick + late
	_puffs.append(puff)


func _physics_process(_delta: float) -> void:
	var moving := false
	# Pelo número: o pedaço grande que cai acrescenta outros à lista.
	for i: int in _pieces.size():
		var piece := _pieces[i]
		if not piece.resting:
			_move(piece)
		elif _passing or piece.clip == &"small":
			_fade(piece)
		else:
			continue
		moving = true
	for puff: Puff in _puffs:
		puff.at += puff.speed
	_puffs = _puffs.filter(
		func(puff: Puff) -> bool: return Clock.tick - puff.born < _sheet.duration(puff.clip)
	)
	_pieces = _pieces.filter(func(piece: Piece) -> bool: return not piece.gone)
	if not moving and _puffs.is_empty():
		if _passing:
			queue_free()
		# Só resta o entulho parado no chão.
		set_physics_process(false)
	queue_redraw()
	_dust.queue_redraw()
	_air.queue_redraw()


func _move(piece: Piece) -> void:
	piece.rise -= GRAVITY
	piece.height += piece.rise
	piece.turn += piece.spin
	piece.at += piece.speed
	piece.speed *= AIR_DRAG
	if _bounds.has_area():
		_keep_inside(piece)
	if piece.height > 0.0:
		return
	piece.height = 0.0
	piece.gone = _map and not _map.is_firm(ChapterMap.cell_of(global_position + piece.at))
	if piece.crumbles:
		_crumble(piece)
	piece.resting = piece.rise > -REST_SPEED
	if piece.resting:
		_settle(piece)
	piece.rise *= -BOUNCE
	piece.speed *= DRAG
	piece.spin *= DRAG


## A beira da passagem devolve o pedaço, que não atravessa a parede vizinha.
func _keep_inside(piece: Piece) -> void:
	var inside := piece.at.clamp(_bounds.position, _bounds.end)
	if inside.x != piece.at.x:
		piece.speed.x *= -0.4
	if inside.y != piece.at.y:
		piece.speed.y *= -0.4
	piece.at = inside


## O pedaço parado troca o contorno preto e o brilho pelos tons do piso: com eles, o entulho parecia
## coisa de pegar.
func _settle(piece: Piece) -> void:
	var still := StringName(piece.clip + "_still")
	if _sheet.clips.has(still):
		piece.first += _sheet.clips[still][0] - _sheet.clips[piece.clip][0]


## O pedaço que some encolhe antes, até o menor de todos, o último da folha.
func _fade(piece: Piece) -> void:
	piece.still += 1
	if piece.still == SHRINK_TICKS:
		var data: PackedInt32Array = _sheet.clips[&"small"]
		piece.clip = &"small"
		piece.first = data[0] + data[1] - TURNS
		_settle(piece)
	piece.gone = piece.still >= LINGER_TICKS


## O pedaço grande se parte ao bater no chão, e sobra só entulho miúdo.
func _crumble(piece: Piece) -> void:
	piece.crumbles = false
	var speed := piece.speed
	for i: int in CRUMBS:
		var crumb := _piece(&"small")
		crumb.at = piece.at
		var aside := Vector2.from_angle(randf() * TAU) * randf_range(0.5, 1.4)
		crumb.speed = speed * randf_range(0.3, 0.9) + aside
		crumb.rise = randf_range(0.8, 2.0)
		_pieces.append(crumb)
	piece.clip = &"mid"
	piece.first = _piece(piece.clip).first


func _draw() -> void:
	for piece: Piece in _pieces:
		if piece.height > 0.0:
			var wide := _sheet.painted[piece.first].size.x
			GroundShadow.draw(self, piece.at, wide)
	for piece: Piece in _pieces:
		if piece.height < AIR_HEIGHT:
			_draw_piece(self, piece)


func _draw_air() -> void:
	for piece: Piece in _pieces:
		if piece.height >= AIR_HEIGHT:
			_draw_piece(_air, piece)


func _draw_piece(canvas: Node2D, piece: Piece) -> void:
	var step := posmod(int(piece.turn), TURNS)
	var at := piece.at - Vector2(0.0, piece.height)
	_sheet.draw(canvas, piece.first + step, ArtTexture.pixel(at))


func _draw_dust() -> void:
	for puff: Puff in _puffs:
		var age := Clock.tick - puff.born
		if age >= 0:
			var frame := _sheet.frame(puff.clip, age)
			_sheet.draw(_dust, frame, ArtTexture.pixel(puff.at), puff.flipped)
