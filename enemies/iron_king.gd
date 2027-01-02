class_name IronKing
extends Boss
## Chefe do Castelo final, a dungeon 8 (2026-12-04): o Rei de Ferro, de
## armadura inteira, elmo fechado com a coroa e martelo de guerra. É o chefe
## final do jogo e o exame da Bomba x3, que é a bazuca (items/rocket_bomb.gd).
##
## De armadura, nada o fere: espada, chama, chama forte, bomba e bomba forte
## só o fazem piscar em cinza. Só a explosão pesada do foguete
## (Hit.Kind.HEAVY_BLAST) parte a armadura. Ele cai de
## joelhos por stagger_time, sem atacar, e a espada fere. Cada vez sem a
## armadura, ele aguenta no máximo exposed_damage_cap de dano e a armadura se
## refaz na hora. Sem chegar ao limite, ela volta depois de shell_regrow_time,
## como a casca do chefe comum. Sem a armadura, só a espada fere.
##
## Refeita, a armadura sai em brasa por ember_time, e em brasa nem o foguete a
## parte (2026-12-24). O ferro que chia ao esfriar avisa que o foguete já serve. No
## limite de dano, ele responde na hora com a pancada.
## Sem isso, a bomba recarregava a tempo de o derrubar de novo antes de todo
## ataque, e ele caía em 15 s sem dar um golpe.
##
## De joelhos ele só não anda nem ataca: quem fica mais de um segundo batendo leva o golpe de quem
## cola nele (enemies/cling.gd), dado dali mesmo. A armadura que se refaria no meio dele espera.
##
## Os ataques são os do chefe comum (enemies/boss.gd), avisados em amarelo: a
## pancada do martelo, que solta a onda de choque, e a investida. A sala do
## trono tem duas telas de altura: a onda corre até o canto mais longe, a
## investida passa um pouco de onde o Giorgino estava, e ele só ataca à vista
## dele. Andando, ele dá a volta nas colunas. Com metade da vida, ele se
## enfurece: a onda passa a ser a alta, que só a mola forte pula, e, de
## armadura, lâminas caem do alto sobre o Giorgino, com a sombra no chão de
## aviso.

const BLADE := preload("res://art/falling_blade.res")
## Ticks da lâmina caindo, com a sombra crescendo.
const BLADE_TICKS := 54
const BLADE_RADIUS := 16.0
## Brilho avermelhado que vai e volta depois que ele se enfurece.
const RAGE_FLASH := Color(1.0, 0.16, 0.1, 0.4)
const RAGE_BEAT := 0.12
## Laranja da armadura em brasa, que esfria até o fim de ember_time.
const EMBER_FLASH := Color(1.0, 0.36, 0.04, 0.72)
const EMBER_COLD := 0.5
## Segundos do som armor_forge até a última placa travar.
const FORGE_TIME := 0.42
## Quanto do alto da tela não mostra o aviso dele: a barra do HUD e o corpo inteiro, com o
## martelo erguido no aviso da pancada, que é o desenho mais alto dele.
const HIDDEN_TOP := CameraFollow.HUD_HEIGHT + 106.0
## Quanto a investida passa de onde o Giorgino estava, em pixels.
const CHARGE_PAST := 64.0
## Fração da velocidade da investida abaixo da qual ela acabou numa parede.
const CHARGE_STOPPED := 0.5
## Ticks de caminhada que ainda faltam, para o desenho, enquanto ele está fora da tela.
const MORE_STEPS := 60
## Distância em que ele procura uma coluna à frente, em pixels.
const PILLAR_AHEAD := 20.0
## Perto assim do Giorgino, ele não dá volta em nada.
const PILLAR_NEAR := 72.0
## No aviso da investida: de quantos em quantos ticks o martelo que raspa solta poeira, a que
## distância dos pés dele ela começa e quanto ela se afasta por tick, em pixels.
const SCRAPE_TICKS := 10
const SCRAPE_FROM := 26.0
const SCRAPE_PACE := 0.6
## O que ele experimenta quando há uma coluna no caminho, em voltas de 45 graus.
const PILLAR_TURNS: Array[int] = [1, 2, 3]

@export_group("Rei de Ferro")
## Segundos de joelhos depois que a armadura parte, sem atacar.
@export_range(0.5, 10.0, 0.5) var stagger_time := 3.5
## Dano máximo por vez sem a armadura.
@export_range(1, 60, 1) var exposed_damage_cap := 8
## Segundos em brasa depois que a armadura se refaz, em que nada a parte.
@export_range(0.0, 10.0, 0.5) var ember_time := 4.0
## Duração máxima da investida, em segundos. A mínima é charge_time.
@export_range(0.05, 3.0, 0.05) var charge_time_max := 1.2
## Segundos entre uma lâmina e outra, enfurecido e de armadura.
@export_range(0.3, 5.0, 0.1) var blade_interval := 1.6
## Dano de cada lâmina.
@export_range(1, 10, 1) var blade_damage := 2

var _exposed_damage := 0
var _stagger_until_tick := -1
var _last_blade_tick := 0
var _ember_until_tick := -1
var _charge_ticks := 0
## Último tick em que ele apareceu de joelhos.
var _knelt_tick := -1
## Lado por que ele dá a volta na coluna: 1, -1, ou 0 sem coluna no caminho.
var _detour := 0
## Se o golpe de quem cola nele saiu com ele de joelhos.
var _snaps_kneeling := false


func reset() -> void:
	super()
	if _defeated:
		return
	FallingHazard.clear(get_tree())
	_exposed_damage = 0
	_stagger_until_tick = -1
	_ember_until_tick = -1
	_detour = 0
	_snaps_kneeling = false
	tall_waves = false


## Verdadeiro enquanto a armadura está inteira.
func is_armored() -> bool:
	return _shell


## Verdadeiro de joelhos, logo depois que a armadura parte.
func is_staggered() -> bool:
	return not _shell and Clock.tick < _stagger_until_tick


## Verdadeiro com a armadura recém-refeita, ainda em brasa.
func is_ember() -> bool:
	return _shell and Clock.tick < _ember_until_tick


## Verdadeiro com metade da vida ou menos.
func is_enraged() -> bool:
	return health * 2 <= max_health


## De armadura, só o foguete da Bomba x3 tem efeito, e ele parte a armadura fria.
## Sem ela, só a espada fere, até o limite de dano da vez.
func take_hit(amount: int, _direction: Vector2, kind := Hit.Kind.SWORD) -> void:
	if _state == State.DEAD or _defeated:
		return
	if _shell and kind == Hit.Kind.HEAVY_BLAST and not is_ember():
		_break_armor()
		return
	if _shell or kind != Hit.Kind.SWORD:
		_refuse()
		return
	var damage := mini(amount, exposed_damage_cap - _exposed_damage)
	if damage == 0:
		_refuse()
		return
	_exposed_damage += damage
	_take_damage(damage, kind)
	if health > 0 and _is_worn_out() and _state not in [State.SNAP_WINDUP, State.SNAP]:
		_reforge()


## Verdadeiro sem a armadura e já com todo o dano da vez.
func _is_worn_out() -> bool:
	return not _shell and _exposed_damage >= exposed_damage_cap


func _physics_process(delta: float) -> void:
	if _state == State.DEAD or _defeated:
		return
	tall_waves = is_enraged()
	if is_staggered() and _state == State.CHARGE_RECOVER:
		_snaps_kneeling = _update_snap()
	if is_staggered() and _state == State.CHARGE_RECOVER:
		# De joelhos: não anda nem ataca, só perde a velocidade que tinha.
		_state_tick = Clock.tick
		velocity = velocity.move_toward(Vector2.ZERO, friction * delta)
		move_with_impacts()
		_keep_in_arena()
		_keep_player_in()
		_update_visuals()
		return
	var bare := not _shell
	super(delta)
	if bare and _shell and not is_ember():
		_kindle()
	if _shell and Clock.tick == _ember_until_tick:
		Sfx.play(&"armor_cool", self)
	if _state == State.CHARGE and _charge_is_over():
		_enter(State.CHARGE_RECOVER)
	if _state == State.CHARGE_WINDUP:
		_scrape()
	if _shell and is_enraged() and _state != State.DORMANT:
		if Clock.tick - _last_blade_tick >= GameMath.ticks(blade_interval):
			_last_blade_tick = Clock.tick
			_drop_blade()


## Depois do golpe de quem cola nele, a armadura que esperava se refaz, ou ele segue de joelhos.
func _after_snap() -> void:
	_snaps_kneeling = false
	if _is_worn_out():
		_reforge()
	elif is_staggered():
		_enter(State.CHARGE_RECOVER)
	else:
		super()


## No aviso da investida, a poeira sai de trás dele e se afasta, contra o lado para onde ele
## vai. A primeira e a terceira são as das botas que fincam, com o som.
func _scrape() -> void:
	var elapsed := Clock.tick - _state_tick
	if elapsed % SCRAPE_TICKS == 0:
		_puff(-_charge_direction * (SCRAPE_FROM + SCRAPE_PACE * elapsed))


func _break_armor() -> void:
	_break_shell(&"iron_break")
	_exposed_damage = 0
	_cling.reset()
	_stagger_until_tick = Clock.tick + GameMath.ticks(stagger_time)
	FallingHazard.clear(get_tree())
	_enter(State.CHARGE_RECOVER)


## A armadura se refaz antes da hora, e ele responde com a pancada. A investida
## vem depois.
func _reforge() -> void:
	_shell = true
	_stagger_until_tick = -1
	# As placas voltam uma a uma, com o som delas.
	get_tree().call_group(ShellShards.GROUP, &"recall", GameMath.ticks(FORGE_TIME))
	_kindle()
	# Nos últimos ticks da volta, o som dela já começou.
	if _regrow_ticks_left() >= GameMath.ticks(_regrow_lead()):
		Sfx.play(_regrow_sound(), self)
	_next_is_slam = false
	_enter(State.SLAM_WINDUP)


func _regrow_sound() -> StringName:
	return &"armor_forge"


## O martelo é de ferro, com ou sem a armadura.
func _slam_sound() -> StringName:
	return &"slam_iron"


## As placas voltam uma a uma e travam logo, porque ele também se refaz de repente.
func _regrow_lead() -> float:
	return FORGE_TIME


## A armadura refeita sai em brasa, e a conta das lâminas recomeça.
func _kindle() -> void:
	_ember_until_tick = Clock.tick + GameMath.ticks(ember_time)
	_last_blade_tick = Clock.tick


func _is_in_view() -> bool:
	return Stage.view_of(self).grow_side(SIDE_TOP, -HIDDEN_TOP).has_point(global_position)


## O aviso só começa com ele à vista do Giorgino: fora da tela, ele segue andando.
func _state_ticks() -> int:
	if _state == State.CHARGE:
		return _charge_ticks
	if _state == State.APPROACH and not _is_in_view():
		return Clock.tick - _state_tick + MORE_STEPS
	return super()


## A investida vai até onde o Giorgino está. Só o vão da porta fica fora dela.
func _charge_reaches() -> bool:
	return arena.grow(DOORWAY_REACH).has_point(global_position + _to_player())


## A investida dura o bastante para passar um pouco de onde o Giorgino estava.
func _charge() -> void:
	var seconds := (_to_player().length() + CHARGE_PAST) / (charge_speed * SPEED_SCALE)
	_charge_ticks = GameMath.ticks(clampf(seconds, charge_time, charge_time_max))
	super()


## Parado por uma coluna ou parede, ele não segue investindo de costas.
func _charge_is_over() -> bool:
	var pace := velocity.dot(_charge_direction)
	return pace < charge_speed * SPEED_SCALE * CHARGE_STOPPED


## Andando, ele desvia do que há de sólido no caminho.
func move_with_impacts() -> void:
	if _state == State.APPROACH:
		velocity = _around_pillars(velocity)
	super()


## A direção mais perto da pedida que está livre, sempre pelo mesmo lado até o
## caminho abrir.
func _around_pillars(way: Vector2) -> Vector2:
	if _to_player().length() < PILLAR_NEAR or not _is_blocked(way):
		_detour = 0
		return way
	if _detour == 0:
		_detour = 1 if way.cross(_to_player()) >= 0.0 else -1
	for side: int in [_detour, -_detour]:
		for turns: int in PILLAR_TURNS:
			var other := way.rotated(side * turns * PI / 4.0)
			if not _is_blocked(other):
				_detour = side
				return other
	return way


func _is_blocked(way: Vector2) -> bool:
	var touch := KinematicCollision2D.new()
	if not test_move(global_transform, way.normalized() * PILLAR_AHEAD, touch):
		return false
	return not touch.get_collider() is Player


## Uma lâmina cai do alto onde o Giorgino está agora.
func _drop_blade() -> void:
	var player := Player.find(get_tree())
	if player:
		var at := player.global_position
		FallingHazard.drop(self, at, BLADE, BLADE_TICKS, BLADE_RADIUS, blade_damage, false)


func _die() -> void:
	FallingHazard.clear(get_tree())
	super()


## Ele fica de joelhos do estouro da armadura até voltar a andar.
func _update_visuals() -> void:
	if _state != State.CHARGE_RECOVER or _state_tick >= _stagger_until_tick:
		super()
		return
	var left := _state_ticks() - (Clock.tick - _state_tick)
	_knelt_tick = Clock.tick
	_show(&"kneel", _drawn_look, Clock.tick - _shell_break_tick, left, Hit.TIRED_FLASH)


## Enfurecido, um brilho vermelho vai e volta sobre a armadura. Em brasa, ela é
## laranja e esfria aos poucos, e o aviso de ataque segue em amarelo. Se ela se refaz com
## ele de joelhos, é do chão que ele ergue o martelo.
func _show(
	clip: StringName,
	look: Vector2,
	elapsed: int,
	left := SpriteSheet.ENDLESS,
	color := Hit.NO_FLASH,
	warning := false
) -> void:
	if clip == &"slam_windup" and _state_tick - _knelt_tick <= 1:
		clip = &"rise_windup"
	elif _snaps_kneeling and _state in [State.SNAP_WINDUP, State.SNAP]:
		clip = &"kneel_snap_windup" if _state == State.SNAP_WINDUP else &"kneel_snap"
		_knelt_tick = Clock.tick
	if is_ember() and not warning:
		color = EMBER_FLASH
		var left_hot := float(_ember_until_tick - Clock.tick) / GameMath.ticks(ember_time)
		color.a *= lerpf(EMBER_COLD, 1.0, left_hot)
	elif is_enraged() and color.a == 0.0:
		color = RAGE_FLASH
		color.a *= 0.6 + 0.4 * sin(Clock.tick * RAGE_BEAT)
	super(clip, look, elapsed, left, color, warning)
