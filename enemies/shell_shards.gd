class_name ShellShards
extends Node2D
## Os cacos da casca de um chefe. Ela parte, e eles saltam do corpo, quicam uma vez e ficam no
## chão enquanto ele está aberto. No último segundo, quando a casca pisca, tremem. Nos últimos
## ticks, correm para o corpo e somem nele no tick em que ela fecha. Se o chefe morre aberto,
## viram pó quando o último estouro o leva.
##
## É só desenho: nada no jogo o lê. O lugar de cada caco sai da casa e do tick da quebra
## (world/cell_lot.gd), porque um sorteio do Godot mudaria os que vêm depois dele no jogo.
##
## Os cacos ficam na camada dos efeitos de chão, embaixo de todos, e nunca tapam o Giorgino
## nem o aviso de um golpe. Só na queda, os que vão cair na frente do chefe passam por cima
## dele. Na volta, somem atrás do corpo.

const GROUP := &"shell_shards"
const STEP_DUST := preload("res://art/step_dust.res")
## Quadros da volta de um caco no ar, na folha. O seguinte é o dele parado, na mesma pose.
const TURNS := 8
const AIR_LAYER := 51
## De que altura do corpo sai cada peça que se reconhece dele, pelo começo do nome dela na
## folha. As outras são os pedaços soltos: quantas cópias caem de cada um e o peso, de 0 a 1.
const PARTS := {"head": 0.84, "body": 0.54, "foot": 0.16}
const LOOSE := {"big": [1, 0.8], "mid": [2, 0.45], "small": [3, 0.0]}
## Ticks do voo, de quem sai do pé dele e de quem sai da cabeça, e do quique. É o passo em que
## os pedaços caem no som da quebra (tools/sfx.py).
const FLIGHT := Vector2(11.0, 25.0)
const HOP_TICKS := 9
## Altura do quique e do arco do voo, em pixels, e a parte do caminho que fica para o quique.
const HOP := 5.0
const ARC := 16.0
const HOP_SHARE := 0.14
## Até onde os cacos vão, para os lados. Para a frente e para o fundo, um tanto disso.
const REACH := Vector2(54.0, 96.0)
const DEPTH := 0.56
## Folga entre um caco e a parede.
const WALL_GAP := 9.0
## Meia largura de um caco no chão, do miúdo à peça inteira. Um não cai em cima do outro, e
## quem não acha lugar livre tenta outro, tantas vezes.
const RADIUS := Vector2(3.0, 13.0)
const TRIES := 6
## Ticks da volta para o corpo, e a parte dela em que cada um ainda espera a sua vez.
const RETURN_TICKS := 12
const RETURN_STAGGER := 0.42
## Nuvens de pó em roda do corpo e lascas miúdas que voam delas, com os ticks das lascas.
const PUFFS := 9
const FLECKS := 16
const FLECK_TICKS := 13
## Quanto a onda do último estouro anda por tick. Ela desfaz cada caco ao passar por ele, e
## nenhum espera mais do que isto.
const WAVE_STEP := 6.0
const WAVE_TICKS := 18

var _who: Boss
var _sheet: SpriteSheet
var _born_tick := 0
var _shards: Array[Shard] = []
## A parte do corpo de que a casca saiu, a partir dos pés.
var _body := Rect2()
var _salt := 0
var _settle_ticks := 0
var _dust_clip := &""
## Tick em que a casca fecha antes da hora, e os ticks da volta. Sem isso, quem diz é o chefe.
var _closing_tick := -1
var _window := RETURN_TICKS
var _death_tick := -1
var _air := Node2D.new()


## Um caco. Os lugares são no chão, a partir do nó, que fica onde o chefe estava.
class Shard:
	## Primeiro quadro dele na folha.
	var first := 0
	var heavy := false
	var radius := 0.0
	## De onde sai: o lado, em pixels, e a altura.
	var start := 0.0
	var height := 0.0
	## Onde toca o chão pela primeira vez, onde para e em quantos ticks chega ao primeiro.
	var landing := Vector2.ZERO
	var rest := Vector2.ZERO
	var flight := 0
	var spins := 0.0
	## A vez dele na volta, de 0 a 1.
	var turn := 0.0


## Parte a casca de who, com a folha dos cacos dela. Quem não tem a folha não larga nenhum.
static func scatter(who: Boss, sheet: SpriteSheet) -> void:
	if not sheet:
		return
	var shards := ShellShards.new()
	shards._who = who
	shards._sheet = sheet
	shards._body = who.art.bounds()
	shards._body.position.y += who.art.position.y - who.art.lift
	var layer := FloorEffects.of(who)
	layer.add_child(shards)
	# Embaixo da onda, das lâminas e de tudo o que avisa um golpe.
	layer.move_child(shards, 0)
	shards.global_position = who.global_position
	shards._throw_all()


## Tira do jogo os cacos que houver, quando a luta recomeça.
static func clear(tree: SceneTree) -> void:
	tree.call_group(GROUP, &"queue_free")


func _ready() -> void:
	add_to_group(GROUP)
	_born_tick = Clock.tick
	_air.z_as_relative = false
	_air.z_index = AIR_LAYER
	_air.draw.connect(_draw_air)
	add_child(_air)


## A casca já fechou, antes da hora: os cacos voltam um a um, em tantos ticks.
func recall(ticks: int) -> void:
	_closing_tick = Clock.tick + ticks
	_window = ticks


## O chefe morreu aberto. Os que já correm para ele acabam de chegar.
func crumble() -> void:
	var left := _left()
	if left <= _window:
		_closing_tick = Clock.tick + left
	else:
		_death_tick = Clock.tick


func _physics_process(_delta: float) -> void:
	var left := _left()
	if left <= 0 or _has_crumbled():
		queue_free()
		return
	var age := Clock.tick - _born_tick
	# Parados no chão, eles não se desenham de novo.
	if age <= _settle_ticks or left <= _trembling_ticks() or _death_tick >= 0:
		queue_redraw()
		_air.queue_redraw()


## Ticks que faltam para a casca fechar. Com o chefe morto, ela não fecha mais.
func _left() -> int:
	if not is_instance_valid(_who):
		return 0
	if _death_tick >= 0:
		return SpriteSheet.ENDLESS
	return _closing_tick - Clock.tick if _closing_tick >= 0 else _who.shell_ticks_left()


func _trembling_ticks() -> int:
	return GameMath.ticks(Boss.REGROW_WARNING_TIME)


func _has_crumbled() -> bool:
	return _death_tick >= 0 and Clock.tick - _death_tick > BossFall.LAST_BLAST * 2


# --- A quebra ---------------------------------------------------------------


## As peças que se reconhecem caem à vista, uma de cada lado e na frente dele, e as soltas, em
## roda delas.
func _throw_all() -> void:
	_salt = Clock.tick
	_dust_clip = StringName(Chapter.theme_under(self, global_position).name)
	var mirror := 1.0 if _lot(0) < 0.5 else -1.0
	var whole := 0
	var loose := 0
	for clip: StringName in _sheet.clips:
		var part := clip.get_slice("_", 0)
		if PARTS.has(part):
			var side := mirror if whole % 2 == 0 else -mirror
			var way := Vector2(side, 0.66 - 0.5 * (whole / 2)).normalized()
			way = way.rotated((_lot(whole + 2) - 0.5) * 0.4)
			_throw(clip, _floor_at(way, 0.4), 1.0, PARTS[part])
			whole += 1
		for copy: int in LOOSE.get(part, [0])[0]:
			loose += 1
			var weight: float = LOOSE[part][1]
			_throw(clip, _free_spot(loose, weight), weight, lerpf(0.25, 0.85, _lot(loose + 40)))
	# Os da frente cobrem os do fundo.
	_shards.sort_custom(func(one: Shard, other: Shard) -> bool: return one.rest.y < other.rest.y)
	for shard: Shard in _shards:
		_settle_ticks = maxi(_settle_ticks, shard.flight + HOP_TICKS)
	# A poeira do último a cair.
	_settle_ticks += STEP_DUST.duration(_dust_clip)


## Um caco que para em rest. weight vai do miúdo, 0, à peça inteira, 1, e height é de que
## altura do corpo ele sai.
func _throw(clip: StringName, rest: Vector2, weight: float, height: float) -> void:
	var shard := Shard.new()
	var order := _shards.size()
	shard.first = (_sheet.clips[clip] as PackedInt32Array)[0]
	shard.heavy = weight > 0.6
	shard.radius = lerpf(RADIUS.x, RADIUS.y, weight)
	shard.height = -_body.position.y * height
	shard.start = rest.x / REACH.y * _body.size.x * 0.4
	shard.rest = rest
	shard.landing = rest.lerp(Vector2(shard.start, 0.0), HOP_SHARE)
	shard.flight = roundi(remap(height, PARTS["foot"], PARTS["head"], FLIGHT.x, FLIGHT.y))
	shard.spins = lerpf(2.6, 1.2, weight) * (1.0 if _lot(order + 80) < 0.5 else -1.0)
	shard.turn = clampf(weight * 0.8 + 0.2 * _lot(order + 100), 0.0, 1.0)
	_shards.append(shard)


## O lugar de um pedaço solto, sem outro caco embaixo. Poucos caem atrás do chefe, onde o corpo
## os taparia.
func _free_spot(order: int, weight: float) -> Vector2:
	var radius := lerpf(RADIUS.x, RADIUS.y, weight)
	var spot := Vector2.ZERO
	for attempt: int in TRIES:
		# A razão áurea espalha por igual qualquer quantidade.
		var turn := fposmod(_lot(1) + (order + attempt * 5) * 0.618, 1.0)
		var way := Vector2.from_angle(PI * (0.5 + 1.6 * (turn - 0.5)))
		spot = _floor_at(way, _lot(order + attempt * 29 + 20))
		if _shards.all(_is_clear_of.bind(spot, radius)):
			break
	return spot


func _is_clear_of(shard: Shard, spot: Vector2, radius: float) -> bool:
	return shard.rest.distance_to(spot) > shard.radius + radius


## Um ponto do chão para o lado de way, tão longe quanto far diz, de 0 a 1. Ele encurta até
## caber na sala e cair em cima do piso.
func _floor_at(way: Vector2, far: float) -> Vector2:
	var chapter := Chapter.find(get_tree())
	var spot := way * Vector2(1.0, DEPTH) * lerpf(REACH.x, REACH.y, far)
	for share: float in [1.0, 0.8, 0.6, 0.4]:
		var point := global_position + spot * share
		if _who.arena.has_area():
			var inside := _who.arena.grow(-WALL_GAP)
			point = point.clamp(inside.position, inside.end)
		if not chapter or chapter.map.is_plain(ChapterMap.cell_of(point)):
			return point - global_position
	return Vector2.ZERO


## De 0 a 1, pela casa e pelo tick da quebra e por um sal.
func _lot(salt: int) -> float:
	var cell := ChapterMap.cell_of(global_position)
	return CellLot.chance(cell + Vector2i(_salt % 997, 0), salt) / 100.0


# --- O desenho --------------------------------------------------------------


func _draw() -> void:
	var age := Clock.tick - _born_tick
	if age < _settle_ticks:
		_draw_burst(age)
	var left := _left()
	for shard: Shard in _shards:
		if shard.heavy and age < shard.flight:
			GroundShadow.draw(self, _spot(shard, age), _sheet.painted[shard.first].size.x)
	for shard: Shard in _shards:
		if shard.heavy and age >= shard.flight:
			var life := age - shard.flight
			if life < STEP_DUST.duration(_dust_clip):
				STEP_DUST.draw(
					self, STEP_DUST.frame(_dust_clip, life), ArtTexture.pixel(shard.landing)
				)
	_draw_shards(self, age, left, false)


func _draw_air() -> void:
	var age := Clock.tick - _born_tick
	if age < FLECK_TICKS:
		_draw_flecks(age)
	_draw_shards(_air, age, _left(), true)


## O pó da casca, em roda do corpo e por trás dele.
func _draw_burst(age: int) -> void:
	var middle := _body.get_center()
	for index: int in PUFFS:
		var clip := &"dust_%d" % (index % 2)
		var life := age - index % 3
		if life < 0 or life >= _sheet.duration(clip):
			continue
		var out := 1.0 - pow(1.0 - float(life) / _sheet.duration(clip), 2.0)
		var way := Vector2.from_angle(TAU * (index + _lot(index + 120)) / PUFFS)
		var at := middle + way * _body.size * (0.30 + 0.30 * out)
		_sheet.draw(self, _sheet.frame(clip, life), ArtTexture.pixel(at), index % 4 > 1)


## Um anel curto de lascas, que sai do corpo e se apaga.
func _draw_flecks(age: int) -> void:
	var out := 1.0 - pow(1.0 - float(age) / FLECK_TICKS, 2.0)
	for index: int in FLECKS:
		if age > FLECK_TICKS - 5 + index % 5:
			continue
		var way := Vector2.from_angle(TAU * (index + 0.8 * _lot(index + 140)) / FLECKS)
		var at := _body.get_center() + way * _body.size * (0.34 + (0.40 + 0.1 * (index % 3)) * out)
		at.y += 0.05 * age * age
		_sheet.draw(
			_air, _sheet.frame(&"fleck_%d" % (index % 2), age + index), ArtTexture.pixel(at)
		)


## Os cacos de uma das camadas. A de cima leva os que caem na frente do chefe.
func _draw_shards(canvas: Node2D, age: int, left: int, above: bool) -> void:
	for index: int in _shards.size():
		var shard := _shards[index]
		var back := _return_share(shard, left)
		var flying := age < shard.flight + HOP_TICKS
		if back >= 1.0 or above != (flying and shard.rest.y > 0.0):
			continue
		if back > 0.0:
			_draw_return(canvas, shard, back)
		elif _death_tick >= 0 and _draw_crumbling(canvas, shard, index):
			continue
		elif flying:
			_draw_flight(canvas, shard, age)
		else:
			var at := shard.rest + _tremble(index, left)
			_sheet.draw(canvas, shard.first + TURNS, ArtTexture.pixel(at))


## Onde o caco está no chão, embaixo do voo dele.
func _spot(shard: Shard, age: int) -> Vector2:
	var gone := clampf(float(age) / shard.flight, 0.0, 1.0)
	return Vector2(shard.start, 0.0).lerp(shard.landing, 1.0 - pow(1.0 - gone, 1.5))


func _draw_flight(canvas: Node2D, shard: Shard, age: int) -> void:
	var at := _spot(shard, age)
	var gone := float(age) / shard.flight
	var lift := shard.height * (1.0 - gone * gone) + 4.0 * ARC * gone * (1.0 - gone)
	if gone >= 1.0:
		var hopped := float(age - shard.flight) / HOP_TICKS
		at = shard.landing.lerp(shard.rest, hopped)
		lift = 4.0 * HOP * hopped * (1.0 - hopped)
	# A volta acaba na pose em que ele fica parado.
	var whole := 1.0 - float(age) / (shard.flight + HOP_TICKS)
	var step := posmod(roundi(TURNS * shard.spins * whole), TURNS)
	_sheet.draw(canvas, shard.first + step, ArtTexture.pixel(at - Vector2(0.0, lift)))


## Quanto do caminho de volta o caco já andou.
func _return_share(shard: Shard, left: int) -> float:
	if left > _window:
		return 0.0
	var gone := 1.0 - float(left) / _window
	return clampf((gone - shard.turn * RETURN_STAGGER) / (1.0 - RETURN_STAGGER), 0.0, 1.0)


## Ele corre para onde o chefe está agora, cada vez mais depressa, e sobe até a altura de que
## saiu.
func _draw_return(canvas: Node2D, shard: Shard, back: float) -> void:
	var home := _who.global_position - global_position + Vector2(shard.start * 0.5, 0.0)
	var at := shard.rest.lerp(home, back * back)
	var lift := shard.height * back
	var step := posmod(roundi(TURNS * shard.spins * back), TURNS)
	_sheet.draw(canvas, shard.first + step, ArtTexture.pixel(at - Vector2(0.0, lift)))


## O tremor do último segundo, um pixel de arte, cada caco no ritmo dele.
func _tremble(index: int, left: int) -> Vector2:
	if left > _trembling_ticks():
		return Vector2.ZERO
	var beat := posmod(left + index * 3, 6)
	return Vector2([1.0, 0.0, -1.0][beat / 2], -1.0 if beat < 2 else 0.0) * ArtTexture.PIXEL


## A onda do último estouro passa e deixa só o pó dele. Diz se já passou.
func _draw_crumbling(canvas: Node2D, shard: Shard, index: int) -> bool:
	var away := (_who.global_position - global_position).distance_to(shard.rest)
	var wait := BossFall.LAST_BLAST + mini(int(away / WAVE_STEP), WAVE_TICKS)
	var life := Clock.tick - _death_tick - wait
	if life < 0:
		return false
	var clip := &"dust_%d" % (index % 2)
	if shard.heavy and life < _sheet.duration(clip):
		_sheet.draw(canvas, _sheet.frame(clip, life), ArtTexture.pixel(shard.rest))
	return true
