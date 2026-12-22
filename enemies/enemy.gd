class_name Enemy
extends MomentumBody
## Inimigo com um padrão de ataque legível.
##
## Encostar no inimigo não causa dano. Ele só machuca durante o bote. O ciclo
## é: percebe o personagem, se aproxima, prepara o bote (pisca em amarelo e
## treme, com a direção já travada), dá o bote em linha reta e fica um tempo
## parado e vulnerável. Quem desvia durante a preparação escapa.
##
## Quem tem granada também ataca de longe. Com o personagem longe do alcance do
## bote, ele para, ergue a granada acima da cabeça piscando em amarelo e joga
## onde o personagem está. Depois de jogar, espera um tempo até a próxima.
##
## Três jeitos mudam o padrão sem mudar o ciclo: quem voa (hover) sobe e
## desce no ar com a sombra no chão, quem tem vaivém (weave) se aproxima em
## ziguezague, e quem tem raiz (rooted) não sai do lugar, morde quem chega
## perto e volta ao ponto inicial.
##
## A massa decide o resto pela física. O ugly arremessa o personagem no bote e
## quase não se move com a espada. O minion voa longe com a espada e empurra
## pouco.
##
## Cada tipo de golpe tem um multiplicador de dano, que é a parte de pedra,
## papel e tesoura do combate. Multiplicador zero torna o inimigo imune: o
## golpe só o empurra, e ele pisca em cinza. A chama forte tem o próprio
## multiplicador, para que o gelo grosso ceda só a ela.

## Emitido ao morrer, com o próprio inimigo, para o capítulo contar as mortes.
signal died(enemy: Enemy)

enum State { IDLE, APPROACH, WINDUP, LUNGE, RECOVER, THROW_WINDUP, THROW_RECOVER, STAGGER, DEAD }

## Escala de velocidade de todos os inimigos e chefes: andar, bote, investida,
## voo, túnel e a onda da pancada (pedido de Marcelo em 2026-12-05, 20% mais
## lentos). Aplicada onde a velocidade vira movimento, para valer também com os
## valores das cenas.
const SPEED_SCALE := 0.8
## Velocidade angular do vaivém, em radianos por tick.
const WEAVE_RATE := 0.2
## Quanto da distância até o ponto inicial o inimigo com raiz recupera por
## segundo.
const ROOT_PULL := 16.0

@export_group("Vida")
## Pontos de vida.
@export_range(1, 50, 1) var max_health := 3
## Segundos atordoado e sem controle ao ser atingido. Zero significa que o
## golpe não interrompe o que ele estiver fazendo.
@export_range(0.0, 2.0, 0.05) var stagger_time := 0.3
## Segundos até reaparecer no ponto inicial depois de derrotado. Zero desliga.
## No capítulo, os inimigos só voltam quando o personagem entra de novo na sala.
@export_range(0.0, 10.0, 0.1) var respawn_time := 3.0
## Multiplicador do dano da espada.
@export_range(0, 10, 1) var sword_factor := 1
## Multiplicador do dano do fogo.
@export_range(0, 10, 1) var fire_factor := 1
## Multiplicador do dano da chama forte. Em geral o dobro do fogo comum. Um
## inimigo de gelo grosso tem fogo comum zero e chama forte maior que zero.
@export_range(0, 20, 1) var strong_fire_factor := 2
## Multiplicador do dano da explosão.
@export_range(0, 10, 1) var blast_factor := 1

@export_group("Comportamento")
## Distância, em pixels, a partir da qual percebe o personagem.
@export_range(0.0, 800.0, 1.0) var sight_range := 400.0
## Distância, em pixels, em que para de se aproximar e prepara o bote.
@export_range(0.0, 400.0, 1.0) var attack_range := 88.0
## Velocidade de aproximação, em pixels por segundo.
@export_range(0.0, 400.0, 1.0) var walk_speed := 80.0
## Segundos preparando o bote. É o aviso para o jogador.
@export_range(0.0, 3.0, 0.05) var windup_time := 0.6
## Velocidade do bote, em pixels por segundo.
@export_range(0.0, 1200.0, 1.0) var lunge_speed := 360.0
## Duração do bote, em segundos.
@export_range(0.0, 1.0, 0.01) var lunge_time := 0.25
## Segundos parado e vulnerável depois do bote.
@export_range(0.0, 3.0, 0.05) var recover_time := 0.8
## Dano do bote.
@export_range(1, 10, 1) var damage := 1
## Ligado, voa: o desenho sobe e desce no ar, com a sombra no chão.
@export var hover := false
## Vaivém lateral ao se aproximar, em pixels por segundo. Zero anda reto.
@export_range(0.0, 400.0, 1.0) var weave := 0.0
## Ligado, tem raiz: não sai do lugar, ataca quem chega perto e volta ao
## ponto inicial depois do bote.
@export var rooted := false
## Ligado, não dá o bote: avança devagar e sem parar, e machuca ao encostar.
## Pedido de Marcelo em 2026-11-06 para o tatu de pedra.
@export var contact_damage := false

@export_group("Granada")
## Granada que ele joga de longe. Vazio, ele não joga nada.
@export var grenade_scene: PackedScene
## Distância mínima, em pixels, para jogar a granada. Mais perto, ele segue se
## aproximando para o bote.
@export_range(0.0, 800.0, 1.0) var throw_min_range := 128.0
## Distância máxima, em pixels, para jogar a granada.
@export_range(0.0, 800.0, 1.0) var throw_max_range := 320.0
## Segundos com a granada erguida antes de jogar. É o aviso para o jogador.
@export_range(0.0, 3.0, 0.05) var throw_windup_time := 0.6
## Segundos parado depois de jogar.
@export_range(0.0, 3.0, 0.05) var throw_recover_time := 0.5
## Segundos entre uma granada e a próxima, contados de quando ela sai da mão.
@export_range(0.0, 10.0, 0.1) var throw_cooldown := 2.5
## Segundos até poder jogar a primeira, contados de quando ele volta ao ponto
## inicial, por exemplo quando o personagem entra na sala.
@export_range(0.0, 10.0, 0.1) var first_throw_delay := 1.0

var health := 0
## Morreu caindo num buraco, e não deixa ossinho.
var fell_in_hole := false

var _state := State.IDLE
var _state_tick := 0
var _approach_direction := Vector2.ZERO
var _lunge_direction := Vector2.ZERO
var _look_direction := Vector2.DOWN
var _lunge_landed := false
var _hit_tick := -1000
var _immune_tick := -1000
## Tick até o qual o atordoamento do osso bumerangue segura o inimigo parado.
var _stun_until_tick := -1000
var _next_throw_tick := 0
var _hurt_shape := RectangleShape2D.new()

@onready var _home := global_position
@onready var _base: CollisionShape2D = $Base
@onready var _art: CreatureArt = $Art


func _ready() -> void:
	# Camada dos inimigos comuns, por cima da qual o personagem pula.
	collision_layer = Layers.ENEMY
	collision_mask = Layers.SCENERY | Layers.ENEMY
	health = max_health
	_next_throw_tick = Clock.tick + GameMath.ticks(first_throw_delay)


## Recebe um golpe. O empurrão vem separado, pela física.
func take_hit(amount: int, _direction: Vector2, kind := Hit.Kind.SWORD) -> void:
	if _state == State.DEAD:
		return
	var factor := _factor(kind)
	if factor == 0:
		_immune_tick = Clock.tick
		Sfx.play(&"immune")
		return
	health -= amount * factor
	_hit_tick = Clock.tick
	if health <= 0:
		Sfx.play(&"enemy_die")
		_die()
		return
	Sfx.play(&"enemy_hit")
	if stagger_time > 0.0:
		_enter(State.STAGGER)


## Atordoa sem dano por alguns segundos: o osso bumerangue e a guia
## retrátil (2026-12-04). O inimigo fica parado no quadro de golpe, com um
## tom azulado.
func stun(seconds: float) -> void:
	if _state == State.DEAD:
		return
	_stun_until_tick = Clock.tick + GameMath.ticks(seconds)
	velocity = Vector2.ZERO
	Sfx.play(&"enemy_hit")
	_enter(State.STAGGER)


## Diz se o inimigo está atordoado pelo osso bumerangue.
func is_stunned() -> bool:
	return _state == State.STAGGER and Clock.tick < _stun_until_tick


## Volta ao ponto inicial, com a vida cheia e parado.
func reset() -> void:
	fell_in_hole = false
	health = max_health
	_art.life = 1.0
	_art.settle()
	global_position = _home
	velocity = Vector2.ZERO
	visible = true
	_base.set_deferred("disabled", false)
	_next_throw_tick = Clock.tick + GameMath.ticks(first_throw_delay)
	_enter(State.IDLE)


## Chega numa nuvem, na leva de uma arena. É só desenho.
func appear() -> void:
	DeathPuff.cloud(self, _art.painted_area(), false)


## Cai num buraco (world/hole_field.gd): morre na hora, e fell_in_hole diz
## ao capítulo que não deixa ossinho.
func fall_into_hole() -> void:
	if _state == State.DEAD:
		return
	fell_in_hole = true
	Sfx.play(&"fall")
	_die()


## Derrotado, à espera de reaparecer ou de a sala ser reposta.
func is_dead() -> bool:
	return _state == State.DEAD


## Liga ou desliga o inimigo quando o personagem entra ou sai da sala dele.
## Nos dois casos ele volta ao ponto inicial. Desligado, ele não bloqueia nada.
func set_active(active: bool) -> void:
	reset()
	visible = active
	process_mode = Node.PROCESS_MODE_INHERIT if active else Node.PROCESS_MODE_DISABLED
	_base.set_deferred("disabled", not active)


func _physics_process(delta: float) -> void:
	_update_state()
	if _state != State.DEAD:
		match _state:
			State.APPROACH:
				velocity = (_approach_direction * walk_speed + _weave_velocity()) * SPEED_SCALE
			State.LUNGE:
				# O bote segue pela física: só batidas mudam a velocidade.
				pass
			_:
				velocity = velocity.move_toward(Vector2.ZERO, friction * delta)
		if rooted and _state != State.LUNGE:
			velocity = (_home - global_position) * ROOT_PULL
		move_with_impacts()
		if _state == State.LUNGE and not _lunge_landed:
			_check_lunge_hit()
		elif _state == State.APPROACH and contact_damage:
			_check_contact_hit()
	_update_visuals()


func _update_state() -> void:
	var player := get_tree().get_first_node_in_group("player") as Node2D
	var to_player := (player.global_position - global_position) if player else Vector2.ZERO
	var in_sight := player != null and to_player.length() <= sight_range
	var elapsed := Clock.tick - _state_tick
	match _state:
		State.IDLE:
			if in_sight:
				_enter(State.APPROACH)
		State.APPROACH:
			_approach_direction = GameMath.snap_8(to_player)
			_look_direction = _approach_direction
			if not in_sight:
				_enter(State.IDLE)
			elif to_player.length() <= attack_range and not contact_damage:
				_lunge_direction = GameMath.snap_8(to_player)
				_look_direction = _lunge_direction
				_enter(State.WINDUP)
			elif _can_throw(to_player.length()):
				_enter(State.THROW_WINDUP)
		State.WINDUP:
			if elapsed >= GameMath.ticks(windup_time):
				_lunge_landed = false
				velocity = _lunge_direction * lunge_speed * SPEED_SCALE
				_enter(State.LUNGE)
		State.LUNGE:
			if elapsed >= GameMath.ticks(lunge_time):
				_enter(State.RECOVER)
		State.RECOVER:
			if elapsed >= GameMath.ticks(recover_time):
				_enter(State.APPROACH)
		State.THROW_WINDUP:
			_look_direction = GameMath.snap_8(to_player)
			if elapsed >= GameMath.ticks(throw_windup_time):
				if player:
					_throw(player.global_position)
				_enter(State.THROW_RECOVER)
		State.THROW_RECOVER:
			if elapsed >= GameMath.ticks(throw_recover_time):
				_enter(State.APPROACH)
		State.STAGGER:
			if elapsed >= GameMath.ticks(stagger_time) and Clock.tick >= _stun_until_tick:
				_enter(State.APPROACH)
		State.DEAD:
			if respawn_time > 0.0 and elapsed >= GameMath.ticks(respawn_time):
				reset()


## Vaivém perpendicular à aproximação, para o inimigo que voa em ziguezague.
func _weave_velocity() -> Vector2:
	if weave <= 0.0:
		return Vector2.ZERO
	return _approach_direction.orthogonal() * sin(Clock.tick * WEAVE_RATE) * weave


## Altura do desenho acima dos pés, para quem voa.
func _hover_height() -> float:
	if not hover:
		return 0.0
	return 6.0 + sin(Clock.tick * 0.15) * 4.0


## Durante o bote, procura o personagem numa área um pouco maior que a base.
## Um bote acerta no máximo uma vez.
func _check_lunge_hit() -> void:
	var target := Hit.player_in_reach(self, _base, _hurt_shape)
	if target:
		target.take_hit(damage, _lunge_direction)
		_lunge_landed = true


## Quem machuca ao encostar acerta sempre que toca o personagem. A
## invencibilidade depois do dano é o que espaça os golpes.
func _check_contact_hit() -> void:
	var target := Hit.player_in_reach(self, _base, _hurt_shape)
	if target:
		target.take_hit(damage, _approach_direction)


## Joga só quem tem granada, depois da espera desde a última, longe o bastante
## para não preferir o bote e perto o bastante para alcançar.
func _can_throw(distance: float) -> bool:
	return (
		grenade_scene != null
		and Clock.tick >= _next_throw_tick
		and distance >= throw_min_range
		and distance <= throw_max_range
	)


## A granada sai da mão, acima da cabeça, e cai onde o personagem está agora.
## Ela fica com os efeitos do chão, que somem ao trocar de sala.
func _throw(target: Vector2) -> void:
	_next_throw_tick = Clock.tick + GameMath.ticks(throw_cooldown)
	Sfx.play(&"grenade_throw")
	var grenade := grenade_scene.instantiate() as Grenade
	var layer := get_tree().get_first_node_in_group("floor_effects")
	if layer:
		layer.add_child(grenade)
	else:
		get_parent().add_child(grenade)
	grenade.launch(global_position, _art.top_height() - _art.position.y, target)


## Troca de estado. A preparação do bote e da granada e o bote têm som, para
## o jogador ouvir o aviso mesmo olhando para outro lado.
func _enter(state: State) -> void:
	if state != _state:
		match state:
			State.WINDUP, State.THROW_WINDUP:
				Sfx.play(&"enemy_windup")
			State.LUNGE:
				Sfx.play(&"enemy_lunge")
	_state = state
	_state_tick = Clock.tick


func _die() -> void:
	_enter(State.DEAD)
	velocity = Vector2.ZERO
	# O inimigo some na hora, e a nuvem ou a queda fica no lugar dele.
	if fell_in_hole:
		_art.fall()
	else:
		DeathPuff.spawn(_art)
	visible = false
	_base.set_deferred("disabled", true)
	died.emit(self)


func _factor(kind: Hit.Kind) -> int:
	return Hit.factor(kind, sword_factor, fire_factor, strong_fire_factor, blast_factor)


## Escolhe a sequência pelo estado e o clarão pelo aviso ou pelo golpe: amarelo
## piscando na preparação, mais escuro parado depois de atacar, vermelho ao ser
## atingido, cinza quando o golpe não o afeta e azulado preso pelo osso.
func _update_visuals() -> void:
	if _state == State.DEAD:
		return
	var elapsed := Clock.tick - _state_tick
	var clip := &"idle"
	var color := Hit.NO_FLASH
	_art.shake = Vector2.ZERO
	match _state:
		State.APPROACH:
			if velocity.length() > 2.0:
				clip = &"walk"
				elapsed = Clock.tick
		State.WINDUP, State.THROW_WINDUP:
			clip = &"windup" if _state == State.WINDUP else &"throw_windup"
			if posmod(elapsed, 8) < 4:
				color = Hit.WINDUP_FLASH
				_art.shake.x = 1.4
		State.LUNGE:
			clip = &"lunge"
		State.RECOVER:
			clip = &"recover"
			color = Hit.TIRED_FLASH
		State.THROW_RECOVER:
			clip = &"throw"
		State.STAGGER:
			clip = &"hit"
	if Clock.tick - _hit_tick < Hit.FLASH_TICKS:
		color = Hit.HURT_FLASH
	elif Clock.tick - _immune_tick < Hit.FLASH_TICKS:
		color = Hit.IMMUNE_FLASH
	elif is_stunned():
		color = Hit.STUN_FLASH
	_art.dizzy = is_stunned()
	_art.lift = _hover_height()
	_art.life = float(health) / max_health
	_art.flash(color)
	_art.play(clip, _look_direction, elapsed)
