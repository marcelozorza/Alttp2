class_name Panther
extends Boss
## A pantera, chefe do canil abandonado (dungeon 4). É o exame do frisbee.
##
## Ela não para de investir. Trota de lado até ficar na reta do Giorgino, agacha
## com a direção travada (o aviso amarelo de sempre), corre reto pela sala, numa
## das quatro direções, até bater na parede, recupera o fôlego por um instante e
## procura a reta de novo. Eriçada, nada a fere: espada, chama, bomba e frisbee só a fazem
## piscar em cinza.
##
## O que a abre está na sala, e não nela (pedido de Marcelo em 2026-12-26). No meio de cada
## parede sem porta há um encaixe na forma do frisbee (mechanics/disc_socket.gd). Enquanto o
## frisbee está preso num deles, a espada fere, um golpe a cada hit_cooldown segundos, e ela
## segue andando, avisando e investindo, a um terço da velocidade. Quando ele se solta, ela toma
## distância.
##
## O que a deixa eriçada é a música da luta (pedido de Marcelo em 2026-12-27). O disco que trava
## a faz parar, e entra uma canção de ninar, que a acalma até ele se soltar. A luz da sala cai
## junto, "como se fosse para dar esse clima de dormir, de sono".
## Com windup_step acima de zero, ela fica mais brava: cada vez encurta o aviso, até
## min_windup_time. Com 0,1, que era o da primeira versão, e a vida em dobro, a luta passava
## muito da dos chefes seguintes.
##
## O pelo diz qual é a hora (tools/pixel/models/panther.py): eriçado, de olhos em brasa, nada a
## fere, e baixo e lustroso, de olhos verdes, ela apanha. shell_sheet é a eriçada, core_sheet a
## de pelo baixo, e ruffled_sheet a passagem de uma à outra.
##
## Na primeira versão, do mesmo dia, ela parava de olhos no frisbee e tinha metade da vida.
## Marcelo a venceu e achou fácil demais.
##
## Até ela ser pega pela primeira vez, cada golpe que ela rebate solta um fio de centelhas
## até os encaixes abertos, que se acendem.
##
## Até 2026-12-26 o chefe era um cão de guarda, e o frisbee na cara dele o derrubava.
##
## Usa os estados do chefe comum, menos os da pancada no chão, que ela não dá. Quem cola nela
## quase sempre leva a investida antes de um segundo, e o golpe de perto sobra para quem a
## persegue entre uma e outra.

## Ticks de corrida antes de contar a batida na parede.
const CRASH_GRACE_TICKS := 4
## Fração da velocidade da investida abaixo da qual ela bateu em algo.
const CRASH_SPEED_FRACTION := 0.35
## Quanto, em pixels, ela pode estar fora da reta do Giorgino e já agachar.
const LANE_SLACK := 6.0
## Quanto o focinho passa da base, em pixels. Correndo, ela morde até quem se encolhe no
## vão da porta, onde a base dela não entra.
const SNOUT := 20.0
## Ticks entre uma vez e outra em que ela aponta os encaixes.
const POINT_TICKS := 90
## Ticks entre o frisbee que se prende e a voz dela, que antes disso cobriria a trava do
## encaixe e a música que para de girar (Music.BRAKE_TIME).
const PURR_LAG := 36
const LULLABY := &"lullaby"
## Quanto da velocidade ela guarda, calma, e os segundos de uma velocidade à outra. A investida
## fica mais lenta que o Giorgino, e o desenho dela passa a ser o do andar.
const DROWSY := 1.0 / 3.0
const CALM_TIME := 0.5
## O luar que a acompanha na penumbra: sem ele, o pelo preto e o amarelo do aviso sumiam no piso
## escuro.
const MOONLIGHT := Color("#8fb4ff")
const MOON_REACH := 84.0
## O meio do corpo, a partir dos pés, de onde saem e aonde chegam os fios de centelhas.
const HEART := Vector2(0.0, -24.0)
## Ticks que o pelo leva para baixar quando o frisbee se prende, e os de cada arrepio enquanto
## ele treme no encaixe, prestes a se soltar.
const RUFFLE_TICKS := 5
const SHIVER_TICKS := 5
## Ticks num rumo novo até ela se virar para ele.
const TURN_TICKS := 6

## Segundos entre dois golpes que valem, com o frisbee preso.
@export_range(0.0, 2.0, 0.05) var hit_cooldown := 0.35
## Segundos parado depois de bater na parede, antes do próximo aviso.
@export_range(0.1, 3.0, 0.05) var crash_recover_time := 0.45
## Segundos tomando distância do Giorgino depois de morder e de o frisbee se soltar.
@export_range(0.0, 3.0, 0.05) var retreat_time := 0.9
## Segundos que cada vez tira do aviso, e o aviso mais curto de todos, que ainda dá
## tempo de sair da frente andando.
@export_range(0.0, 1.0, 0.05) var windup_step := 0.0
@export_range(0.1, 3.0, 0.05) var min_windup_time := 0.6
## Ela com o pelo a meio caminho.
@export var ruffled_sheet: SpriteSheet

## O tick em que o frisbee se prendeu e aquele em que se solta.
var _charm_tick := 0
var _charm_until_tick := 0
var _retreat_until_tick := 0
var _retreat_way := Vector2.UP
## O rumo do trote, e desde quando ela vai nele.
var _way := Vector2.ZERO
var _way_tick := 0
## Quantas vezes o frisbee já se prendeu nesta luta.
var _charms := 0
var _point_tick := -POINT_TICKS
## Quanto da velocidade ela tem agora, e os ticks de passada no estado de agora, que correm menos
## quando ela anda menos.
var _zeal := 1.0
var _stride := 0.0
var _moon: Lighting.Source
var _last_position := Vector2.ZERO


func _ready() -> void:
	super()
	_shell = false
	Music.prepare(LULLABY)
	_moon = Lighting.add(self, 0.0, MOONLIGHT, 0.0, HEART)


func reset() -> void:
	super()
	_shell = false
	_charm_tick = 0
	_charm_until_tick = 0
	_retreat_until_tick = 0
	_charms = 0
	_zeal = 1.0
	_last_position = global_position
	DiscSocket.set_all(self, false)
	Lighting.set_dusk(false)


## Diz se um encaixe segura o frisbee, e ela apanha.
func is_charmed() -> bool:
	return Clock.tick < _charm_until_tick


## Só com o frisbee preso a espada e a bomba ferem, uma vez a cada hit_cooldown.
func take_hit(amount: int, _direction: Vector2, kind := Hit.Kind.SWORD) -> void:
	if _state == State.DEAD:
		return
	if not is_charmed():
		_refuse()
		_point_at_sockets()
	elif Clock.tick - _hit_tick >= GameMath.ticks(hit_cooldown):
		_take_damage(amount, kind)


## Mostra, sem texto, onde está o que a abre. Quem já descobriu não precisa mais.
func _point_at_sockets() -> void:
	if _charms == 0 and Clock.tick - _point_tick >= POINT_TICKS:
		_point_tick = Clock.tick
		DiscSocket.point_from(self, _heart())


func _heart() -> Vector2:
	return global_position + HEART


func _update_state() -> void:
	var moved := global_position - _last_position
	_last_position = global_position
	if _state != State.SNAP:
		_face_player()
	var socket := DiscSocket.holding(self)
	if socket and socket.ticks_left() > 0 and not is_charmed():
		_open_up(socket)
	elif Clock.tick == _charm_until_tick:
		_wake_up()
	_change_pace()
	if _update_snap():
		return
	var elapsed := Clock.tick - _state_tick
	var over := elapsed >= _state_ticks()
	match _state:
		State.DORMANT:
			if over:
				DiscSocket.set_all(self, true)
				_enter(State.APPROACH)
		State.CHARGE_RECOVER:
			if over:
				if _charge_landed:
					_start_retreat()
				_enter(State.APPROACH)
		State.APPROACH:
			if over or not _is_retreating() and _off_lane() == Vector2.ZERO:
				_start_windup()
		State.CHARGE_WINDUP:
			if over:
				_charge()
		State.CHARGE:
			var expected := _charge_pace() / Engine.physics_ticks_per_second
			var crashed := (
				elapsed > CRASH_GRACE_TICKS
				and moved.dot(_charge_direction) < expected * CRASH_SPEED_FRACTION
			)
			if crashed or over:
				velocity = Vector2.ZERO
				if crashed and not is_charmed():
					Sfx.play(&"wall_slam", self)
				_enter(State.CHARGE_RECOVER)


## O frisbee acaba de se prender: ela apanha até ele se soltar, sem parar o que fazia.
func _open_up(socket: DiscSocket) -> void:
	_charms += 1
	_charm_tick = Clock.tick
	_charm_until_tick = Clock.tick + socket.ticks_left()
	Music.interrupt(music, LULLABY)
	Lighting.set_dusk(true)
	SparkThread.run(self, socket.heart(), _heart(), &"torch")


## O frisbee se solta, e ela larga a investida lenta que fazia. Sem isso, ela dispararia no meio
## do caminho, sem aviso.
func _wake_up() -> void:
	Music.resume()
	Lighting.set_dusk(false)
	_start_retreat()
	if _state == State.CHARGE:
		_enter(State.APPROACH)


## Vai aos poucos de uma velocidade à outra, também no meio da investida.
func _change_pace() -> void:
	var before := _zeal
	var step := (1.0 - DROWSY) / GameMath.ticks(CALM_TIME)
	_zeal = move_toward(_zeal, DROWSY if is_charmed() else 1.0, step)
	if _moon:
		_moon.radius = MOON_REACH * (1.0 - _zeal) / (1.0 - DROWSY)
	if _state == State.CHARGE:
		velocity *= _zeal / before
	var is_slow_charge := _state == State.CHARGE and is_charmed()
	_stride += _zeal * (charge_speed / walk_speed if is_slow_charge else 1.0)


func _enter(state: State) -> void:
	super(state)
	_stride = 0.0


func _pace() -> float:
	return super() * _zeal


func _charge_pace() -> float:
	return charge_speed * SPEED_SCALE * _zeal


func _charge() -> void:
	super()
	velocity *= _zeal


func _state_ticks() -> int:
	match _state:
		State.CHARGE_WINDUP:
			return _windup_ticks()
		State.CHARGE_RECOVER:
			return GameMath.ticks(crash_recover_time)
	return super()


## O aviso, mais curto a cada vez que o frisbee se prendeu.
func _windup_ticks() -> int:
	return GameMath.ticks(maxf(charge_windup_time - windup_step * _charms, min_windup_time))


## Agacha virada para o Giorgino, na direção das quatro mais perto dele.
func _start_windup() -> void:
	_charge_direction = GameMath.snap_4(_gap())
	_enter(State.CHARGE_WINDUP)


## Do meio da base até o Giorgino.
func _gap() -> Vector2:
	return _to_player() - _base.position


## O que falta andar de lado para a investida reta passar por cima do Giorgino. Zero já
## na reta. Sem isso ela ia e vinha entre duas paredes, na mesma linha, sem nunca ameaçar
## quem ficava duas casas ao lado.
func _off_lane() -> Vector2:
	var gap := _gap()
	var aside := gap - gap * GameMath.snap_4(gap).abs()
	return aside if aside.length() > LANE_SLACK else Vector2.ZERO


## Depois de morder, e depois de o frisbee se soltar, ela se afasta. Sem isso, quem ela
## arremessasse no vão da porta ficaria preso atrás do corpo dela, mordido sem parar.
func _start_retreat() -> void:
	_retreat_until_tick = Clock.tick + GameMath.ticks(retreat_time)
	_retreat_way = _way_out()


func _is_retreating() -> bool:
	return Clock.tick < _retreat_until_tick


## Para onde ela toma distância: para longe do Giorgino ou, com a parede nas costas, para
## o lado que tem mais sala.
func _way_out() -> Vector2:
	var away := -GameMath.snap_4(_gap())
	var best := away
	for way: Vector2 in [away.orthogonal(), -away.orthogonal()]:
		if _room_ahead(way) > _room_ahead(best):
			best = way
	return best


## Pixels livres até a parede, contados só até onde ela chega nesse tempo.
func _room_ahead(way: Vector2) -> float:
	var wall := arena.get_center() + arena.size * way / 2.0
	var room := (wall - _base.global_position).dot(way)
	return minf(room, walk_speed * SPEED_SCALE * retreat_time)


## Entre uma investida e outra, ela olha para onde trota: para longe, enquanto toma
## distância, e depois para a reta do Giorgino. Ela só se vira para um rumo que dura: o passo de
## lado que a põe na reta sai sem giro. O frisbee no ar puxa os olhos dela, se ele não está atrás.
func _face_player() -> void:
	var before := _drawn_look
	super()
	if _state != State.APPROACH:
		return
	if _is_retreating():
		_look = _retreat_way
	elif _off_lane() != Vector2.ZERO:
		_look = _off_lane().normalized()
	if _look != _way:
		_way = _look
		_way_tick = Clock.tick
	_drawn_look = _look if Clock.tick - _way_tick >= TURN_TICKS else before
	for disc: Boomerang in get_tree().get_nodes_in_group("boomerangs"):
		var toward := disc.global_position - _heart()
		if toward.dot(_look) > 0.0:
			_drawn_look = GameMath.snap_8(toward)


## A mordida vai do corpo até a ponta do focinho.
func _check_charge_hit() -> void:
	var ahead := _charge_direction * SNOUT
	_reach.size = (_base.shape as RectangleShape2D).size + REACH_MARGIN + ahead.abs()
	var probe := Probe.new(_reach, _base.global_position + ahead / 2.0, [get_rid()])
	for target: Object in probe.touched(self, 32):
		if target is Player:
			(target as Player).take_hit(charge_damage, _charge_direction)
			_charge_landed = true


func _sheet_now() -> SpriteSheet:
	if not is_charmed():
		return shell_sheet
	var left := _charm_until_tick - Clock.tick
	var settling := Clock.tick - _charm_tick < RUFFLE_TICKS
	var shivers := left <= DiscSocket.LOOSE_TICKS and posmod(left, 2 * SHIVER_TICKS) < SHIVER_TICKS
	return ruffled_sheet if settling or shivers else core_sheet


## As patas acompanham a velocidade, e calma ela investe andando. Quem apanha fica com a cor
## cheia, também no fôlego depois da investida: escurecida como quem se cansou, ela se confundiria
## com a eriçada.
func _show(
	clip: StringName,
	look: Vector2,
	elapsed: int,
	left := SpriteSheet.ENDLESS,
	color := Hit.NO_FLASH,
	warning := false
) -> void:
	if clip == &"charge" and is_charmed():
		clip = &"walk"
	if clip in [&"walk", &"charge"] and elapsed > 0:
		elapsed = int(_stride)
	super(clip, look, elapsed, left, Hit.NO_FLASH if is_charmed() else color, warning)


## Calma, ela anda sem barulho e não levanta poeira.
func _play_state_sounds() -> void:
	if not is_charmed():
		super()
	elif Clock.tick - _charm_tick == PURR_LAG:
		Sfx.play(&"panther_charmed", self)


func _kick_dust() -> void:
	if not is_charmed():
		super()


func _die() -> void:
	DiscSocket.set_all(self, false)
	Lighting.set_dusk(false)
	super()
