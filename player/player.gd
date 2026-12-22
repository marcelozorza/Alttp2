# gdlint: disable=max-file-lines,max-public-methods
class_name Player
extends MomentumBody
## Personagem controlado pelo jogador.
##
## O movimento roda em _physics_process, que o Godot executa em passo fixo
## (60 vezes por segundo, padrão de Physics > Common > Physics Ticks Per Second).
## Assim o movimento é idêntico em qualquer máquina e taxa de quadros, condição
## para que técnicas avançadas de precisão sejam reproduzíveis. Pelo mesmo
## motivo, todos os tempos (duplo toque, pulo, trava da espada) são contados em
## ticks.
##
## O movimento é sempre em 8 direções, inclusive no analógico.
##
## A origem do nó fica no centro dos pés, e a colisão cobre só essa área.
## O corpo desenhado se estende para cima, o que permite passar por trás de
## objetos na perspectiva 3/4.
##
## Batidas seguem a física de MomentumBody. Uma batida forte, como correr
## contra uma parede, arremessa o personagem para trás, e ele só recupera o
## controle quando o atrito reduz a velocidade abaixo de recover_speed.
##
## O jogo é feito para o controle, com a espada e cada ferramenta no seu
## próprio botão, definidos no mapa de entrada do projeto. O botão de uma
## ferramenta não faz nada antes de o personagem tê-la. Uma melhoria, como a
## chama forte ou a mola forte, não ganha botão: muda o que a ferramenta faz. A
## chama e a bomba têm cargas, que voltam todas juntas depois de um tempo sem
## uso (ver player/tool_charges.gd). A espada não tem limite. A mola tem 3
## pulos e descansa 2 s depois do terceiro (pedido de Marcelo em 2026-11-08,
## jogando). A mola dá um pulo vertical: o personagem sobe no eixo da câmera, cresce na tela e
## mantém o mesmo controle do chão, sem ganhar distância. Com ela, ele sobe
## degraus altos, e com a mola forte o pulo é mais alto e demorado, e sobe o
## degrau duplo (ver obstacles/ledge.gd).
##
## A espada pode ficar travada por um tempo, como faz a granada do ugly. Uma
## barra magenta acima da cabeça mostra quanto falta, e as ferramentas seguem
## funcionando.
##
## Sem vida, o personagem cai e fica no chão (DEAD) até a tela de derrota
## chamar respawn(), que o devolve ao ponto de reaparecer com a vida cheia.
## Quando a vida cai a low_health, um aviso discreto soa.
##
## No ar, o personagem passa por cima dos inimigos comuns: troca para a camada
## AIR, que os inimigos não veem, e deixa de ver a camada deles (ver
## physics/layers.gd). O bote de um inimigo também não o alcança no ar. Ao
## cair em cima de um inimigo, segue passando até sair de cima, para não ser
## empurrado para fora dele de uma vez.
##
## Os parâmetros exportados podem ser ajustados com o jogo rodando, pela aba
## Remoto da árvore de cena, e o efeito é imediato.

## Perdeu toda a vida. A cena mostra a tela de derrota.
signal died

enum State { WALK, RUN, KNOCKBACK, DEAD, FALL }

## Clarão sobre o desenho do Giorgino sem vida (util/flash.gdshader). A
## corrida não tem tom: o desenho inclinado e os passos rápidos bastam
## (pedido de Marcelo em 2026-11-08).
const DEAD_FLASH := Color(0.16, 0.12, 0.28, 0.4)
## Clarão leve em volta dele, para nunca sumir no escuro.
const LIGHT_REACH := 110.0
const LIGHT_COLOR := Color(0.34, 0.32, 0.36)
const SHEET := preload("res://art/giorgino.res")
## Sujo da gosma da granada do ugly, enquanto a espada está travada (pedido de
## Marcelo em 2026-11-08: a gosma tem que ser desenho).
const GOO_SHEET := preload("res://art/giorgino_goo.res")
## Parado, ele pisca por alguns ticks de tempos em tempos.
const BLINK_EVERY := 190
const BLINK_TICKS := 7
## Ticks entre os sons de passo da corrida.
const RUN_STEP_TICKS := 9
## Gotas de suor do cansaço, alternadas a cada SWEAT_TICKS.
const SWEAT_FRAMES: Array[Texture2D] = [
	preload("res://art/tired_sweat_1.res"), preload("res://art/tired_sweat_2.res")
]
const SWEAT_TICKS := 8
## Cor da espada travada. A granada do ugly usa a mesma cor.
const SWORD_LOCK_COLOR := Color(0.95, 0.35, 0.85, 1.0)
## Cor da barra da trava ao apertar o ataque com a espada travada.
const SWORD_DENIED_COLOR := Color(1.0, 1.0, 1.0, 1.0)
## Ticks em que a barra da trava fica branca depois de um aperto sem efeito.
const SWORD_DENIED_TICKS := 6
const BOMB_SCENE := preload("res://items/bomb.tscn")
const FIREBALL_SCENE := preload("res://items/fireball.tscn")
## Desvios laterais, em pixels, tentados ao cruzar um degrau desalinhado.
const LEDGE_SEARCH := [
	0, -1, 1, -2, 2, -3, 3, -4, 4, -5, 5, -6, 6, -7, 7, -8, 8, -9, 9, -10, 10, -11, 11, -12, 12
]
## Quanto o desenho alcança a posição real por tick depois de cruzar um degrau.
const VISUAL_CATCH_UP := 3.0
## Segundos entre o som da pancada e o aviso de vida baixa, para não se
## misturarem.
const LOW_HEALTH_DELAY := 0.3
## Largura do desenho usada para a sombra no chão: o corpo, sem a espada.
const SHADOW_WIDTH := 34.0
## Centro da sombra, na altura dos pés do desenho.
const SHADOW_CENTER := Vector2(0.0, 7.0)
## Tom e ritmo do pisca do golpe carregado.
const CHARGED_FLASH := Color(1.0, 0.95, 0.7, 0.55)
const CHARGED_BLINK_TICKS := 8
## Tick de um aperto que não está valendo.
const NO_HOLD := -1
## Ticks da queda num buraco: o Giorgino encolhe até sumir e volta à última
## casa firme.
const FALL_TICKS := 24
## Quanto o desenho afunda na queda, em pixels.
const FALL_SINK := 10.0

@export_group("Andar")
## Velocidade máxima, em pixels por segundo.
@export_range(20.0, 600.0, 1.0) var walk_speed := 180.0
## Segundos para ir do repouso à velocidade máxima. Zero é arranque instantâneo.
@export_range(0.0, 1.0, 0.01) var acceleration_time := 0.0
## Segundos para parar a partir da velocidade máxima. Zero é parada instantânea.
@export_range(0.0, 1.0, 0.01) var deceleration_time := 0.0
## No chão de gelo: segundos para ir do repouso à velocidade máxima, e para
## parar a partir dela.
@export_range(0.0, 3.0, 0.01) var ice_acceleration_time := 0.6
@export_range(0.0, 3.0, 0.01) var ice_stop_time := 1.2

@export_group("Correr")
## Corrida com dois toques, desligada por enquanto (pedido de Marcelo em
## 2026-12-04: "a corrida com dois toques não tem utilidade"). Desligada, o
## toque duplo não faz nada, e com ele somem o fôlego, o cansaço e a
## invencibilidade da corrida. O código fica para quando a corrida voltar, e
## a bancada dos mecanismos liga a corrida só para conferir a placa de tempo.
@export var run_enabled := false
## Velocidade da corrida, em pixels por segundo.
@export_range(20.0, 800.0, 1.0) var run_speed := 300.0
## Tempo máximo, em segundos, entre os dois toques na mesma direção para
## começar a correr. A corrida dura enquanto a direção estiver pressionada.
@export_range(0.1, 0.5, 0.01) var double_tap_window := 0.3
## Ligado, dá para mudar de direção correndo, para os lados ou em diagonal.
## Desligado, a corrida é em linha reta e termina ao mudar de direção. Em
## qualquer caso, apertar uma direção com componente para trás cancela a
## corrida, como uma freada.
@export var run_can_steer := true
## Segundos de corrida contínua até o personagem cansar. Zero desliga o
## fôlego, e ele corre sem limite.
@export_range(0.0, 20.0, 0.5) var run_time := 3.0
## Segundos andando ou parado para recuperar o fôlego todo depois de cansar.
## Cansado, o duplo toque não faz nada, e nada aparece na tela de propósito
## (pedido de Marcelo em 2026-11-06): é só a sensação de ter de esperar.
@export_range(0.0, 20.0, 0.5) var run_rest_time := 4.0
## Segundos de cansaço depois que o fôlego acaba (pedido de Marcelo em
## 2026-11-11): ele anda a tired_speed, mais lento que o andar normal, e
## gotas de suor saltam da cabeça. Zero desliga o cansaço.
@export_range(0.0, 10.0, 0.5) var tired_time := 3.0
## Velocidade andando cansado, em pixels por segundo.
@export_range(20.0, 600.0, 1.0) var tired_speed := 100.0
## Correndo, nenhum ataque tira vida (decisão de Marcelo em 2026-11-06): a
## corrida é a esquiva, e o fôlego é o que a limita. A física da batida
## continua, então correr contra um inimigo ainda ricocheteia.
@export var run_invincible := true
## Ligado, nenhum golpe tira vida: a galeria de testes usa. A física da
## batida continua.
@export var invulnerable := false
## Multiplica o dano de cada golpe recebido, arredondado para cima. A
## dungeon define (Chapter.DAMAGE_SCALE).
@export_range(1.0, 5.0, 0.5) var damage_scale := 1.0

@export_group("Batidas")
## Velocidade, em pixels por segundo, abaixo da qual o personagem recupera o
## controle depois de arremessado.
@export_range(0.0, 400.0, 1.0) var recover_speed := 60.0

@export_group("Ataque")
## Segundos em que o personagem fica parado a cada golpe. Zero permite andar
## enquanto ataca.
@export_range(0.0, 0.5, 0.01) var attack_freeze_time := 0.1
## Golpe carregado (pedido de Marcelo em 2026-12-03): segurar o botão de
## ataque por mais de charge_time segundos e soltar dá um golpe mais forte,
## um giro inteiro em volta (ver Sword.charged_attack). Carregado, o Giorgino
## pisca claro. Zero desliga. Era 1 s, e Marcelo achou que não combinava com
## a velocidade dos ataques (2026-12-04): agora 0,5 s.
@export_range(0.0, 3.0, 0.05) var charge_time := 0.5
## Segundos parado depois do giro do golpe carregado, além dos do próprio
## giro. É o que o deixa mais lento que o golpe comum.
@export_range(0.0, 0.5, 0.01) var charged_recover_time := 0.1

@export_group("Vida")
## Pontos de vida.
@export_range(1, 40, 1) var max_health := 6
## Teto da vida máxima. Passado o teto, um coração só enche a vida. Duas
## linhas de HEALTH_ROW pontos no HUD.
@export_range(6, 40, 1) var max_health_cap := 24
## Segundos de invencibilidade depois de tomar dano, com o personagem piscando.
@export_range(0.0, 3.0, 0.05) var invincibility_time := 1.0
## Vida em que, ao perder vida, soa o aviso discreto (pedido de Marcelo em
## 2026-11-07). Zero desliga.
@export_range(0, 40, 1) var low_health := 4
## Pontos de vida perdidos ao cair num buraco (pedido de Marcelo em
## 2026-12-04). Não passa pela escala de dano da dungeon.
@export_range(0, 10, 1) var hole_damage := 2

@export_group("Ferramentas")
## Altura do pulo da mola, em pixels. Com o passo fixo, o pico real fica um
## pouco abaixo (41 px para 44). Precisa passar da altura dos degraus, que é
## de 32 pixels.
@export_range(16.0, 96.0, 1.0) var jump_height := 44.0
## Tempo no ar do pulo, em segundos.
@export_range(0.2, 1.5, 0.05) var jump_time := 0.5
## Quanto o personagem cresce no alto do pulo comum, por estar mais perto da
## câmera. O pulo da mola forte cresce na mesma proporção, logo mais.
@export_range(0.0, 1.0, 0.05) var jump_growth := 0.25
## Altura do pulo com a mola forte, em pixels. Precisa passar da altura do
## degrau duplo, que é de 32 pixels.
@export_range(16.0, 128.0, 1.0) var strong_jump_height := 80.0
## Tempo no ar do pulo com a mola forte, em segundos.
@export_range(0.2, 1.5, 0.05) var strong_jump_time := 0.65
## Bolas de fogo seguidas antes de a chama precisar recarregar.
@export_range(1, 10, 1) var fire_charges := 5
## Segundos sem usar a chama até todas as cargas voltarem.
@export_range(0.5, 10.0, 0.5) var fire_recharge_time := 3.0
## Bombas seguidas antes de a bomba precisar recarregar.
@export_range(1, 10, 1) var bomb_charges := 2
## Segundos sem usar a bomba até todas as cargas voltarem.
@export_range(0.5, 10.0, 0.5) var bomb_recharge_time := 3.0
## Pulos seguidos da mola antes do descanso, e segundos do descanso. Zero
## tira o limite: o pulo funciona sem parar (pedido de Marcelo em 2026-11-12,
## depois de jogar com 3 pulos e 2 s de descanso).
@export_range(0, 10, 1) var jump_charges := 0
@export_range(0.5, 10.0, 0.5) var jump_recharge_time := 2.0
## Bombas no chão ao mesmo tempo, além do limite das cargas.
@export_range(1, 5, 1) var max_bombs := 2
## Pontos de vida ganhos com cada coração.
@export_range(1, 6, 1) var heart_bonus := 2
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

## Última ferramenta pedida sem carga e o tick do pedido. O HUD lê.
var denied_tool := -1
## Quantas coisas mantêm o Giorgino acima do chão sem pular: as orelhas de
## voo enquanto o ritmo dura, a guia retrátil enquanto puxa. O buraco só
## derruba quem não está flutuando (is_floating).
var floating_sources := 0
## Cargas da chama e da bomba. Públicas porque as combinações da coleira de
## fusão (items/fusion.gd) gastam as duas.
var fire_supply := ToolCharges.new()
var bomb_supply := ToolCharges.new()
var denied_tick := -1000

var _state := State.WALK
var _state_tick := 0
var _run_direction := Vector2.ZERO
## Fôlego, de 0 (cansado) a 1 (cheio).
var _breath := 1.0
## Cansado: sem correr até o fôlego encher de novo.
var _winded := false
var _tired_until_tick := -1000
var _previous_direction := Vector2.ZERO
var _last_press_direction := Vector2.ZERO
var _last_press_tick := 0
var _freeze_until_tick := 0
var _invincible_until_tick := 0
## Tick em que o aviso de vida baixa toca. Zero quando não há aviso à espera.
var _low_health_tick := 0
## No ar, ou no chão ainda em cima de um inimigo.
var _passing_enemies := false
var _tools := 0
var _z := 0.0
var _z_velocity := 0.0
var _visual_offset := 0.0
var _drawn_height := 0.0
## Altura e tempo do pulo em andamento, da mola comum ou da forte. Fora de um
## pulo, os da mola comum, que também regem a queda de um degrau.
var _air_height := 44.0
var _air_time := 0.5
var _sword_lock_until_tick := 0
var _sword_lock_ticks := 1
var _sword_denied_tick := -1000
## Tick em que o botão de ataque foi apertado e segue apertado. NO_HOLD
## quando não há.
var _attack_hold_tick := NO_HOLD
var _jump_charges := ToolCharges.new()
## Passo mostrado no último tick, para o som de cada passo tocar uma vez.
var _last_step := 0
## Orelhas de voo, criadas na primeira batida (items/ears.gd).
var _ears: Ears
## Onde o Giorgino volta depois de cair num buraco.
var _fall_back := Vector2.ZERO
## Última bomba posta, para a bola de fogo do mesmo tick não a acender.
var _fresh_bomb: Bomb

@onready var _visual: Node2D = $Visual
@onready var _art: Sprite2D = $Visual/Art
@onready var _sword: Sword = $Visual/Sword
@onready var _sword_lock_bar: ColorRect = $Visual/SwordLock
@onready var _sweat: Sprite2D = $Visual/Sweat
@onready var _sword_lock_width: float = _sword_lock_bar.size.x
@onready var _feet: CollisionShape2D = $Feet


func _ready() -> void:
	Lighting.add(self, LIGHT_REACH, LIGHT_COLOR)
	add_to_group("player")
	collision_layer = Layers.SCENERY
	collision_mask = Layers.SCENERY | Layers.ENEMY
	health = max_health
	_tools = starting_tools << 1
	_air_height = jump_height
	_air_time = jump_time


func _physics_process(delta: float) -> void:
	_recharge_tools()
	_warn_low_health()
	var direction := _read_direction()
	if _state == State.FALL:
		direction = Vector2.ZERO
	_update_state(direction)
	_breathe()
	var in_control := _state == State.WALK or _state == State.RUN
	if in_control:
		# A frente se atualiza antes do golpe, para que direção e ataque
		# apertados no mesmo tick golpeiem na nova direção.
		_update_facing(direction)
		if Input.is_action_just_pressed("attack") and not _is_flying():
			_attack()
			_attack_hold_tick = Clock.tick
		_use_tools()
	_update_charge(in_control)
	if _state == State.KNOCKBACK:
		# Arremessado, sem controle, até o atrito parar o personagem.
		velocity = velocity.move_toward(Vector2.ZERO, friction * delta)
	elif _is_down():
		# Sem vida, só perde o embalo que tinha.
		velocity = velocity.move_toward(Vector2.ZERO, friction * delta)
	elif _state == State.FALL:
		velocity = Vector2.ZERO
	else:
		_steer(direction, delta)
	_try_ledge(direction, delta)
	_pass_enemies()
	move_with_impacts()
	_update_height(delta)
	_update_visuals()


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
	max_health = new_max_health
	health = max_health


## Cargas que restam da ferramenta, ou -1 se ela não usa cargas. Recebe um
## Item.Id.
func charges_left(id: int) -> int:
	match id:
		Item.Id.FIRE:
			return fire_supply.left(fire_charges)
		Item.Id.BOMB:
			return bomb_supply.left(bomb_charges)
		Item.Id.SPRING:
			return _jump_charges.left(jump_charges) if jump_charges > 0 else 1
	return -1


## Cargas da ferramenta cheia, ou 0 se ela não usa cargas. Recebe um Item.Id.
func max_charges(id: int) -> int:
	match id:
		Item.Id.FIRE:
			return fire_charges
		Item.Id.BOMB:
			return bomb_charges
		Item.Id.SPRING:
			return jump_charges
	return 0


## Recupera vida, até a máxima, sem mexer nela. É o que o ossinho deixado por
## um inimigo faz.
func heal(amount: int) -> void:
	if _state == State.DEAD:
		return
	health = mini(health + amount, max_health)
	Sfx.play(&"item_heart")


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
		Sfx.play(&"item_tool")


## Gasta uma chave pequena, se houver. Diz se gastou.
func use_key() -> bool:
	if keys <= 0:
		return false
	keys -= 1
	return true


## Altura dos pés acima do chão, em pixels.
func get_height() -> float:
	return _z


func is_airborne() -> bool:
	return _z > 0.0 or _z_velocity > 0.0


## Sem vida, caído, à espera da tela de derrota.
## Verdadeiro nos segundos de cansaço depois que o fôlego da corrida acaba.
func is_tired() -> bool:
	return Clock.tick < _tired_until_tick


func is_dead() -> bool:
	return _state == State.DEAD


## Arremessado por uma batida, sem controle. As orelhas de voo seguram o
## ritmo enquanto isso dura (items/ears.gd).
func is_knocked_back() -> bool:
	return _state == State.KNOCKBACK


## Recebe a batida de outro corpo. Uma batida forte arremessa o personagem,
## a menos que ele esteja caído, caso em que só muda de embalo.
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
func take_hit(amount: int, _direction: Vector2, _kind := Hit.Kind.SWORD) -> void:
	if _state == State.DEAD or Clock.tick < _invincible_until_tick:
		return
	if run_invincible and _state == State.RUN:
		return
	if invulnerable:
		return
	_lose_health(ceili(amount * damage_scale))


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
	if _state != State.DEAD:
		move_and_collide(motion)


## Toca o aviso de vida baixa na hora marcada por take_hit.
func _warn_low_health() -> void:
	if _low_health_tick > 0 and Clock.tick >= _low_health_tick:
		_low_health_tick = 0
		Sfx.play(&"low_health")


## No ar, troca de camada para passar por cima dos inimigos. De volta ao chão,
## volta à camada comum assim que não houver inimigo embaixo dos pés.
func _pass_enemies() -> void:
	if is_airborne():
		_set_passing_enemies(true)
	elif _passing_enemies and not _touches_enemy():
		_set_passing_enemies(false)


func _set_passing_enemies(passing: bool) -> void:
	if passing == _passing_enemies:
		return
	_passing_enemies = passing
	collision_layer = Layers.AIR if passing else Layers.SCENERY
	collision_mask = Layers.SCENERY if passing else Layers.SCENERY | Layers.ENEMY


## Diz se os pés estão sobre algum inimigo comum.
func _touches_enemy() -> bool:
	var query := PhysicsShapeQueryParameters2D.new()
	query.shape = _feet.shape
	query.transform = Transform2D(0.0, global_position + _feet.position)
	query.collision_mask = Layers.ENEMY
	return not get_world_2d().direct_space_state.intersect_shape(query, 1).is_empty()


## Sem vida: deitado, sem controle e sem arremesso.
func _is_down() -> bool:
	return _state == State.DEAD


## Trava a espada por alguns segundos. Durante a invencibilidade, nada
## acontece. Uma trava nova nunca encurta a que já existe.
func lock_sword(seconds: float) -> void:
	var now := Clock.tick
	if now < _invincible_until_tick:
		return
	var until := now + GameMath.ticks(seconds)
	if until > _sword_lock_until_tick:
		_sword_lock_until_tick = until
		_sword_lock_ticks = maxi(until - now, 1)
		Sfx.play(&"sword_lock")


func is_sword_locked() -> bool:
	return Clock.tick < _sword_lock_until_tick


## Golpe de espada, a varredura à frente. Correr e atacar encerra a corrida.
## Com a espada travada, o aperto só faz a barra da trava piscar.
func _attack() -> void:
	if is_sword_locked():
		_sword_denied_tick = Clock.tick
		Sfx.play(&"sword_denied")
		return
	if _state == State.RUN:
		_enter(State.WALK)
	_sword.strong = has_tool(Item.Id.STRONG_SWORD)
	_sword.attack(facing)
	Sfx.play(&"sword_swing")
	_freeze_until_tick = Clock.tick + GameMath.ticks(attack_freeze_time)


## Carga do golpe: conta enquanto o botão de ataque segue apertado desde o
## golpe comum. Só no chão e andando. Correr, pular, perder o controle ou a
## trava da espada desfazem a carga. Soltar o botão com a carga completa dá o
## golpe carregado.
func _update_charge(in_control: bool) -> void:
	if _attack_hold_tick == NO_HOLD:
		return
	var holding := (
		in_control
		and charge_time > 0.0
		and _state == State.WALK
		and not is_airborne()
		and not is_sword_locked()
	)
	if not holding:
		_attack_hold_tick = NO_HOLD
		return
	if Input.is_action_pressed("attack"):
		return
	var charged := is_charged()
	_attack_hold_tick = NO_HOLD
	if charged:
		_charged_attack()


## Verdadeiro com o botão de ataque apertado há mais de charge_time.
func is_charged() -> bool:
	return (
		_attack_hold_tick != NO_HOLD
		and Clock.tick - _attack_hold_tick > GameMath.ticks(charge_time)
	)


func _charged_attack() -> void:
	_sword.strong = has_tool(Item.Id.STRONG_SWORD)
	_sword.charged_attack(facing)
	Sfx.play(&"sword_charged")
	var seconds := _sword.charged_time() + charged_recover_time
	_freeze_until_tick = Clock.tick + GameMath.ticks(seconds)


func _recharge_tools() -> void:
	var now := Clock.tick
	fire_supply.recharge(now, GameMath.ticks(fire_recharge_time))
	bomb_supply.recharge(now, GameMath.ticks(bomb_recharge_time))
	_jump_charges.recharge(now, GameMath.ticks(jump_recharge_time))


## Cada botão de item usa o item que o menu de itens pôs nele (ver
## progression/loadout.gd). No ar, só a espada funciona. Com a coleira de
## fusão, dois botões juntos disparam a combinação dos dois itens, e quem
## decide o que sai em cada tick é items/fusion.gd.
func _use_tools() -> void:
	if is_airborne():
		return
	var used := Fusion.pressed_items(self)
	for id: int in used:
		_use_item(id)
	if Item.Id.FIRE in used and Item.Id.BOMB in used:
		_spare_fresh_bomb()


## Chama e bomba no mesmo tick, sem a coleira de fusão: a bola de fogo sai
## por cima da bomba que acabou de cair e não acende o pavio dela. Sem isso,
## apertar os dois juntos explodia a bomba aos pés do Giorgino na hora, um
## castigo por tentar a combinação sem a coleira.
func _spare_fresh_bomb() -> void:
	if not is_instance_valid(_fresh_bomb):
		return
	for node: Node in get_tree().get_nodes_in_group("fireballs"):
		var fireball := node as Fireball
		if fireball and fireball.shooter == self:
			fireball.spared.append(_fresh_bomb.get_rid())


func _use_item(id: int) -> void:
	if id == Item.Id.NONE or not has_tool(id):
		return
	# Voando, só as orelhas funcionam.
	if _is_flying() and id != Item.Id.EARS:
		return
	match id:
		Item.Id.FIRE:
			_shoot_fire()
		Item.Id.BOMB:
			_place_bomb()
		Item.Id.SPRING:
			_jump()
		Item.Id.BOOMERANG:
			_throw_boomerang()
		Item.Id.FAN:
			_use_fan()
		Item.Id.EARS:
			_flap_ears()
		Item.Id.LEASH:
			_throw_leash()


## No ar por pulo, levitação ou puxão da guia: passa por cima de buracos.
func is_floating() -> bool:
	return floating_sources > 0 or is_airborne()


## Osso bumerangue (items/boomerang.gd).
func _throw_boomerang() -> void:
	Boomerang.throw_from(self)


## Ventarola (items/hand_fan.gd): sopra enquanto o botão segue apertado.
func _use_fan() -> void:
	HandFan.use(self)


## Orelhas de voo, a levitação por ritmo (items/ears.gd). Cada aperto é uma
## batida, e as orelhas decidem se ela começa, mantém ou encerra o voo.
func _flap_ears() -> void:
	if not _ears:
		_ears = Ears.new()
		_ears.player = self
		_visual.add_child(_ears)
	_ears.flap()


## Voando com as orelhas: anda mais devagar e não usa a espada nem outro item.
func _is_flying() -> bool:
	return _ears != null and _ears.flying


## Cai num buraco (world/hole_field.gd): encolhe por FALL_TICKS, sem
## controle, e volta em back, com hole_damage pontos a menos e a
## invencibilidade de um golpe.
func fall_into_hole(back: Vector2) -> void:
	if _state == State.DEAD or _state == State.FALL:
		return
	_fall_back = back
	velocity = Vector2.ZERO
	_attack_hold_tick = NO_HOLD
	Sfx.play(&"fall")
	_enter(State.FALL)


func _end_fall() -> void:
	global_position = _fall_back
	velocity = Vector2.ZERO
	_enter(State.WALK)
	if not invulnerable and hole_damage > 0:
		_lose_health(hole_damage)


## Guia retrátil (items/leash.gd), uma de cada vez. Com ela fora, o
## Giorgino não anda (_read_direction).
func _throw_leash() -> void:
	if not Leash.is_out(self):
		Leash.launch(self)


func _jump() -> void:
	if jump_charges > 0:
		if _jump_charges.left(jump_charges) <= 0:
			return
		_jump_charges.spend(Clock.tick)
	var strong := has_tool(Item.Id.STRONG_SPRING)
	_air_height = strong_jump_height if strong else jump_height
	_air_time = strong_jump_time if strong else jump_time
	_z_velocity = 4.0 * _air_height / _air_time
	Sfx.play(&"jump_strong" if strong else &"jump")


## Botão de ferramenta apertado sem carga: toca o som de batida na parede e
## o Giorgino treme. O botão dela no HUD treme junto (pedido de Marcelo em
## 2026-11-13).
func _deny_tool(id: int) -> void:
	denied_tool = id
	denied_tick = Clock.tick
	Sfx.play(&"bump")


## Solta uma bomba aos pés, um pouco à frente, se houver carga. O personagem
## atravessa as próprias bombas, mas pode empurrá-las com a espada.
func _place_bomb() -> void:
	if bomb_supply.left(bomb_charges) <= 0:
		_deny_tool(Item.Id.BOMB)
		return
	if get_tree().get_nodes_in_group("bombs").size() >= max_bombs:
		return
	var bomb := BOMB_SCENE.instantiate() as Bomb
	bomb.strong = has_tool(Item.Id.STRONG_BOMB)
	bomb.position = position + facing * 12.0
	get_parent().add_child(bomb)
	bomb.add_collision_exception_with(self)
	add_collision_exception_with(bomb)
	bomb_supply.spend(Clock.tick)
	_fresh_bomb = bomb
	Sfx.play(&"bomb_place")


## Lança uma bola de fogo na direção da frente, se houver carga. Uma de cada
## vez: a próxima só sai depois que a anterior some. Com a chama forte, a bola
## sai forte.
func _shoot_fire() -> void:
	if fire_supply.left(fire_charges) <= 0:
		_deny_tool(Item.Id.FIRE)
		return
	if not get_tree().get_nodes_in_group("fireballs").is_empty():
		return
	var fireball := FIREBALL_SCENE.instantiate() as Fireball
	fireball.direction = facing
	fireball.shooter = self
	fireball.strong = has_tool(Item.Id.STRONG_FIRE)
	fireball.position = position + facing * 18.0
	get_parent().add_child(fireball)
	fire_supply.spend(Clock.tick)
	Sfx.play(&"fire_shoot")


## Gravidade do pulo, calculada para que a altura e o tempo no ar sejam os
## exportados para a mola em uso.
func _update_height(delta: float) -> void:
	if not is_airborne():
		return
	_z_velocity -= 8.0 * _air_height / (_air_time * _air_time) * delta
	_z += _z_velocity * delta
	if _z <= 0.0:
		_z = 0.0
		_z_velocity = 0.0
		_air_height = jump_height
		_air_time = jump_time
		Sfx.play(&"land")


## Degraus altos. Encostado na face vindo do sul, com a mola e alto o bastante,
## o personagem sobe. O degrau duplo tem 32 pixels, e só o pulo da mola forte
## chega lá. Encostado vindo do norte, ele desce num salto. Nos dois casos ele
## cruza a face de uma vez, trocando posição por altura, e o desenho alcança a
## nova posição em poucos ticks.
func _try_ledge(direction: Vector2, delta: float) -> void:
	if direction.y == 0.0:
		return
	var vertical := Vector2(0.0, signf(direction.y))
	var probe := vertical * maxf(4.0, absf(velocity.y) * delta + 2.0)
	var collision := KinematicCollision2D.new()
	if not test_move(global_transform, probe, collision):
		return
	var ledge := collision.get_collider() as Ledge
	if not ledge:
		return
	var feet_half := (_feet.shape as RectangleShape2D).size.y / 2.0
	if vertical.y < 0.0:
		if has_tool(Item.Id.SPRING) and _z >= ledge.step_height():
			_cross_ledge(ledge.top() - feet_half - 2.0, -ledge.step_height())
	else:
		_cross_ledge(ledge.bottom() + feet_half + 2.0, ledge.step_height())


func _cross_ledge(target_y: float, height_change: float) -> void:
	for offset: int in LEDGE_SEARCH:
		var target := Vector2(global_position.x + offset, target_y)
		if _is_free_at(target):
			var drawn_before := global_position.y - _z
			global_position = target
			_z = maxf(_z + height_change, 0.0)
			_visual_offset = drawn_before - (global_position.y - _z)
			if height_change > 0.0:
				Sfx.play(&"ledge_drop")
			return


## Diz se os pés caberiam na posição, sem encostar em nada.
func _is_free_at(target: Vector2) -> bool:
	var query := PhysicsShapeQueryParameters2D.new()
	query.shape = _feet.shape
	query.transform = Transform2D(0.0, target + _feet.position)
	query.collision_mask = collision_mask
	var excluded: Array[RID] = [get_rid()]
	query.exclude = excluded
	return get_world_2d().direct_space_state.intersect_shape(query, 1).is_empty()


func _steer(direction: Vector2, delta: float) -> void:
	var move_direction := direction
	var speed := run_speed if _state == State.RUN else walk_speed
	if is_tired():
		speed = tired_speed
	speed *= HandFan.speed_factor(self) * Fusion.speed_factor(self)
	if _is_flying():
		speed *= _ears.speed_factor
	if Clock.tick < _freeze_until_tick:
		# Parado durante o golpe, mas ainda pode virar para o próximo.
		move_direction = Vector2.ZERO
	_update_velocity(move_direction, speed, delta)
	var nudge := _corner_nudge(move_direction, speed, delta)
	if nudge != Vector2.ZERO and not on_ice:
		velocity = nudge


## Lê a entrada e a reduz a uma das 8 direções, com as diagonais normalizadas.
func _read_direction() -> Vector2:
	var raw := Input.get_vector("move_left", "move_right", "move_up", "move_down")
	if Leash.is_out(self) or Fusion.is_gliding(self):
		return Vector2.ZERO
	return GameMath.snap_8(raw)


## Andar vira corrida ao soltar e apertar de novo a mesma direção, e a
## corrida dura enquanto a direção estiver pressionada e houver fôlego. O
## arremesso por batida interrompe qualquer estado e termina em andar.
func _update_state(direction: Vector2) -> void:
	var pressed := _previous_direction == Vector2.ZERO and direction != Vector2.ZERO
	if direction == Vector2.ZERO and _previous_direction != Vector2.ZERO:
		_last_press_direction = _previous_direction
		_last_press_tick = Clock.tick
	_previous_direction = direction
	match _state:
		State.WALK:
			if run_enabled and pressed and _is_double_tap(direction) and not _winded:
				_run_direction = direction
				_enter(State.RUN)
		State.RUN:
			if (
				direction == Vector2.ZERO
				or direction.dot(_run_direction) < 0.0
				or (direction != _run_direction and not run_can_steer)
			):
				_enter(State.WALK)
			else:
				_run_direction = direction
		State.KNOCKBACK:
			if velocity.length() <= recover_speed:
				_enter(State.WALK)
		State.FALL:
			if _ticks_in_state() >= FALL_TICKS:
				_end_fall()
		State.DEAD:
			pass


## Gasta o fôlego correndo e o recupera no resto do tempo. Sem fôlego, o
## personagem cansa: para de correr e só volta a correr com o fôlego cheio.
func _breathe() -> void:
	if not run_enabled or run_time <= 0.0:
		return
	if _state == State.RUN:
		_breath = maxf(0.0, _breath - 1.0 / GameMath.ticks(run_time))
		if _breath == 0.0:
			_winded = true
			_tired_until_tick = Clock.tick + GameMath.ticks(tired_time)
			_enter(State.WALK)
	else:
		_breath = minf(1.0, _breath + 1.0 / maxf(1.0, GameMath.ticks(run_rest_time)))
		if _breath == 1.0:
			_winded = false


## Apertar de novo a direção que acabou de ser solta, dentro de
## double_tap_window. Quem já vinha andando para um lado só precisa soltar e
## apertar de novo: a andada conta como o primeiro toque (pedido de Marcelo em
## 2026-11-13). Antes o prazo contava da primeira pressão, e quem vinha
## andando tinha de dar dois toques. Depois de reconhecido, é consumido.
func _is_double_tap(direction: Vector2) -> bool:
	var window := GameMath.ticks(double_tap_window)
	if direction == _last_press_direction and Clock.tick - _last_press_tick <= window:
		_last_press_direction = Vector2.ZERO
		return true
	return false


## Troca de estado. Começar a correr tem som próprio.
func _enter(state: State) -> void:
	if state != _state and state == State.RUN:
		Sfx.play(&"dash")
	_state = state
	_state_tick = Clock.tick


func _ticks_in_state() -> int:
	return Clock.tick - _state_tick


func _update_facing(direction: Vector2) -> void:
	if direction == Vector2.ZERO or Input.is_action_pressed("lock_facing"):
		return
	if HandFan.holds(self) or Fusion.holds(self):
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
		for side: float in [-1.0, 1.0]:
			var shift := perpendicular * side * offset
			if test_move(global_transform, shift):
				continue
			if not test_move(global_transform.translated(shift), forward):
				return perpendicular * side * minf(speed, offset / delta)
	return Vector2.ZERO


## O desenho do Giorgino segue a frente, e um clarão sobre ele indica o golpe
## recebido e o golpe carregado. Com a espada travada, uma barra acima da
## cabeça encolhe até a trava acabar.
func _update_visuals() -> void:
	_update_art()
	_art.set_instance_shader_parameter(&"flash", _flash())
	var invincible := Clock.tick < _invincible_until_tick
	var flicker := posmod(Clock.tick, 6) < 3
	modulate.a = 0.3 if invincible and flicker else 1.0
	# No ar, o corpo sobe e cresce, e a sombra fica no chão. O crescimento é
	# por pixel de altura, então o pulo da mola forte cresce mais.
	_visual_offset = move_toward(_visual_offset, 0.0, VISUAL_CATCH_UP)
	_drawn_height = move_toward(_drawn_height, _z, 8.0)
	_visual.position = Vector2(0.0, _visual_offset - _z)
	_visual.scale = Vector2.ONE * (1.0 + jump_growth * _drawn_height / jump_height)
	if _state == State.FALL:
		# Caindo no buraco, encolhe e afunda até sumir.
		var fallen := float(_ticks_in_state()) / FALL_TICKS
		_visual.scale *= maxf(1.0 - fallen, 0.0)
		_visual.position.y += FALL_SINK * fallen
	queue_redraw()
	_update_sword_lock_bar()
	_sweat.visible = is_tired() and not _is_down()
	_sweat.texture = SWEAT_FRAMES[posmod(floori(float(Clock.tick) / SWEAT_TICKS), 2)]


func _flash() -> Color:
	if _state == State.DEAD:
		return DEAD_FLASH
	if _state == State.KNOCKBACK and _ticks_in_state() < Hit.FLASH_TICKS:
		return Hit.HURT_FLASH
	if is_charged() and posmod(Clock.tick, CHARGED_BLINK_TICKS) < CHARGED_BLINK_TICKS / 2:
		return CHARGED_FLASH
	return Hit.NO_FLASH


## Sequência da ferramenta em uso, ou vazia: planando, soprando, com a guia
## fora ou batendo as orelhas.
func _tool_clip() -> StringName:
	if Fusion.is_gliding(self):
		return &"glide"
	if Fusion.holds(self) or HandFan.holds(self):
		return &"blow"
	if Leash.is_out(self):
		return &"reach"
	if _is_flying():
		return &"flap"
	return &""


## Escolhe o quadro pela postura e pela frente: sem vida, deitado, no golpe, o
## braço estendido com a espada, com uma ferramenta, a pose dela, e no resto,
## no ar, correndo, andando ou parado. Parado, ele respira e pisca de vez em
## quando.
func _update_art() -> void:
	var running := _state == State.RUN
	var moving := (_state == State.WALK or running) and velocity.length() > 2.0
	# Com a espada travada, a versão suja de gosma.
	var sheet := GOO_SHEET if is_sword_locked() else SHEET
	var toward := facing
	var clip := &"idle"
	var elapsed := Clock.tick
	var tool_clip := _tool_clip()
	if _is_down():
		clip = &"fallen"
	elif _state == State.KNOCKBACK:
		clip = &"hurt"
	elif _sword.is_out():
		# O golpe mantém a direção em que saiu, mesmo que a frente já tenha
		# virado para o próximo. No giro do golpe carregado, o corpo gira com
		# a lâmina.
		sheet = SHEET
		clip = &"swing"
		toward = _sword.body_direction()
		elapsed = _sword.swing_tick()
	elif not tool_clip.is_empty():
		clip = tool_clip
		if clip == &"flap":
			# As orelhas batem no ritmo do botão, e não no do relógio.
			var beat := _ears.beat_progress() * sheet.duration(&"flap_down")
			elapsed = mini(int(beat), sheet.duration(&"flap_down") - 1)
	elif is_airborne() or is_floating():
		clip = &"jump"
	elif running:
		clip = &"run"
	elif moving:
		clip = &"walk"
		if is_tired():
			elapsed /= 2
	elif posmod(Clock.tick, BLINK_EVERY) < BLINK_TICKS and facing.y >= 0.0 and sheet == SHEET:
		clip = &"blink"
	var frame := sheet.frame(sheet.clip_for(clip, toward), elapsed)
	sheet.apply(_art, frame, toward.x < 0.0)
	# Só a corrida soa, um passo a cada troca de pata. Andar é silencioso
	# (pedido de Marcelo em 2026-11-06).
	var step := posmod(floori(float(Clock.tick) / RUN_STEP_TICKS), 2)
	if running and moving and step == 1 and _last_step == 0 and not is_airborne():
		Sfx.play(&"step")
	_last_step = step
	# Ferramenta pedida sem carga: o Giorgino treme de lado por um instante.
	_art.offset += BlockArt.shake_offset(denied_tick)


func _update_sword_lock_bar() -> void:
	var now := Clock.tick
	var left := _sword_lock_until_tick - now
	_sword_lock_bar.visible = left > 0
	if left <= 0:
		return
	_sword_lock_bar.size.x = _sword_lock_width * left / _sword_lock_ticks
	_sword_lock_bar.position.x = -_sword_lock_bar.size.x / 2.0
	var denied := now - _sword_denied_tick < SWORD_DENIED_TICKS
	_sword_lock_bar.color = SWORD_DENIED_COLOR if denied else SWORD_LOCK_COLOR


## Sombra no chão, sob os pés. No pulo ela fica no chão enquanto o corpo sobe.
func _draw() -> void:
	if not _is_down() and _state != State.FALL:
		GroundShadow.draw(self, SHADOW_CENTER, SHADOW_WIDTH)
