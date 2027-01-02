class_name Boomerang
extends Node2D
## Frisbee. Voa reto na direção da frente até o alcance ou até bater em algo sólido, e
## volta ao Giorgino. Só um de cada vez, sem cargas. Até 2026-12-26 era um osso
## bumerangue, que Marcelo tomou por item de vida, e o nome no código ficou.
##
## Na ida, cada coisa que ele toca reage uma vez por lance:
## - o guizo das cercas (mechanics/jingle_bell.gd) troca de cor, de longe, por cima
##   de buraco e de chão de gelo;
## - o guizo de uma vez só (mechanics/door_bell.gd) abre a grade dele;
## - o inimigo comum fica atordoado, sem dano. O chefe ignora, e a pantera o rebate;
## - o caixote (objects/bone_crate.gd) quebra sem segurar o frisbee, que segue por cima
##   das tábuas e volta com o osso;
## - a placa de tempo (mechanics/timed_plate.gd) liga, como se pisada, na ida e
##   na volta, e a grade verde abre de longe (2026-12-05).
## Guizo, inimigo, chefe, parede e barreira fechada são sólidos: o frisbee bate e
## volta. Na volta ele atravessa tudo, mas ainda aciona o que não tinha tocado.
##
## O frisbee passa por cima da bomba, que é baixa, e sobe para passar por cima do gradil da
## beira do buraco (obstacles/pit_railing.gd) e da pira, acesa ou não, sem pegar fogo. Até
## 2026-12-26 ele levava o fogo de uma pira a outra, e Marcelo o tirou, porque nada no jogo
## ensinava isso.
##
## O encaixe da parede (mechanics/disc_socket.gd) segura o frisbee por alguns segundos e o
## solta, e só então ele volta.
##
## O ossinho de vida (items/bone_drop.gd) que ele encostar vem junto e cai aos
## pés do Giorgino, que o pega.
##
## A posição é a do chão. O desenho gira um pouco acima, com a sombra embaixo e, em volta da
## beira, o ar que ele puxa.

const SHEET := preload("res://art/frisbee.res")
const SPARK := preload("res://art/hit_spark.res")
## Uma luz fraca e curta devolve a cor que o escuro da sala tira dele.
const GLOW := Color(0.25, 0.24, 0.21)
const GLOW_RADIUS := 28.0
## Altura do desenho acima do chão e largura da sombra, em pixels.
const DRAW_HEIGHT := 12.0
const SHADOW_WIDTH := 22.0
## Altura em que ele passa por uma pira ou por um gradil, e a que distância deles, em pixels,
## começa a subir e já está lá em cima.
const OVER_HEIGHT := 32.0
const LIFT_FROM := 60.0
const LIFT_TO := 18.0
## Lado da área que toca as coisas, em pixels.
const TOUCH_SIZE := 12.0
## Distância do Giorgino em que o frisbee volta à mão.
const CATCH_RADIUS := 12.0
## Distância do ossinho de vida em que o frisbee o carrega.
const CARRY_RADIUS := 14.0
## Quanto atrás dele se desenha cada ossinho carregado, e que parte do caminho até lá ele anda
## por tick. No mesmo lugar, os dois se embolavam.
const TOW := 15.0
const TOW_PULL := 0.3
## Segundos no ar antes de voltar à mão de qualquer jeito.
const MAX_TIME := 6.0

## Velocidade, em pixels por segundo, na ida e na volta.
@export_range(20.0, 800.0, 1.0) var speed := 320.0
## Alcance, em pixels: seis casas.
@export_range(16.0, 640.0, 1.0) var max_distance := 192.0
## Segundos de atordoamento do inimigo comum.
@export_range(0.0, 5.0, 0.1) var stun_time := 1.5

var direction := Vector2.RIGHT
var thrower: Player

var _returning := false
## O encaixe em que ele está preso, ou null.
var _socket: DiscSocket
var _traveled := 0.0
var _born_tick := 0
## O que já reagiu neste lance: guizos, inimigos e a pantera.
var _touched: Array[Object] = []
var _carried: Array[BoneDrop] = []
var _shape := RectangleShape2D.new()


## Joga o frisbee da posição do Giorgino, na direção da frente. Um de cada vez:
## o próximo só sai depois que o anterior volta à mão.
static func throw_from(player: Player) -> void:
	if not player.get_tree().get_nodes_in_group("boomerangs").is_empty():
		return
	var disc := Boomerang.new()
	disc.direction = player.facing
	disc.thrower = player
	disc.position = player.position + player.facing * 12.0
	player.get_parent().add_child(disc)
	player.art.gesture(&"throw")
	Sfx.play(&"boomerang_throw")


func _ready() -> void:
	add_to_group("boomerangs")
	_shape.size = Vector2(TOUCH_SIZE, TOUCH_SIZE)
	Lighting.add(self, GLOW_RADIUS, GLOW, 0.0, Vector2(0.0, -DRAW_HEIGHT))
	_born_tick = Clock.tick


func _physics_process(delta: float) -> void:
	if not is_instance_valid(thrower) or thrower.is_dead():
		queue_free()
		return
	if _socket:
		return
	var step := speed * delta
	if _returning:
		var to_hand := thrower.global_position - global_position
		if to_hand.length() <= step + CATCH_RADIUS or _expired():
			return_to_hand()
			return
		global_position += to_hand.normalized() * step
		_touch(global_position)
	else:
		var next := global_position + direction * step
		if _touch(next):
			_socket = DiscSocket.facing(self)
			if _socket:
				_socket.take(self)
				visible = false
			else:
				_turn_back(true)
		else:
			global_position = next
			_traveled += step
			if _traveled >= max_distance:
				_turn_back(false)
	_carry_bones()
	_press_plates()
	queue_redraw()


func _exit_tree() -> void:
	for bone: BoneDrop in _carried:
		if is_instance_valid(bone):
			bone.towed = Vector2.ZERO


func _expired() -> bool:
	return Clock.tick - _born_tick >= GameMath.ticks(MAX_TIME)


func _turn_back(bumped: bool) -> void:
	_returning = true
	if bumped:
		Sfx.play(&"boomerang_bounce", self)
		var tip := direction * TOUCH_SIZE - Vector2(0.0, _height())
		OneShot.spawn(self, SPARK, &"clink", global_position + tip)


## O encaixe o soltou, e ele volta à mão.
func release() -> void:
	_socket = null
	visible = true
	_born_tick = Clock.tick
	_turn_back(false)


## Toca o que estiver no ponto e diz se algo ali é sólido para o frisbee.
func _touch(point: Vector2) -> bool:
	var probe := Probe.new(_shape, point, [thrower.get_rid()])
	probe.collision_mask = Layers.SCENERY | Layers.ENEMY
	var solid := false
	for target: Object in probe.touched(self, 16):
		if target is TimedTorch or target is PitRailing or target is Bomb:
			continue
		if target is BoneCrate:
			(target as BoneCrate).take_hit(0, direction)
		else:
			solid = true
			_strike(target)
	return solid


## Aciona, uma vez por lance, o guizo, o inimigo comum e a pantera.
func _strike(target: Object) -> void:
	if target in _touched:
		return
	if target is JingleBell:
		(target as JingleBell).take_hit(0, direction)
	elif target is DoorBell:
		(target as DoorBell).take_hit(0, direction)
	elif target is Enemy:
		(target as Enemy).stun(stun_time)
	elif target is Panther:
		(target as Panther).take_hit(0, direction)
	else:
		return
	_touched.append(target)


## Liga a placa de tempo sob o frisbee. A placa é baixa, e ele passa por cima.
func _press_plates() -> void:
	var reach := (TimedPlate.SIZE + Vector2(TOUCH_SIZE, TOUCH_SIZE)) / 2.0
	for node: Node in get_tree().get_nodes_in_group("timed_plates"):
		var plate := node as TimedPlate
		var offset := (plate.global_position - global_position).abs()
		if offset.x <= reach.x and offset.y <= reach.y:
			plate.press()


## Pega o ossinho de vida que encostar e o leva junto.
func _carry_bones() -> void:
	for node: Node in get_tree().get_nodes_in_group("bone_drops"):
		var bone := node as BoneDrop
		if bone in _carried or bone.is_queued_for_deletion():
			continue
		if bone.global_position.distance_to(global_position) <= CARRY_RADIUS:
			bone.towed = bone.global_position - global_position
			_carried.append(bone)
	var back := _heading()
	for i: int in _carried.size():
		if is_instance_valid(_carried[i]):
			_carried[i].global_position = global_position
			_carried[i].towed = _carried[i].towed.lerp(back * -TOW * (i + 1), TOW_PULL)


## Para onde ele voa agora.
func _heading() -> Vector2:
	if _returning and thrower.global_position != global_position:
		return global_position.direction_to(thrower.global_position)
	return direction


## Altura do desenho neste ponto. Só a pira e o gradil que estão no caminho fazem o frisbee
## subir.
func _height() -> float:
	var nearest := LIFT_FROM
	for torch: TimedTorch in get_tree().get_nodes_in_group(TimedTorch.GROUP):
		var middle := torch.global_position - Vector2(0.0, TimedTorch.SIZE.y / 2.0)
		nearest = minf(nearest, _way_to(middle, TimedTorch.SIZE.x))
	for railing: PitRailing in get_tree().get_nodes_in_group(PitRailing.GROUP):
		nearest = minf(nearest, _way_to(railing.global_position, ChapterMap.TILE))
	return lerpf(OVER_HEIGHT, DRAW_HEIGHT, smoothstep(LIFT_TO, LIFT_FROM, nearest))


## A distância, para a frente ou para trás, até uma coisa de width pixels de largura, ou
## infinito se ela não está no caminho.
func _way_to(middle: Vector2, width: float) -> float:
	var heading := _heading()
	var offset := middle - global_position
	if absf(offset.cross(heading)) > (width + TOUCH_SIZE) / 2.0:
		return INF
	return absf(offset.dot(heading))


## Volta à mão: o fogo apaga, e o ossinho carregado cai aos pés do Giorgino.
func return_to_hand() -> void:
	for bone: BoneDrop in _carried:
		if is_instance_valid(bone):
			bone.global_position = thrower.global_position
	Sfx.play(&"boomerang_catch")
	queue_free()


func _draw() -> void:
	GroundShadow.draw(self, Vector2.ZERO, SHADOW_WIDTH)
	var age := Clock.tick - _born_tick
	var at := ArtTexture.pixel(Vector2(0.0, -_height()))
	SHEET.draw(self, SHEET.frame(&"spin_trail", age), at)
	Footing.paint(self, SHEET, SHEET.frame(&"spin", age), at)
