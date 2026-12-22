class_name Debris
extends Node2D
## Pedaços de uma parede que uma explosão abriu: voam para longe do estouro,
## giram, quicam e param no chão, e a poeira sobe e se desfaz. É só desenho, sem
## efeito no jogo. Fica dentro da parede, e não nos efeitos do chão, para o
## entulho não sumir quando o jogador atravessa a passagem e a sala troca.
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

var _sheet: SpriteSheet
## Área por onde os pedaços podem passar: a passagem e um pouco além dela.
var _bounds := Rect2()
var _pieces: Array[Piece] = []
var _puffs: Array[Puff] = []
var _dust: Node2D
var _air: Node2D


## Um pedaço. A posição é a do pé dele no chão, a partir do canto da parede, e
## height, a altura no ar.
class Piece:
	## Primeiro quadro da volta dele na folha.
	var first := 0
	var at := Vector2.ZERO
	var speed := Vector2.ZERO
	var height := 0.0
	var rise := 0.0
	var turn := 0.0
	var spin := 0.0
	var crumbles := false
	var resting := false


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


func _ready() -> void:
	_dust = _layer(DUST_LAYER, _draw_dust)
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


func _piece(clip: StringName) -> Piece:
	var data: PackedInt32Array = _sheet.clips[clip]
	var piece := Piece.new()
	piece.first = data[0] + randi_range(0, data[1] / TURNS - 1) * TURNS
	piece.turn = randf() * TURNS
	piece.spin = randf_range(0.14, 0.42) * (1.0 if randf() < 0.5 else -1.0)
	return piece


## As primeiras nuvens cobrem a parede na hora em que ela some, e as outras
## saem um pouco depois, mais longe.
func _puff(size: Vector2, push: Vector2, order: int) -> void:
	var puff := Puff.new()
	var late := order % PUFFS
	puff.clip = &"dust_0" if randf() < 0.5 else &"dust_1"
	puff.flipped = randf() < 0.5
	puff.at = Vector2(randf(), randf()) * size + push * 9.0 * late
	puff.speed = (push if randf() < 0.65 else -push) * randf_range(0.1, 0.6)
	puff.born = Clock.tick + late * 4
	_puffs.append(puff)


func _physics_process(_delta: float) -> void:
	var moving := false
	# Pelo número: o pedaço grande que cai acrescenta outros à lista.
	for i: int in _pieces.size():
		if not _pieces[i].resting:
			moving = true
			_move(_pieces[i])
	for puff: Puff in _puffs:
		puff.at += puff.speed
	var hazy := _puffs.any(
		func(puff: Puff) -> bool: return Clock.tick - puff.born < _sheet.duration(puff.clip)
	)
	if not moving and not hazy:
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
	# A beira da passagem devolve o pedaço, que não atravessa a parede vizinha.
	var inside := piece.at.clamp(_bounds.position, _bounds.end)
	if inside.x != piece.at.x:
		piece.speed.x *= -0.4
	if inside.y != piece.at.y:
		piece.speed.y *= -0.4
	piece.at = inside
	if piece.height > 0.0:
		return
	piece.height = 0.0
	if piece.crumbles:
		_crumble(piece)
	piece.resting = piece.rise > -REST_SPEED
	piece.rise *= -BOUNCE
	piece.speed *= DRAG
	piece.spin *= DRAG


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
	piece.first = _piece(&"mid").first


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
		if age >= 0 and age < _sheet.duration(puff.clip):
			var frame := _sheet.frame(puff.clip, age)
			_sheet.draw(_dust, frame, ArtTexture.pixel(puff.at), puff.flipped)
