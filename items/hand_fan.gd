class_name HandFan
extends Node2D
## Ventarola, a ferramenta de sopro (decisão de 2026-12-04). O nome da classe
## não é Fan porque o ventilador de sala já é mechanics/fan.gd.
##
## O sopro começa no aperto do botão do item e dura enquanto o botão segue
## apertado, até BLOW_TIME segundos seguidos. Depois vem um descanso
## proporcional ao sopro: o sopro inteiro de 2 s pede 1 s, e um sopro curto
## pede menos, para tocar o botão várias vezes não virar um sopro sem fim.
## Soprando, o Giorgino anda à metade da velocidade, com a frente travada
## (speed_factor e holds, que player.gd chama). Descansando, o aperto é
## negado como o de uma ferramenta sem carga.
##
## O sopro é um cone curto à frente, de 4 casas. Ele:
## - leva a bomba solta, como o vento do ventilador (mechanics/wind.gd);
## - empurra a caixa leve e os inimigos comuns leves (minion, ugly, morcego e
##   inimigo de gelo). A morsa, o tatu, os chefes e o bloco pesado não saem
##   do lugar;
## - apaga o fogo no chão do rastro (mechanics/fire_patch.gd);
## - chama blow() de quem tiver: a parede de fogo (obstacles/fire_wall.gd) e
##   o cata-vento (mechanics/pinwheel.gd) contam quanto tempo de sopro
##   seguido receberam;
## - no chão de gelo, empurra o próprio Giorgino para trás, como propulsão.
##
## O sopro não atravessa paredes nem bloqueios: um alvo atrás deles não sente
## nada. Nasce como filho do personagem, no primeiro uso (use), e desenha as
## rajadas à frente dele. A lógica fica toda aqui, e player.gd só chama as
## funções estáticas, para o personagem não crescer.

## Segundos de sopro seguido, no máximo.
const BLOW_TIME := 2.0
## Segundos de descanso por segundo de sopro: 2 s de sopro pedem 1 s.
const REST_RATIO := 0.5
## Alcance do cone, em pixels: 4 casas.
const REACH := 4.0 * ChapterMap.TILE
## Meia largura do cone junto ao personagem e no fim do alcance.
const NEAR_HALF_WIDTH := 12.0
const FAR_HALF_WIDTH := 44.0
## Fração da velocidade com que o Giorgino anda soprando.
const SPEED_FACTOR := 0.5
## Velocidade com que o sopro empurra a caixa leve e os inimigos leves.
const CRATE_SPEED := 160.0
const ENEMY_SPEED := 150.0
## Propulsão no gelo: aceleração para trás, em pixels por segundo ao
## quadrado, e a velocidade em que ela para de somar.
const ICE_THRUST := 420.0
const ICE_MAX_SPEED := 220.0
## Inimigos que o sopro empurra, pela cena.
const PUSHED_ENEMIES: Array[String] = [
	"res://enemies/minion.tscn",
	"res://enemies/ugly.tscn",
	"res://enemies/bat.tscn",
	"res://enemies/ice_slime.tscn",
]
## Altura do centro do corpo acima dos pés, de onde saem as rajadas e de onde
## a visada até o alvo parte.
const BODY_HEIGHT := 10.0
## Ticks entre um chiado e outro do sopro.
const SOUND_TICKS := 24
## Rajadas: três quadros, cada um GUST_TICKS ticks, correndo para fora.
const GUST_FRAMES: Array[Texture2D] = [
	preload("res://art/gust_1.svg"),
	preload("res://art/gust_2.svg"),
	preload("res://art/gust_3.svg"),
]
const GUST_TICKS := 4
const GUST_SPEED := 5.0
const GUST_SPACING := 40.0
const NODE_NAME := &"HandFan"

var blowing := false

var _start_tick := 0
var _rest_until := -1000
var _direction := Vector2.DOWN
var _cone := ConvexPolygonShape2D.new()


func _ready() -> void:
	_cone.points = PackedVector2Array(
		[
			Vector2(0.0, -NEAR_HALF_WIDTH),
			Vector2(REACH, -FAR_HALF_WIDTH),
			Vector2(REACH, FAR_HALF_WIDTH),
			Vector2(0.0, NEAR_HALF_WIDTH),
		]
	)


## O botão da ventarola foi apertado: cria a ventarola no personagem, se
## preciso, e começa a soprar. Descansando, nega o aperto como player.gd faz
## com uma ferramenta sem carga.
static func use(player: Player) -> void:
	var fan := of(player)
	if not fan:
		fan = HandFan.new()
		fan.name = NODE_NAME
		player.add_child(fan)
	if not fan.start(player.facing):
		player.denied_tool = Item.Id.FAN
		player.denied_tick = Clock.tick
		Sfx.play(&"bump")


## Ventarola do personagem, ou null antes do primeiro uso.
static func of(player: Player) -> HandFan:
	return player.get_node_or_null(NodePath(NODE_NAME)) as HandFan


## Diz se o personagem está soprando: a frente dele fica travada.
static func holds(player: Player) -> bool:
	var fan := of(player)
	return fan != null and fan.blowing


## Fração da velocidade do personagem: a metade soprando, inteira sem soprar.
static func speed_factor(player: Player) -> float:
	return SPEED_FACTOR if holds(player) else 1.0


## Começa a soprar na direção dada. Descansando, não sopra e devolve falso.
func start(direction: Vector2) -> bool:
	if blowing:
		return true
	if Clock.tick < _rest_until:
		return false
	blowing = true
	_start_tick = Clock.tick
	_direction = direction
	Sfx.play(&"fan_blow")
	queue_redraw()
	return true


## Diz se o ponto está no cone que sai de origin na direção dada.
static func covers(origin: Vector2, direction: Vector2, point: Vector2) -> bool:
	var offset := point - origin
	var along := offset.dot(direction)
	if along <= 0.0 or along > REACH:
		return false
	var half_width := lerpf(NEAR_HALF_WIDTH, FAR_HALF_WIDTH, along / REACH)
	return absf(offset.dot(direction.orthogonal())) <= half_width


func _physics_process(delta: float) -> void:
	if not blowing:
		return
	var player := get_parent() as Player
	if not _keeps_blowing(player):
		_stop()
		return
	_direction = player.facing
	if (Clock.tick - _start_tick) % SOUND_TICKS == SOUND_TICKS - 1:
		Sfx.play(&"fan_blow")
	_blow(player, delta)
	queue_redraw()


## O sopro segue com o botão apertado, até o limite, e com o personagem no
## chão e de pé.
func _keeps_blowing(player: Player) -> bool:
	var action := Loadout.slot_of(Item.Id.FAN)
	if action.is_empty() or not Input.is_action_pressed(action):
		return false
	if Clock.tick - _start_tick >= GameMath.ticks(BLOW_TIME):
		return false
	return not player.is_dead() and not player.is_airborne()


func _stop() -> void:
	blowing = false
	var blown := Clock.tick - _start_tick
	_rest_until = Clock.tick + roundi(blown * REST_RATIO)
	queue_redraw()


func _blow(player: Player, delta: float) -> void:
	var origin := player.global_position
	var query := PhysicsShapeQueryParameters2D.new()
	query.shape = _cone
	query.transform = Transform2D(_direction.angle(), origin)
	query.collision_mask = Layers.SCENERY | Layers.ENEMY
	var excluded: Array[RID] = [player.get_rid()]
	query.exclude = excluded
	var handled: Array[Object] = []
	for result: Dictionary in get_world_2d().direct_space_state.intersect_shape(query, 32):
		var target: Object = result["collider"]
		if target in handled:
			continue
		handled.append(target)
		if _in_sight(player, target as Node2D):
			_push(target, delta)
	for patch: Node in get_tree().get_nodes_in_group("fire_patches"):
		var fire := patch as FirePatch
		if fire and covers(origin, _direction, fire.global_position):
			fire.extinguish()
	if player.on_ice:
		_propel(player, delta)


func _push(target: Object, delta: float) -> void:
	if target is Bomb:
		(target as Bomb).velocity = _direction * Wind.BOMB_SPEED
	elif target is HeavyBlock:
		return
	elif target is Pushable:
		(target as Pushable).velocity = _direction * CRATE_SPEED
	elif target is Enemy:
		var enemy := target as Enemy
		if not enemy.is_dead() and enemy.scene_file_path in PUSHED_ENEMIES:
			enemy.move_and_collide(_direction * ENEMY_SPEED * delta)
	elif target.has_method("blow"):
		target.call("blow", _direction)


## Diz se nada parado fica entre o personagem e o alvo: paredes e bloqueios
## seguram o sopro. Corpos que se movem, como caixas e bombas, não.
func _in_sight(player: Player, target: Node2D) -> bool:
	if not target:
		return false
	var query := PhysicsRayQueryParameters2D.create(
		player.global_position + Vector2(0.0, -1.0), _aim_point(target), Layers.SCENERY
	)
	var excluded: Array[RID] = [player.get_rid()]
	var body := target as CollisionObject2D
	if body:
		excluded.append(body.get_rid())
	query.exclude = excluded
	var hit := get_world_2d().direct_space_state.intersect_ray(query)
	return hit.is_empty() or hit["collider"] is MomentumBody


## Ponto do alvo para onde a visada mira: o centro de um bloqueio, que tem a
## origem no canto, e a base dos outros.
func _aim_point(target: Node2D) -> Vector2:
	var obstacle := target as Obstacle
	if obstacle:
		return obstacle.global_position + obstacle.size / 2.0
	return target.global_position + Vector2(0.0, -2.0)


## No gelo, o sopro empurra o Giorgino para trás, até ICE_MAX_SPEED.
func _propel(player: Player, delta: float) -> void:
	var back := -_direction
	var along := player.velocity.dot(back)
	if along < ICE_MAX_SPEED:
		player.velocity += back * minf(ICE_THRUST * delta, ICE_MAX_SPEED - along)


## Rajadas correndo pelo cone, em três faixas que se abrem com a distância.
## O desenho aponta para a direita e gira para a frente.
func _draw() -> void:
	if not blowing:
		return
	draw_set_transform(Vector2(0.0, -BODY_HEIGHT), _direction.angle())
	var age := Clock.tick - _start_tick
	var frame_size := GUST_FRAMES[0].get_size()
	for lane: int in range(-1, 2):
		var along := fmod(age * GUST_SPEED + lane * 13.0 + 14.0, GUST_SPACING) + 14.0
		while along < REACH - frame_size.x:
			var spread := lerpf(NEAR_HALF_WIDTH, FAR_HALF_WIDTH, along / REACH) * 0.6
			var frame := posmod(
				floori(float(age) / GUST_TICKS) + lane + int(along / GUST_SPACING), 3
			)
			var corner := Vector2(along, lane * spread - frame_size.y / 2.0).floor()
			draw_texture(GUST_FRAMES[frame], corner)
			along += GUST_SPACING
	draw_set_transform(Vector2.ZERO)
