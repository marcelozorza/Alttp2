class_name DrillMole
extends Boss
## Chefe da Mina Funda, a dungeon 7: a toupeira gigante de broca, de capacete de
## mineiro. É o exame da guia retrátil. A luta é a que Marcelo desenhou em 2026-12-27, no lugar
## da de 2026-12-04, em que ela se agarrava à parede atrás de um fosso.
##
## A sala é toda de terra. Ela cava o tempo todo atrás do Giorgino, só com o capacete de fora,
## e enterrada nada a fere. Quando o alcança, ela para e o capacete sobe, o tempo de ele
## sair dali andando ou pulando. Aí ela põe meio corpo para fora, dá uma patada em volta e
## torna a descer.
##
## O que a abre está na sala, e não nela: três manivelas, uma no meio de cada parede sem porta
## (mechanics/wall_crank.gd). A guia presa numa delas solta do teto uma pedra enorme, que cai
## na cabeça dela onde ela estiver (enemies/boulder.gd). Ela salta da terra, cai de barriga
## para cima, e só então apanha, no máximo fall_damage_cap de cada vez. Depois se vira, cava
## outra vez e corre mais. A vida dá cinco quedas para quem aproveita bem cada uma.
##
## Quem passa mais de um segundo batendo nela caída leva o golpe de quem cola no chefe
## (enemies/cling.gd): ela varre em volta com as garras, ainda de barriga para cima, e só depois
## se vira.
##
## Até a primeira manivela, cada golpe que ela rebate, e cada patada, solta um fio de
## centelhas até elas.

enum Phase { DORMANT, SINK, CHASE, WARN, SWIPE, FLUNG, BELLY, SNAP_WINDUP, SNAP, ROLL }

## As fases em que ela está de barriga para cima e apanha.
const FALLEN: Array[Phase] = [Phase.BELLY, Phase.SNAP_WINDUP, Phase.SNAP]

const MOUND := preload("res://art/mole_mound.res")
const FURROW := preload("res://art/mole_furrow.res")
## Até onde as garras vão na patada, para os lados e em altura, a partir de quanto o meio da
## volta fica acima dos pés dela, e o primeiro e o último tick em que ferem.
const SWIPE_REACH := Vector2(46.0, 38.0)
const SWIPE_MIDDLE := Vector2(0.0, -8.0)
const SWIPE_FROM := 8
const SWIPE_UNTIL := 13
const SWIPE_TICKS := 20
## Ticks do mergulho que a patada já fez, porque dela a toupeira sai com meio corpo na terra.
const SUNK_BY_SWIPE := 12
## A distância dele em que ela para e avisa.
const STRIKE_REACH := 22.0
## Ticks do salto para fora da terra, e o tick dele em que ela cai de costas, e ticks de se
## virar e mergulhar.
const FLUNG_TICKS := 21
const FLUNG_DOWN := 15
const ROLL_TICKS := 27
## De quantos em quantos ticks o som da corrida debaixo do chão recomeça: metade dele, para uma
## volta entrar enquanto a outra some.
const TUNNEL_TICKS := 24
## Quanto o monte anda entre um pedaço e outro da terra que ele revira.
const FURROW_STEP := 9.0
## Distância, em pixels, do monte até a parede.
const EDGE_ROOM := 17.0
## O capacete, a partir do chão, de onde saem as centelhas.
const HELMET := Vector2(0.0, -14.0)
## A lanterna dele, a luz principal da sala: cor, alcance, em quantos ticks ela chega ao alcance
## todo e onde ela está com meio corpo para fora e com a toupeira caída.
const LAMP_COLOR := Color(1.0, 0.80, 0.46)
const LAMP_REACH := 104.0
const LAMP_TICKS := 14.0
## A quantos ticks do fim do levantar ela se acende no desenho.
const LAMP_LEFT := 16
const LAMP_OUT := Vector2(0.0, -34.0)
const LAMP_DOWN := Vector2(0.0, -6.0)
## Ticks entre uma vez e outra em que ela aponta as manivelas.
const POINT_TICKS := 90

@export_group("Toupeira")
## Velocidade do monte debaixo do chão, em pixels por segundo, e quanto ela cresce a cada
## queda.
@export_range(10.0, 400.0, 1.0) var tunnel_speed := 185.0
@export_range(0.0, 100.0, 1.0) var speed_step := 16.0
## Quanto a velocidade dela pode mudar num segundo. É o que a faz passar do ponto quando ele
## vira de repente.
@export_range(50.0, 4000.0, 10.0) var steering := 700.0
## Segundos do aviso, com o capacete subindo.
@export_range(0.1, 3.0, 0.05) var warn_time := 0.45
## Segundos enterrada, depois da patada, antes de correr de novo.
@export_range(0.1, 3.0, 0.05) var sink_time := 0.6
## Segundos de barriga para cima.
@export_range(0.5, 10.0, 0.1) var belly_time := 4.0
## Dano máximo de cada queda.
@export_range(1, 60, 1) var fall_damage_cap := 6
## Dano da patada.
@export_range(1, 10, 1) var swipe_damage := 2

var _phase := Phase.DORMANT
var _phase_tick := 0
## Quantas pedras já caíram nela nesta luta, e o dano levado desde a última.
var _falls := 0
var _fall_damage := 0
var _belly_tick := 0
var _run := Vector2.ZERO
var _boulder: Boulder
var _furrow_spot := Vector2.INF
var _furrows := 0
## O lado para onde o monte corre, e para onde ela dá a patada.
var _heading := Vector2.RIGHT
## Ticks do mergulho de agora que não se veem, porque ela já estava meio enterrada.
var _sunk := 0
var _point_tick := -POINT_TICKS
var _lamp: Lighting.Source


func _ready() -> void:
	super()
	_lamp = Lighting.add(self, 0.0, LAMP_COLOR, 0.0, LAMP_OUT)


func reset() -> void:
	super()
	if _defeated:
		return
	FallingHazard.clear(get_tree())
	_falls = 0
	_boulder = null
	WallCrank.lock_all(self)
	for crank: WallCrank in WallCrank.all(self):
		if not crank.turned.is_connected(_on_crank_turned):
			crank.turned.connect(_on_crank_turned)
	_set_phase(Phase.DORMANT)


## Verdadeiro de barriga para cima, quando ela apanha.
func is_down() -> bool:
	return _phase in FALLEN


## Só de barriga para cima ela apanha, até o limite da queda.
func take_hit(amount: int, _direction: Vector2, kind := Hit.Kind.SWORD) -> void:
	if _defeated:
		return
	if not is_down():
		_refuse()
		_point_at_cranks()
		return
	if _is_spent():
		_refuse()
		return
	var before := health
	_take_damage(mini(amount, fall_damage_cap - _fall_damage), kind)
	_fall_damage += before - health
	if health > 0 and _is_spent() and _phase == Phase.BELLY:
		_roll_over()


## Verdadeiro quando ela já levou tudo o que aceita numa queda.
func _is_spent() -> bool:
	return _fall_damage >= fall_damage_cap


## A pedra cai em cima dela.
func crush() -> void:
	if _defeated:
		return
	_boulder = null
	_falls += 1
	_fall_damage = 0
	_run = Vector2.ZERO
	Sfx.play(&"yank", self)
	_set_phase(Phase.FLUNG)


## Mostra, sem texto, onde está o que a abre. Quem já descobriu não precisa mais.
func _point_at_cranks() -> void:
	if _falls == 0 and not _boulder and Clock.tick - _point_tick >= POINT_TICKS:
		_point_tick = Clock.tick
		WallCrank.point_from(self, global_position + HELMET)


func _on_crank_turned() -> void:
	if not _defeated and visible:
		_boulder = Boulder.drop_on(self)


func _physics_process(delta: float) -> void:
	if _defeated:
		return
	var elapsed := Clock.tick - _phase_tick
	match _phase:
		Phase.DORMANT:
			if elapsed == GameMath.ticks(wake_time) - WAKE_LEAD:
				Sfx.play(wake_sound, self)
			if elapsed >= GameMath.ticks(wake_time):
				_sink()
		Phase.SINK:
			if elapsed >= GameMath.ticks(sink_time):
				_set_phase(Phase.CHASE)
		Phase.CHASE:
			_chase(elapsed, delta)
		Phase.WARN:
			if elapsed >= GameMath.ticks(warn_time) and not _is_doomed():
				_swipe()
		Phase.SWIPE:
			if elapsed >= SWIPE_FROM and elapsed <= SWIPE_UNTIL:
				_rake()
			if elapsed >= SWIPE_TICKS:
				_point_at_cranks()
				_sink(SUNK_BY_SWIPE)
		Phase.FLUNG:
			if elapsed == FLUNG_DOWN:
				_land_on_back()
			if elapsed >= FLUNG_TICKS:
				_belly_tick = Clock.tick
				_set_phase(Phase.BELLY)
		Phase.BELLY:
			_bar_again()
			if _is_fed_up():
				_warn_snap()
				_set_phase(Phase.SNAP_WINDUP)
			elif Clock.tick - _belly_tick >= GameMath.ticks(belly_time):
				_roll_over()
		Phase.SNAP_WINDUP:
			_face_player()
			if elapsed >= GameMath.ticks(Cling.WARNING):
				_snap()
				_set_phase(Phase.SNAP)
		Phase.SNAP:
			_keep_player_in()
			if elapsed >= SNAP_TICKS:
				if _is_spent():
					_roll_over()
				else:
					_set_phase(Phase.BELLY)
		Phase.ROLL:
			if elapsed >= ROLL_TICKS:
				_dig_in()
	_update_visuals()


## Troca de fase. Só dormindo e caída ela barra o caminho.
func _set_phase(phase: Phase) -> void:
	var fallen := is_down()
	_phase = phase
	_phase_tick = Clock.tick
	if phase != Phase.BELLY:
		_cling.reset()
	if phase == Phase.CHASE:
		_heading = _to_player()
	if phase == Phase.DORMANT:
		collision_layer = Layers.SCENERY
	elif not (fallen and is_down()):
		_let_pass()


## Some debaixo do chão, de pé ou depois da patada. As manivelas voltam a funcionar.
func _sink(sunk := 0) -> void:
	_sunk = sunk
	Sfx.play(&"burrow", self)
	_throw_dirt({&"mid": 3, &"small": 8}, 5, 0.8)
	if not _boulder:
		WallCrank.arm(self)
	_set_phase(Phase.SINK)


## Já virada e enterrada, ela corre.
func _dig_in() -> void:
	WallCrank.arm(self)
	_set_phase(Phase.CHASE)


## Joga pedaços do chão em volta dela. A poeira sobe por trás, para não tapar o Giorgino, que
## está ao lado.
func _throw_dirt(counts: Dictionary, puffs: int, force: float) -> void:
	Debris.spout(self, global_position, counts, puffs, force, 0.0, false)


## Corre atrás do Giorgino debaixo do chão, e para embaixo dele. Com ele no ar, ela só segue.
func _chase(elapsed: int, delta: float) -> void:
	if elapsed % TUNNEL_TICKS == 1:
		Sfx.play(&"tunnel", self)
	var player := Player.find(get_tree())
	var gap := _to_player()
	var wanted := gap.normalized() * _speed()
	if not player or _is_doomed():
		wanted = Vector2.ZERO
	_run = _run.move_toward(wanted, steering * SPEED_SCALE * delta)
	if _run.length() > 1.0:
		_heading = _run
	global_position = _clamp_floor(global_position + _run * delta)
	if global_position.distance_to(_furrow_spot) >= FURROW_STEP:
		_turn_soil()
	if player and not player.is_airborne() and _to_player().length() <= STRIKE_REACH:
		_run = Vector2.ZERO
		Sfx.play(warning_sound, self)
		_set_phase(Phase.WARN)


func _speed() -> float:
	return (tunnel_speed + speed_step * _falls) * SPEED_SCALE


## Com a pedra quase nela, ela para e olha para cima.
func _is_doomed() -> bool:
	return is_instance_valid(_boulder) and _boulder.is_near()


## Deixa a terra revirada onde o monte passou.
func _turn_soil() -> void:
	_furrow_spot = global_position
	_furrows += 1
	OneShot.spawn(self, FURROW, StringName("rest_%d" % (_furrows % 3)), global_position, false)
	if _furrows % 2 == 0:
		_throw_dirt({&"small": 1}, 0, 0.6)


## Põe meio corpo para fora e dá a patada.
func _swipe() -> void:
	_throw_dirt({&"mid": 5, &"small": 10}, 5, 1.0)
	Sfx.play(&"drill_burst", self)
	if _to_player() != Vector2.ZERO:
		_heading = _to_player()
	_set_phase(Phase.SWIPE)


## As garras passam: ferem quem está em volta com os pés no chão.
func _rake() -> void:
	var player := Player.find(get_tree())
	if not player or player.is_airborne():
		return
	var gap := _to_player()
	if ((gap - SWIPE_MIDDLE) / SWIPE_REACH).length() <= 1.0:
		player.take_hit(swipe_damage, gap.normalized() if gap != Vector2.ZERO else Vector2.DOWN)


func _land_on_back() -> void:
	Sfx.play(&"boss_slam", self)
	Shake.start(self, 3.0)
	_throw_dirt({&"mid": 4, &"small": 10}, 6, 0.9)


## Vira de bruços e mergulha na terra.
func _roll_over() -> void:
	Sfx.play(&"burrow", self)
	_throw_dirt({&"mid": 3, &"small": 8}, 5, 0.8)
	_set_phase(Phase.ROLL)


func _die() -> void:
	FallingHazard.clear(get_tree())
	WallCrank.lock_all(self)
	_shine(false)
	super()


## Segura o monte no chão da sala.
func _clamp_floor(point: Vector2) -> Vector2:
	var inner := arena.grow(-EDGE_ROOM)
	return point.clamp(inner.position, inner.end)


## A lanterna acende quando ela acorda e a segue, também debaixo da terra.
func _shine(lit: bool) -> void:
	if not _lamp:
		return
	_lamp.radius = move_toward(_lamp.radius, LAMP_REACH if lit else 0.0, LAMP_REACH / LAMP_TICKS)
	match _phase:
		Phase.DORMANT, Phase.SWIPE:
			_lamp.at = LAMP_OUT
		Phase.FLUNG, Phase.BELLY, Phase.SNAP_WINDUP, Phase.SNAP:
			_lamp.at = LAMP_DOWN
		_:
			_lamp.at = HELMET


func _sheet_now() -> SpriteSheet:
	return MOUND if _phase == Phase.CHASE or _phase == Phase.WARN else core_sheet


## A sequência de cada fase. Debaixo do chão, só o monte com o capacete aparece.
func _update_visuals() -> void:
	var elapsed := Clock.tick - _phase_tick
	var left := SpriteSheet.ENDLESS
	var clip := &"idle"
	var look := _to_player()
	var wakes := true
	match _phase:
		Phase.DORMANT:
			clip = &"rest"
			left = GameMath.ticks(wake_time) - elapsed
			if left == core_sheet.exit_ticks(clip):
				_stir()
			wakes = left <= LAMP_LEFT
		Phase.SINK:
			clip = &"sink"
			elapsed += _sunk
		Phase.CHASE:
			clip = &"mound"
			look = _heading
			if _is_doomed():
				clip = &"warn"
		Phase.WARN:
			clip = &"warn"
			look = _heading
		Phase.SWIPE:
			clip = &"swipe"
			look = _heading
		Phase.FLUNG:
			clip = &"flung"
		Phase.BELLY:
			clip = &"belly"
			elapsed = Clock.tick - _belly_tick
		Phase.SNAP_WINDUP:
			clip = &"snap_windup"
			look = _drawn_look
		Phase.SNAP:
			clip = &"snap"
			look = _drawn_look
		Phase.ROLL:
			clip = &"roll"
	_shine(wakes)
	art.bar_shown = _sheet_now() != MOUND
	_show(clip, look, elapsed, left, Hit.NO_FLASH, _phase in [Phase.WARN, Phase.SNAP_WINDUP])
