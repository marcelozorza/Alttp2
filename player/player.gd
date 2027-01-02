class_name Player
extends MomentumBody
## O Giorgino: o movimento, a frente, as batidas, a vida e o que ele carrega.
##
## O movimento roda em _physics_process, que o Godot executa em passo fixo
## (60 vezes por segundo, padrão de Physics > Common > Physics Ticks Per Second).
## Assim o movimento é idêntico em qualquer máquina e taxa de quadros, condição
## para que técnicas avançadas de precisão sejam reproduzíveis. Pelo mesmo
## motivo, todos os tempos são contados em ticks. O movimento é sempre em 8
## direções, inclusive no analógico.
##
## Este arquivo decide a ordem de tudo num tick, e o resto fica em nós filhos,
## que só rodam quando ele chama:
## - sword (player/sword.gd): a varredura, o golpe carregado e a trava;
## - belt (player/toolbelt.gd): os botões de item e as cargas;
## - leap (player/leap.gd): o pulo da mola, os degraus e o que muda no ar;
## - sprint (player/sprint.gd): a corrida e o fôlego, desligados por enquanto;
## - wading (player/wading.gd): a água do mundo de fora, em que ele entra e anda;
## - art (player/player_art.gd): o desenho.
##
## A origem do nó fica no centro dos pés, e a colisão cobre só essa área.
## O corpo desenhado se estende para cima, o que permite passar por trás de
## objetos na perspectiva 3/4.
##
## Batidas seguem a física de MomentumBody. Uma batida forte, como a de uma
## explosão, arremessa o personagem, e ele só recupera o controle quando o
## atrito reduz a velocidade abaixo de recover_speed.
##
## Sem vida, ele cai e fica no chão (DEAD), e a tela de derrota recomeça a
## dungeon (ui/defeat_screen.gd). Quando a vida cai a low_health, um aviso
## discreto soa.
##
## Os parâmetros exportados podem ser ajustados com o jogo rodando, pela aba
## Remoto da árvore de cena, e o efeito é imediato.

## Perdeu toda a vida. A cena mostra a tela de derrota.
signal died
## Caiu por um buraco e já está no andar de baixo, no ar.
signal fell_through

enum State { WALK, RUN, KNOCKBACK, DEAD, FALL, FROZEN }
## Os buracos: o comum, o que leva ao andar de baixo e o de água, no gelo que quebrou.
enum Pit { COMMON, THROUGH, WATER }

const GROUP := &"player"

## Segundos entre o som da pancada e o aviso de vida baixa, para não se
## misturarem.
const LOW_HEALTH_DELAY := 0.3
## Lugar do corpo a partir dos pés, sem a espada.
const BODY_AREA := Rect2(-16.0, -48.0, 32.0, 50.0)
## Largura do desenho usada para a sombra no chão: o corpo, sem a espada.
const SHADOW_WIDTH := 34.0
## Centro da sombra, na altura dos pés do desenho.
const SHADOW_CENTER := Vector2(0.0, 7.0)
## Ticks da queda num buraco: o Giorgino encolhe até sumir e volta à última
## casa firme.
const FALL_TICKS := PitFall.TICKS
## Ticks congelado depois de cair na água de um lago (mechanics/ice_cracks.gd): "fica congelado
## durante 1 segundo" (Marcelo, 2026-12-27). Nada o fere nem o empurra nesse tempo.
const FREEZE_TICKS := 60
## Altura de que chega quem caiu no andar de baixo, em pixels.
const DROP_HEIGHT := 72.0
## A quantos pixels da borda da sala o empurrão de um golpe para.
const ROOM_EDGE := 1.0
## Os dois lados em que _corner_nudge procura a abertura.
const SIDES: Array[float] = [-1.0, 1.0]

@export_group("Andar")
## Velocidade máxima, em pixels por segundo.
@export_range(20.0, 600.0, 1.0) var walk_speed := 216.0
## Quantas vezes mais depressa ele anda com a espada carregada e o botão dela ainda apertado. É
## um truque que o jogo não conta em lugar nenhum (pedido de Marcelo em 2026-12-27).
@export_range(1.0, 2.0, 0.05) var charged_pace := 1.3
## Velocidade no pulo e no voo das orelhas. Separada da do andar porque a largura dos buracos
## e a força do vento contam com ela: é o que decide até onde cada item leva.
@export_range(20.0, 600.0, 1.0) var air_speed := 180.0
## Segundos para ir do repouso à velocidade máxima. Zero é arranque instantâneo.
@export_range(0.0, 1.0, 0.01) var acceleration_time := 0.0
## Segundos para parar a partir da velocidade máxima. Zero é parada instantânea.
@export_range(0.0, 1.0, 0.01) var deceleration_time := 0.0
## No chão de gelo: segundos para ir do repouso à velocidade máxima, e para
## parar a partir dela.
@export_range(0.0, 3.0, 0.01) var ice_acceleration_time := 0.5
@export_range(0.0, 3.0, 0.01) var ice_stop_time := 1.0

@export_group("Batidas")
## Velocidade, em pixels por segundo, abaixo da qual o personagem recupera o
## controle depois de arremessado.
@export_range(0.0, 400.0, 1.0) var recover_speed := 60.0

@export_group("Ataque")
## Segundos em que o personagem fica parado a cada golpe. Zero permite andar
## enquanto ataca.
@export_range(0.0, 0.5, 0.01) var attack_freeze_time := 0.1

@export_group("Vida")
## Pontos de vida.
@export_range(1, 40, 1) var max_health := 6
## Teto da vida máxima. Passado o teto, um coração só enche a vida.
@export_range(6, 40, 1) var max_health_cap := 24
## Pontos de vida ganhos com cada coração.
@export_range(1, 6, 1) var heart_bonus := 2
## Segundos de invencibilidade depois de tomar dano, com o personagem piscando.
@export_range(0.0, 3.0, 0.05) var invincibility_time := 1.0
## Vida em que, ao perder vida, soa o aviso discreto (pedido de Marcelo em
## 2026-11-07). Zero desliga.
@export_range(0, 40, 1) var low_health := 4
## Pontos de vida perdidos ao cair num buraco (pedido de Marcelo em
## 2026-12-04). Não passa pela escala de dano da dungeon.
@export_range(0, 10, 1) var hole_damage := 2
## Multiplica o dano de cada golpe recebido, arredondado para cima. A
## dungeon define (Chapter.DAMAGE_SCALE).
@export_range(1.0, 5.0, 0.5) var damage_scale := 1.0
## Ligado, nenhum golpe tira vida: a galeria de testes usa. A física da
## batida continua.
@export var invulnerable := false

@export_group("Itens")
## Ferramentas desde o início. Útil na sala de teste.
@export_flags("Bomba", "Chama", "Mola", "Chama forte", "Mola forte", "Bomba forte:256")
var starting_tools := 0

@export_group("Quinas")
## Distância máxima, em pixels, para escorregar pela quina ao esbarrar numa
## parede andando em linha reta. Zero desliga.
@export_range(0, 24, 1) var corner_tolerance := 12

## Direção para onde o personagem olha, sempre uma das 4 direções retas.
## Define para onde vão o golpe, a chama e a bomba. Segurar a ação
## lock_facing mantém a frente, o que permite andar de lado.
var facing := Vector2.DOWN
var health := 0
## Chaves pequenas guardadas. Cada porta trancada gasta uma.
var keys := 0

## Ligado enquanto o personagem pisa no chão de gelo. Quem decide é o gelo
## (mechanics/ice_field.gd).
var on_ice := false

## Quantas coisas mantêm o Giorgino acima do chão sem pular: as orelhas de
## voo enquanto o ritmo dura, a guia retrátil enquanto puxa. O buraco só
## derruba quem não está flutuando (is_floating).
var floating_sources := 0
## Verdadeiro com o céu aberto embaixo dele, onde não há sombra (GroundShadow).
var over_sky := false
## Ligado por quem o põe no mundo ao voltar de um desafio ou de casa: a direção que vinha
## apertada de lá não vale até ser solta ou virar outra. Sem isso, quem sai andando e segura o
## botão um instante a mais segue andando, e na VI Torre, a meia casa do barranco, cai dele.
var waits_release := false:
	set(waits):
		waits_release = waits
		_held = Vector2.ZERO
var state := State.WALK
## O buraco negro que o suga na queda em curso, ou nada num buraco comum.
var vortex: BlackHole

## A direção que vinha apertada, enquanto waits_release vale.
var _held := Vector2.ZERO
var _state_tick := 0
var _freeze_until_tick := 0
var _invincible_until_tick := 0
## Tick em que o aviso de vida baixa toca. Zero quando não há aviso à espera.
var _low_health_tick := 0
## Os itens dele, nos bits de Item.
var _tools := 0:
	set(bits):
		_tools = bits
		sword.grade = Item.sword_grade(bits)
## O buraco da queda em curso, e onde o Giorgino volta dela.
var _pit := Pit.COMMON
var _fall_back := Vector2.ZERO

@onready var art: PlayerArt = $Visual
@onready var sword: Sword = $Visual/Sword
@onready var belt: Toolbelt = $Toolbelt
@onready var leap: Leap = $Leap
@onready var sprint: Sprint = $Sprint
@onready var wading: Wading = $Wading


## O personagem da cena em curso, ou null nas telas sem ele.
static func find(tree: SceneTree) -> Player:
	return tree.get_first_node_in_group(GROUP) as Player


## O lugar do corpo no mundo.
func area() -> Rect2:
	return Rect2(global_position + BODY_AREA.position, BODY_AREA.size)


func _ready() -> void:
	add_to_group(GROUP)
	collision_layer = Layers.SCENERY
	collision_mask = Layers.SCENERY | Layers.ENEMY
	health = max_health
	_tools = starting_tools << 1


func _physics_process(delta: float) -> void:
	belt.recharge()
	_warn_low_health()
	var direction := Vector2.ZERO if _is_held() else _read_direction()
	_update_state(direction)
	if state == State.WALK or state == State.RUN:
		# A frente se atualiza antes do golpe, para que direção e ataque
		# apertados no mesmo tick golpeiem na nova direção.
		_update_facing(direction)
		if Input.is_action_just_pressed("attack"):
			if belt.is_flying():
				belt.deny(Item.Id.NONE)
			else:
				_attack()
		belt.use_pressed()
	if sword.update_charge(state == State.WALK and not is_airborne()):
		_charged_attack()
	if state == State.KNOCKBACK or state == State.DEAD:
		# Arremessado ou sem vida, sem controle, só perde o embalo que tinha.
		velocity = velocity.move_toward(Vector2.ZERO, friction * delta)
	elif _is_held():
		velocity = Vector2.ZERO
	else:
		_steer(direction, delta)
	leap.try_ledge(direction, delta)
	leap.pass_enemies()
	move_with_impacts()
	if state == State.KNOCKBACK:
		_stay_in_room()
	leap.fall(delta)
	wading.follow(direction)
	art.refresh()
	_look_down()


## Diz se o personagem tem a ferramenta. Recebe um Item.Id.
func has_tool(id: int) -> bool:
	return Item.has(_tools, id)


## Ferramentas, melhorias e chave grande, nos bits de Item.
func tool_bits() -> int:
	return _tools


## Devolve ao personagem o que o progresso salvo guarda, sem som: as
## ferramentas e a vida máxima, cheia.
func restore(tools: int, new_max_health: int) -> void:
	_tools = tools
	Loadout.place_owned(_tools)
	max_health = new_max_health
	health = max_health


## Recupera vida, até a máxima, sem mexer nela. É o que o ossinho deixado por
## um inimigo faz.
func heal(amount: int) -> void:
	if state == State.DEAD:
		return
	health = mini(health + amount, max_health)


## Recebe o item de um baú. Uma ferramenta passa a funcionar no seu botão, um
## coração aumenta a vida máxima e enche a vida, a chave pequena vai para o
## chaveiro, e a chave grande e as melhorias ficam para sempre, como uma
## ferramenta sem botão.
func give_item(id: int) -> void:
	if id == Item.Id.HEART:
		max_health = mini(max_health + heart_bonus, max_health_cap)
		health = max_health
		Sfx.play(&"item_heart")
	elif id == Item.Id.KEY:
		keys += 1
		Sfx.play(&"item_key")
	elif id in Item.PERMANENT:
		_tools = Item.collect(_tools, id)
		Loadout.place_owned(_tools)
		Sfx.play(&"item_tool")


## Gasta uma chave pequena, se houver. Diz se gastou.
func use_key() -> bool:
	if keys <= 0:
		return false
	keys -= 1
	return true


## Altura dos pés acima do chão, em pixels.
func get_height() -> float:
	return leap.height


func is_airborne() -> bool:
	return leap.is_airborne()


## No ar por pulo, levitação ou puxão da guia: passa por cima de buracos.
func is_floating() -> bool:
	return floating_sources > 0 or is_airborne()


## A velocidade do andar agora, em pixels por segundo, antes do que o atrasa.
func walk_pace() -> float:
	return walk_speed * (charged_pace if sword.is_charged() else 1.0)


## Verdadeiro logo depois de tomar dano.
func is_invincible() -> bool:
	return Clock.tick < _invincible_until_tick


## Sem vida, deitado, à espera da tela de derrota.
func is_dead() -> bool:
	return state == State.DEAD


## Arremessado por uma batida, sem controle. O tempo de voo das orelhas espera
## enquanto isso dura (items/ears.gd).
func is_knocked_back() -> bool:
	return state == State.KNOCKBACK


## Recebe a batida de outro corpo. Uma batida forte arremessa o personagem,
## a menos que ele esteja caído ou caindo, casos em que só muda de embalo.
func add_impact_velocity(delta_velocity: Vector2) -> void:
	velocity += delta_velocity
	if delta_velocity.length() > recover_speed and not _is_down():
		_enter(State.KNOCKBACK)


func _on_impacts(new_velocity: Vector2, rebound: float) -> void:
	velocity = new_velocity
	if rebound > recover_speed and not _is_down():
		_enter(State.KNOCKBACK)


## Recebe um ataque. Durante a invencibilidade e correndo, ataques são
## ignorados. O empurrão vem separado, pela física da batida. Sem vida, o
## personagem cai e avisa a cena, que mostra a tela de derrota.
func take_hit(amount: int, direction: Vector2, _kind := Hit.Kind.SWORD) -> void:
	if _is_down() or is_invincible() or invulnerable:
		return
	if sprint.invincible and state == State.RUN:
		return
	art.spark(direction)
	_lose_health(ceili(amount * damage_scale))


## Caindo num buraco ou congelado: ele não sai do lugar.
func _is_held() -> bool:
	return state == State.FALL or state == State.FROZEN


## Sem vida, caindo ou congelado: nenhum golpe o atinge e nada o empurra.
func _is_down() -> bool:
	return state == State.DEAD or _is_held()


## Tira vida, liga a invencibilidade e, sem vida, derruba o personagem.
func _lose_health(amount: int) -> void:
	health -= amount
	_invincible_until_tick = Clock.tick + GameMath.ticks(invincibility_time)
	if health <= 0:
		health = 0
		_low_health_tick = 0
		Sfx.play(&"down")
		_enter(State.DEAD)
		died.emit()
	else:
		Sfx.play(&"hurt")
		if low_health > 0 and health <= low_health and health + amount > low_health:
			_low_health_tick = Clock.tick + GameMath.ticks(LOW_HEALTH_DELAY)


## Empurrão de vento (mechanics/wind.gd): desloca o personagem sem tirar o
## controle dele, parando em paredes.
func shove(motion: Vector2) -> void:
	if not _is_down():
		move_and_collide(motion)


## Toca o aviso de vida baixa na hora marcada por take_hit.
func _warn_low_health() -> void:
	if _low_health_tick > 0 and Clock.tick >= _low_health_tick:
		_low_health_tick = 0
		Sfx.play(&"low_health")


## Trava a espada por alguns segundos. Durante a invencibilidade, nada
## acontece.
func lock_sword(seconds: float) -> void:
	if not is_invincible():
		sword.lock(GameMath.ticks(seconds))


## Golpe de espada, a varredura à frente. Correr e atacar encerra a corrida.
## Com a espada travada, o aperto só faz a barra da trava piscar.
func _attack() -> void:
	if sword.is_locked():
		sword.deny()
		return
	if state == State.RUN:
		_enter(State.WALK)
	sword.attack(facing)
	Sfx.play(&"sword_swing")
	_freeze_until_tick = Clock.tick + GameMath.ticks(attack_freeze_time)


func _charged_attack() -> void:
	sword.charged_attack(facing)
	Sfx.play(&"sword_charged")
	_freeze_until_tick = Clock.tick + GameMath.ticks(sword.charged_time())


## Cai num buraco (world/hole_field.gd): encolhe por FALL_TICKS, sem
## controle, e volta em back, com hole_damage pontos a menos e a
## invencibilidade de um golpe. No que leva ao andar de baixo, back é onde se cai nele, e a
## queda não custa vida. Da água, ele volta congelado.
func fall_into_hole(back: Vector2, pit := Pit.COMMON) -> void:
	if _is_down():
		return
	_fall_back = back
	_pit = pit
	vortex = BlackHole.under(get_tree(), global_position)
	velocity = Vector2.ZERO
	var sounds := {Pit.THROUGH: &"fall_through", Pit.WATER: &"splash"}
	Sfx.play(sounds.get(pit, &"sucked" if vortex else &"fall"))
	_enter(State.FALL)


func _end_fall() -> void:
	global_position = _fall_back
	velocity = Vector2.ZERO
	_enter(State.WALK)
	if _pit == Pit.THROUGH:
		leap.drop_from(DROP_HEIGHT)
		fell_through.emit()
		return
	if not invulnerable and hole_damage > 0:
		_lose_health(hole_damage)
	if _pit == Pit.WATER and state != State.DEAD:
		Sfx.play(&"freeze")
		_enter(State.FROZEN)


## O gelo estoura, e ele tem a folga de quem acaba de apanhar para sair dali.
func _thaw() -> void:
	Sfx.play(&"thaw")
	velocity = Vector2.ZERO
	_invincible_until_tick = Clock.tick + GameMath.ticks(invincibility_time)
	_enter(State.WALK)


func _steer(direction: Vector2, delta: float) -> void:
	var move_direction := direction
	var speed := air_speed if is_floating() else walk_pace()
	if state == State.RUN:
		speed = sprint.speed
	if sprint.is_tired():
		speed = sprint.tired_speed
	speed *= HandFan.speed_factor(self) * wading.pace()
	if belt.is_flying():
		speed *= belt.ears.pace()
	if Clock.tick < _freeze_until_tick:
		# Parado durante o golpe, mas ainda pode virar para o próximo.
		move_direction = Vector2.ZERO
	_update_velocity(move_direction, speed, delta)
	# No gelo o empurrão até a abertura não vale, então nem se procura.
	if on_ice:
		return
	var nudge := _corner_nudge(move_direction, speed, delta)
	if nudge != Vector2.ZERO:
		velocity = nudge


## Lê a entrada e a reduz a uma das 8 direções, com as diagonais normalizadas.
func _read_direction() -> Vector2:
	var raw := Input.get_vector("move_left", "move_right", "move_up", "move_down")
	if waits_release:
		if _held == Vector2.ZERO:
			_held = raw
		# O produto é positivo na mesma direção e nas diagonais dela, e zero com nada apertado.
		if raw.dot(_held) > 0.0:
			return Vector2.ZERO
		waits_release = false
	if Leash.is_out(self):
		return Vector2.ZERO
	if wading.way != Vector2.ZERO:
		return wading.way
	return GameMath.snap_8(raw)


## Andar vira corrida, e a corrida, andar, como sprint decide. O arremesso por
## batida interrompe qualquer estado e termina em andar.
func _update_state(direction: Vector2) -> void:
	sprint.read(direction)
	match state:
		State.WALK:
			if sprint.starts():
				_enter(State.RUN)
		State.RUN:
			if not sprint.goes_on():
				_enter(State.WALK)
		State.KNOCKBACK:
			if velocity.length() <= recover_speed:
				_enter(State.WALK)
		State.FALL:
			if ticks_in_state() >= PitFall.ticks_in(vortex):
				_end_fall()
		State.FROZEN:
			if ticks_in_state() >= FREEZE_TICKS:
				_thaw()
	if not sprint.breathe(state == State.RUN):
		_enter(State.WALK)


## O empurrão de um golpe para na borda da sala. Marcelo entrou na sala do fogo do moinho, bateu
## nele e voltou à anterior sem ver no que tinha batido (2026-12-26).
func _stay_in_room() -> void:
	var chapter := Chapter.find(get_tree())
	if not chapter:
		return
	var room := chapter.rooms.pixels(chapter.rooms.current).grow(-ROOM_EDGE)
	var kept := global_position.clamp(room.position, room.end)
	if kept.x != global_position.x:
		velocity.x = 0.0
	if kept.y != global_position.y:
		velocity.y = 0.0
	global_position = kept


## Troca de estado. Começar a correr tem som próprio.
func _enter(next: State) -> void:
	if next == State.RUN and state != next:
		Sfx.play(&"dash")
	state = next
	_state_tick = Clock.tick
	queue_redraw()


func ticks_in_state() -> int:
	return Clock.tick - _state_tick


func _update_facing(direction: Vector2) -> void:
	if direction == Vector2.ZERO or Input.is_action_pressed("lock_facing"):
		return
	if HandFan.holds(self):
		return
	var horizontal := Vector2(signf(direction.x), 0.0)
	var vertical := Vector2(0.0, signf(direction.y))
	if direction.x != 0.0 and direction.y != 0.0:
		# Na diagonal, mantém a frente atual se ela fizer parte da diagonal.
		if facing == horizontal or facing == vertical:
			return
		facing = vertical
	else:
		facing = horizontal if direction.x != 0.0 else vertical


func _update_velocity(direction: Vector2, speed: float, delta: float) -> void:
	var target := direction * speed
	var time_to_full := acceleration_time if direction != Vector2.ZERO else deceleration_time
	if on_ice:
		# No gelo o personagem escorrega: demora a pegar velocidade e a parar.
		time_to_full = ice_acceleration_time if direction != Vector2.ZERO else ice_stop_time
	if time_to_full <= 0.0:
		velocity = target
	else:
		velocity = velocity.move_toward(target, speed / time_to_full * delta)


## Ao esbarrar numa parede andando em linha reta, procura a abertura mais
## próxima dentro de corner_tolerance pixels para cada lado. Se achar, devolve
## a velocidade que empurra o personagem até ela, limitada para não passar do
## ponto quando falta menos de um passo.
func _corner_nudge(direction: Vector2, speed: float, delta: float) -> Vector2:
	if corner_tolerance <= 0 or direction == Vector2.ZERO:
		return Vector2.ZERO
	if direction.x != 0.0 and direction.y != 0.0:
		return Vector2.ZERO
	var forward := direction * speed * delta
	if not test_move(global_transform, forward):
		return Vector2.ZERO
	var perpendicular := Vector2.DOWN if direction.y == 0.0 else Vector2.RIGHT
	for offset: int in range(1, corner_tolerance + 1):
		for side: float in SIDES:
			var shift := perpendicular * side * offset
			if test_move(global_transform, shift):
				continue
			if not test_move(global_transform.translated(shift), forward):
				return perpendicular * side * minf(speed, offset / delta)
	return Vector2.ZERO


## O lugar da sombra no chão, sob os pés. Voando, ela salta a cada batida das orelhas e
## encolhe até a seguinte.
func _shadow() -> Rect2:
	var beat := belt.ears.shadow_beat() if belt.ears else 1.0
	return GroundShadow.around(SHADOW_CENTER, SHADOW_WIDTH * beat)


## No ar, o piso acaba embaixo dele sem que ele mude de estado, e a sombra tem de sumir ali.
func _look_down() -> void:
	var over := GroundShadow.is_over_sky(self, _shadow())
	if over != over_sky:
		over_sky = over
		queue_redraw()


## A sombra. No pulo ela fica no chão enquanto o corpo sobe. Dentro da água não há.
func _draw() -> void:
	if not is_dead() and state != State.FALL and not wading.is_in:
		GroundShadow.lay(self, _shadow())
