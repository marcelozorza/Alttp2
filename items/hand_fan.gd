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
## Altura do centro do corpo acima dos pés, de onde saem as rajadas.
const BODY_HEIGHT := 10.0
## Ticks entre um chiado e outro do sopro.
const SOUND_TICKS := 24
const GUST := preload("res://art/gust.res")
## Rajadas do sopro: velocidade, por tick, ticks entre uma e outra, distância
## da primeira até o Giorgino e quanto do cone elas ocupam para os lados.
const GUST_SPEED := 6.0
const GUST_TICKS := 3
const GUST_START := 24.0
const GUST_SPREAD := 0.7
const NODE_NAME := &"HandFan"

var blowing := false

var _start_tick := 0
var _rest_until := -1000
var _direction := Vector2.DOWN
var _sweep := Sweep.new(REACH, NEAR_HALF_WIDTH, FAR_HALF_WIDTH)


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
	for target: Object in _sweep.targets(player, _direction):
		_push(target, delta)
	for patch: Node in get_tree().get_nodes_in_group("fire_patches"):
		var fire := patch as FirePatch
		if fire and _sweep.covers(player.global_position, _direction, fire.global_position):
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


## No gelo, o sopro empurra o Giorgino para trás, até ICE_MAX_SPEED.
func _propel(player: Player, delta: float) -> void:
	var back := -_direction
	var along := player.velocity.dot(back)
	if along < ICE_MAX_SPEED:
		player.velocity += back * minf(ICE_THRUST * delta, ICE_MAX_SPEED - along)


## Rajadas correndo pelo cone, cada uma na própria direção: surgem perto do
## Giorgino e somem no fim do alcance. O desenho aponta para a direita e gira
## para a frente.
func _draw() -> void:
	if not blowing:
		return
	draw_set_transform(Vector2(0.0, -BODY_HEIGHT), _direction.angle())
	for gust: Vector3 in _sweep.spray(Clock.tick - _start_tick, GUST_TICKS, GUST_SPEED):
		var life := int(gust.x / REACH * GUST.duration(&"blow"))
		var at := Vector2(gust.x + GUST_START, gust.y * GUST_SPREAD)
		GUST.draw(self, GUST.frame(&"blow", life), ArtTexture.pixel(at))
	draw_set_transform(Vector2.ZERO)
