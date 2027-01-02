class_name Enemy
extends Creature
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
## ziguezague, e quem tem raiz (rooted) não sai do lugar, dá o bote em quem chega
## perto e volta ao ponto inicial.
##
## A massa decide o resto pela física. O ugly arremessa o personagem no bote e
## quase não se move com a espada. O minion voa longe com a espada e empurra
## pouco.

## Emitido ao morrer, com o próprio inimigo, para o capítulo contar as mortes.
signal died(enemy: Enemy)

enum State { IDLE, APPROACH, WINDUP, LUNGE, RECOVER, THROW_WINDUP, THROW_RECOVER, STAGGER, DEAD }

## Velocidade angular do vaivém, em radianos por tick.
const WEAVE_RATE := 0.2
## Quanto da distância até o ponto inicial o inimigo com raiz recupera por
## segundo, e com que velocidade máxima, em pixels por segundo. Depois do bote ele volta
## devagar, e é a hora de bater nele.
const ROOT_PULL := 16.0
const ROOT_SPEED := 140.0
## A que distância do ponto inicial, em pixels, ele já pode dar outro bote.
const ROOT_SLACK := 4.0
## Quanto da frente de quem tem raiz tem de ser chão durante o bote. Antes da beira de um buraco
## ele para.
const ROOT_STEP := 16.0
## Quanto o último golpe joga o desenho de quem tem massa 1, em pixels, e entre que
## limites isso fica para os leves e os pesados.
const LAST_PUSH := 10.0
const PUSH_RANGE := Vector2(4.0, 16.0)

@export_group("Vida")
## Segundos atordoado e sem controle ao ser atingido. Zero significa que o
## golpe não interrompe o que ele estiver fazendo.
@export_range(0.0, 2.0, 0.05) var stagger_time := 0.3
## Segundos até reaparecer no ponto inicial depois de derrotado. Zero desliga.
## No capítulo, os inimigos só voltam quando o personagem entra de novo na sala.
@export_range(0.0, 10.0, 0.1) var respawn_time := 3.0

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

@export_group("Voz")
## Som do aviso, em audio/sfx/. Cada bicho tem o seu, e o jogador sabe quem vai atacar mesmo
## olhando para outro lado. Quem não prepara bote nem granada fica sem.
@export var warning_sound := &""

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

## Morreu caindo num buraco, e não deixa ossinho.
var fell_in_hole := false

var _state := State.IDLE
var _state_tick := 0
var _approach_direction := Vector2.ZERO
var _lunge_direction := Vector2.ZERO
var _look_direction := Vector2.DOWN
var _lunge_landed := false
## Tick até o qual o atordoamento do frisbee segura o inimigo parado.
var _stun_until_tick := -1000
var _next_throw_tick := 0

## Por onde ele chega ao Giorgino.
@onready var _pursuit := Pursuit.new(self, _base)


func _ready() -> void:
	# Camada dos inimigos comuns, por cima da qual o personagem pula.
	collision_layer = Layers.ENEMY | (0 if walk_speed > 0.0 else Layers.ANCHORED)
	collision_mask = Layers.SCENERY | Layers.ENEMY
	health = max_health
	_next_throw_tick = Clock.tick + GameMath.ticks(first_throw_delay)


func take_hit(amount: int, direction: Vector2, kind := Hit.Kind.SWORD) -> void:
	if _state == State.DEAD or not _lose_health(amount, kind):
		return
	if health <= 0:
		Sfx.play(&"enemy_die", self)
		_die(direction)
		return
	Sfx.play(&"enemy_hit", self)
	if stagger_time > 0.0:
		_enter(State.STAGGER)


## Atordoa sem dano por alguns segundos: o frisbee e a guia
## retrátil (2026-12-04). O inimigo fica parado no quadro de golpe, com um
## tom azulado.
func stun(seconds: float) -> void:
	if _state == State.DEAD:
		return
	_stun_until_tick = Clock.tick + GameMath.ticks(seconds)
	velocity = Vector2.ZERO
	Sfx.play(&"enemy_hit", self)
	_enter(State.STAGGER)


## Diz se o inimigo está atordoado pelo frisbee.
func is_stunned() -> bool:
	return _state == State.STAGGER and Clock.tick < _stun_until_tick


## Volta ao ponto inicial, com a vida cheia e parado.
func reset() -> void:
	fell_in_hole = false
	_restore()
	visible = true
	_set_solid(true)
	_next_throw_tick = Clock.tick + GameMath.ticks(first_throw_delay)
	_pursuit.forget()
	_enter(State.IDLE)


## Volta ao lugar onde nasceu, com a vida que tem: a arena trancou com ele do lado de
## fora, e sem ele nunca mais abriria.
func call_back() -> void:
	appear()
	global_position = _home
	velocity = Vector2.ZERO
	_pursuit.forget()
	_enter(State.IDLE)
	appear()


## Chega numa nuvem, na leva de uma arena. É só desenho.
func appear() -> void:
	DeathPuff.cloud(self, art.painted_area(), false)


## Cai num buraco (world/hole_field.gd): morre na hora, e fell_in_hole diz
## ao capítulo que não deixa ossinho.
func fall_into_hole() -> void:
	if _state == State.DEAD:
		return
	fell_in_hole = true
	Sfx.play(&"fall", self)
	_die()


## Derrotado, à espera de reaparecer ou de a sala ser reposta.
func is_dead() -> bool:
	return _state == State.DEAD


## Onde ele nasceu, para onde volta quando não alcança o Giorgino.
func home() -> Vector2:
	return _home


## Liga ou desliga o inimigo quando o personagem entra ou sai da sala dele.
## Nos dois casos ele volta ao ponto inicial. Desligado, ele não bloqueia nada.
func set_active(active: bool) -> void:
	reset()
	_set_running(active)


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
			velocity = ((_home - global_position) * ROOT_PULL).limit_length(ROOT_SPEED)
		move_with_impacts()
		if _state == State.LUNGE and not _lunge_landed:
			_check_lunge_hit()
		elif _state == State.APPROACH and contact_damage:
			_check_contact_hit()
	_update_visuals()


func _update_state() -> void:
	var player := Player.find(get_tree())
	var to_player := (player.global_position - global_position) if player else Vector2.ZERO
	var fighting := player != null and not player.is_dead()
	var in_sight := fighting and to_player.length() <= sight_range
	var over := Clock.tick - _state_tick >= _state_ticks()
	# Com o Giorgino no chão, quem vinha para de vir, e ninguém cobre o desenho dele
	# na tela de derrota.
	if not fighting and _state in [State.APPROACH, State.WINDUP, State.THROW_WINDUP]:
		_enter(State.IDLE)
	match _state:
		State.IDLE:
			if in_sight:
				_enter(State.APPROACH)
		State.APPROACH:
			_approach_direction = _pursuit.heading(to_player) if walk_speed > 0.0 else Vector2.ZERO
			var moving := _approach_direction != Vector2.ZERO
			_look_direction = turned(_look_direction, _approach_direction if moving else to_player)
			if not in_sight:
				_enter(State.IDLE)
			elif _can_lunge(to_player):
				_look_direction = GameMath.snap_8(to_player)
				# Quem tem raiz não se ajeita antes do bote, então mira direto nele.
				_lunge_direction = to_player.normalized() if rooted else _look_direction
				_enter(State.WINDUP)
			elif _can_throw(to_player.length()):
				_enter(State.THROW_WINDUP)
		State.WINDUP:
			if over:
				_lunge_landed = false
				velocity = _lunge_direction * lunge_speed * SPEED_SCALE
				_enter(State.LUNGE)
		State.LUNGE:
			if over or (rooted and not _pursuit.stays_firm(_lunge_direction * ROOT_STEP)):
				_enter(State.RECOVER)
		State.THROW_WINDUP:
			_look_direction = GameMath.snap_8(to_player)
			if over:
				_throw(player.global_position)
				_enter(State.THROW_RECOVER)
		State.RECOVER, State.THROW_RECOVER, State.STAGGER:
			if over:
				_enter(State.APPROACH)
		State.DEAD:
			if respawn_time > 0.0 and over:
				reset()


## Ticks que o estado de agora dura. Parado ou andando, ele só muda por algo de
## fora, como a distância até o personagem.
func _state_ticks() -> int:
	var seconds := 0.0
	match _state:
		State.IDLE, State.APPROACH:
			return SpriteSheet.ENDLESS
		State.WINDUP:
			seconds = windup_time
		State.LUNGE:
			seconds = lunge_time
		State.RECOVER:
			seconds = recover_time
		State.THROW_WINDUP:
			seconds = throw_windup_time
		State.THROW_RECOVER:
			seconds = throw_recover_time
		State.STAGGER:
			return maxi(GameMath.ticks(stagger_time), _stun_until_tick - _state_tick)
		State.DEAD:
			seconds = respawn_time
	return GameMath.ticks(seconds)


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
	var target := _player_in_reach()
	if target:
		target.take_hit(damage, _lunge_direction)
		_lunge_landed = true


## Quem machuca ao encostar acerta sempre que toca o personagem. A
## invencibilidade depois do dano é o que espaça os golpes.
func _check_contact_hit() -> void:
	var target := _player_in_reach()
	if target:
		target.take_hit(damage, GameMath.snap_8(_to_player()))


## Dá o bote só quem não machuca ao encostar, de perto e com o caminho livre.
func _can_lunge(to_player: Vector2) -> bool:
	if contact_damage or to_player.length() > attack_range:
		return false
	if rooted and global_position.distance_to(_home) > ROOT_SLACK:
		return false
	return _pursuit.is_clear(to_player)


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
	Sfx.play(&"grenade_throw", self)
	var grenade := grenade_scene.instantiate() as Grenade
	FloorEffects.of(self).add_child(grenade)
	grenade.launch(global_position, art.top_height() - art.position.y, target)


## Troca de estado. A preparação do bote e da granada e o bote têm som.
func _enter(state: State) -> void:
	if state != _state:
		match state:
			State.WINDUP, State.THROW_WINDUP:
				Sfx.play(warning_sound, self)
			State.LUNGE:
				Sfx.play(&"enemy_lunge", self)
		if _state == State.APPROACH:
			_pursuit.pause()
	_state = state
	_state_tick = Clock.tick


## toward é para onde o último golpe foi. O inimigo some na hora, e a nuvem ou a
## queda no buraco fica no lugar dele.
func _die(toward := Vector2.ZERO) -> void:
	_enter(State.DEAD)
	velocity = Vector2.ZERO
	if fell_in_hole:
		art.fall()
	else:
		DeathPuff.spawn(art, _look_direction, _free_path(toward))
	visible = false
	_set_solid(false)
	died.emit(self)


## Até onde o último golpe joga o desenho dele, sem entrar na parede de trás. Quem tem
## raiz não sai do lugar.
func _free_path(toward: Vector2) -> Vector2:
	if rooted or toward == Vector2.ZERO:
		return Vector2.ZERO
	var path := toward.normalized() * clampf(LAST_PUSH / mass, PUSH_RANGE.x, PUSH_RANGE.y)
	var wall := move_and_collide(path, true)
	return wall.get_travel() if wall else path


## Escolhe a sequência e o clarão de cada estado: amarelo piscando na
## preparação, mais escuro parado depois de atacar e azulado preso pelo frisbee.
func _update_visuals() -> void:
	if _state == State.DEAD:
		return
	var elapsed := Clock.tick - _state_tick
	var left := _state_ticks() - elapsed
	var clip := &"idle"
	var color := Hit.NO_FLASH
	match _state:
		State.APPROACH:
			if velocity.length() > 2.0:
				clip = &"walk"
				elapsed = Clock.tick
		State.WINDUP:
			clip = &"windup"
		State.THROW_WINDUP:
			clip = &"throw_windup"
		State.LUNGE:
			clip = &"lunge"
		State.RECOVER:
			clip = &"recover"
			color = Hit.TIRED_FLASH
		State.THROW_RECOVER:
			clip = &"throw"
		State.STAGGER:
			clip = &"hit"
			if is_stunned():
				color = Hit.STUN_FLASH
	var warning := _state == State.WINDUP or _state == State.THROW_WINDUP
	art.dizzy = is_stunned()
	art.lift = _hover_height()
	_show(clip, _look_direction, elapsed, left, color, warning)
