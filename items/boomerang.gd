class_name Boomerang
extends Node2D
## Osso bumerangue (2026-12-04). Voa reto na direção da frente até o alcance
## ou até bater em algo sólido, e volta ao Giorgino. Só um de cada vez, sem
## cargas.
##
## Na ida, cada coisa que ele toca reage uma vez por lance:
## - o cristal troca, de longe, por cima de buraco e de chão de gelo;
## - o olho de pedra (mechanics/eye_switch.gd) abre, e só o osso o abre;
## - o inimigo comum fica atordoado, sem dano. O chefe ignora;
## - a placa de tempo (mechanics/timed_plate.gd) liga, como se pisada, na ida e
##   na volta, e a grade verde abre de longe (2026-12-05).
## Cristal, olho, inimigo, chefe, parede e barreira fechada são sólidos: o
## osso bate e volta. Na volta ele atravessa tudo, como no Zelda, mas ainda
## aciona o que não tinha tocado.
##
## A tocha e a bomba são baixas, e o osso passa por cima delas. Ao passar por
## uma tocha acesa ele pega fogo, e em chamas acende a tocha apagada e o
## pavio da bomba que tocar. O fogo dura até o osso voltar à mão.
##
## O ossinho de vida (items/bone_drop.gd) que ele encostar vem junto e cai aos
## pés do Giorgino, que o pega.
##
## A posição é a do chão. O desenho gira um pouco acima, com a sombra embaixo.

const FRAMES: Array[Texture2D] = [
	preload("res://art/boomerang_1.svg"), preload("res://art/boomerang_2.svg")
]
const FIRE_FRAMES: Array[Texture2D] = [
	preload("res://art/boomerang_fire_1.svg"), preload("res://art/boomerang_fire_2.svg")
]
const FLAME_FRAMES: Array[Texture2D] = [
	preload("res://art/flame_1.svg"), preload("res://art/flame_2.svg")
]
const SHADOW_COLOR := Color(0.0, 0.0, 0.0, 0.35)
## Altura do desenho acima do chão, em pixels.
const DRAW_HEIGHT := 12.0
## Ticks de cada passo do giro. São oito passos: os dois desenhos, cada um em
## quatro voltas de 90 graus.
const SPIN_TICKS := 2
## Lado da área que toca as coisas, em pixels.
const TOUCH_SIZE := 12.0
## Distância do Giorgino em que o osso volta à mão.
const CATCH_RADIUS := 12.0
## Distância do ossinho de vida em que o osso o carrega.
const CARRY_RADIUS := 14.0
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
## Em chamas, depois de passar por uma tocha acesa.
var burning := false

var _returning := false
var _traveled := 0.0
var _born_tick := 0
## O que já reagiu neste lance: cristais, olhos e inimigos.
var _touched: Array[Object] = []
var _carried: Array[BoneDrop] = []
var _shape := RectangleShape2D.new()


## Joga o osso da posição do Giorgino, na direção da frente. Um de cada vez:
## o próximo só sai depois que o anterior volta à mão.
static func throw_from(player: Player) -> void:
	if not player.get_tree().get_nodes_in_group("boomerangs").is_empty():
		return
	var scene := load("res://items/boomerang.tscn") as PackedScene
	var bone := scene.instantiate() as Boomerang
	bone.direction = player.facing
	bone.thrower = player
	bone.position = player.position + player.facing * 12.0
	player.get_parent().add_child(bone)
	Sfx.play(&"sword_swing")


func _ready() -> void:
	add_to_group("boomerangs")
	_shape.size = Vector2(TOUCH_SIZE, TOUCH_SIZE)
	_born_tick = Clock.tick


func _physics_process(delta: float) -> void:
	if not is_instance_valid(thrower) or thrower.is_dead():
		queue_free()
		return
	var step := speed * delta
	if _returning:
		var to_hand := thrower.global_position - global_position
		if to_hand.length() <= step + CATCH_RADIUS or _expired():
			_catch()
			return
		global_position += to_hand.normalized() * step
		_touch(global_position)
	else:
		var next := global_position + direction * step
		if _touch(next):
			_turn_back(true)
		else:
			global_position = next
			_traveled += step
			if _traveled >= max_distance:
				_turn_back(false)
	_carry_bones()
	_press_plates()
	queue_redraw()


## Diz se o osso está voltando.
func is_returning() -> bool:
	return _returning


func _expired() -> bool:
	return Clock.tick - _born_tick >= GameMath.ticks(MAX_TIME)


func _turn_back(bumped: bool) -> void:
	_returning = true
	if bumped:
		Sfx.play(&"sword_hit")


## Toca o que estiver no ponto e diz se algo ali é sólido para o osso.
func _touch(point: Vector2) -> bool:
	var query := PhysicsShapeQueryParameters2D.new()
	query.shape = _shape
	query.transform = Transform2D(0.0, point)
	query.collision_mask = Layers.SCENERY | Layers.ENEMY
	var excluded: Array[RID] = [thrower.get_rid()]
	query.exclude = excluded
	var solid := false
	for result: Dictionary in get_world_2d().direct_space_state.intersect_shape(query, 16):
		var target: Object = result["collider"]
		if target is TimedTorch:
			_touch_torch(target as TimedTorch)
		elif target is Bomb:
			if burning:
				(target as Bomb).take_hit(0, direction, Hit.Kind.FIRE)
		else:
			solid = true
			_strike(target)
	return solid


## Aciona, uma vez por lance, o cristal, o olho e o inimigo comum.
func _strike(target: Object) -> void:
	if target in _touched:
		return
	if target is Crystal:
		(target as Crystal).take_hit(0, direction, Hit.Kind.SWORD)
	elif target is EyeSwitch:
		(target as EyeSwitch).strike()
	elif target is Enemy:
		(target as Enemy).stun(stun_time)
	else:
		return
	_touched.append(target)


## A tocha acesa põe fogo no osso, e o osso em chamas acende a apagada.
func _touch_torch(torch: TimedTorch) -> void:
	if torch.lit:
		if not burning:
			burning = true
			Sfx.play(&"fire_hit")
	elif burning:
		torch.take_hit(0, direction, Hit.Kind.FIRE)


## Liga a placa de tempo sob o osso. A placa é baixa, e o osso passa por cima.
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
			_carried.append(bone)
	for bone: BoneDrop in _carried:
		if is_instance_valid(bone):
			bone.global_position = global_position


## Volta à mão: o fogo apaga, e o ossinho carregado cai aos pés do Giorgino.
func _catch() -> void:
	for bone: BoneDrop in _carried:
		if is_instance_valid(bone):
			bone.global_position = thrower.global_position
	queue_free()


func _draw() -> void:
	draw_rect(Rect2(Vector2(-5.0, -2.0), Vector2(10.0, 4.0)), SHADOW_COLOR)
	var spin := posmod(floori(float(Clock.tick) / SPIN_TICKS), 8)
	var texture: Texture2D = (FIRE_FRAMES if burning else FRAMES)[spin % 2]
	var center := Vector2(0.0, -DRAW_HEIGHT)
	draw_set_transform(center, (spin / 2) * PI / 2.0)
	draw_texture(texture, (-texture.get_size() / 2.0).floor())
	draw_set_transform(Vector2.ZERO)
	if burning:
		var flame: Texture2D = FLAME_FRAMES[posmod(floori(Clock.tick / 6.0), 2)]
		var size := flame.get_size()
		draw_texture(flame, center - Vector2(floorf(size.x / 2.0), size.y + 4.0))
