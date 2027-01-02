class_name Boss
extends Creature
## Chefe do tutorial: o guardião de gelo. É o exame das três ferramentas.
##
## Coberto pela casca de gelo, ele ignora espada e bomba: só a chama quebra a
## casca, que volta depois de shell_regrow_time. Sem a casca, o núcleo apanha
## da espada e mais ainda da bomba. Os ataques são sempre avisados, piscando em
## amarelo. A pancada no chão solta uma onda que só se evita no ar, com a mola.
## A investida corre em linha reta na direção travada durante o aviso.
##
## Com thick_shell ligado, ele é o guardião antigo, o chefe da geleira: a casca é
## de gelo grosso, na paleta do gelo grosso, e só a chama forte a quebra. A
## chama comum só o faz piscar em cinza, como o gelo grosso do mapa.
##
## Com stone_shell e tall_waves ligados, ele é o colosso, o chefe da pedreira: a
## casca é de pedra rachada e só a bomba a abre, e a pancada solta a onda alta,
## que só o pulo da mola forte passa. É o exame da mola forte.
##
## Com fills_arena ligado, que é como estão os quatro chefes antigos, ele luta na sala
## inteira: a onda corre até a parede mais longe, e a investida só sai contra quem ela
## alcança. Em quem foge para longe ou se esconde no vão da porta, ele repete a pancada.
## O golpe dele também não joga o personagem para fora da sala.
##
## Quem fica mais de um segundo onde a espada o alcança leva um golpe, com meio segundo de aviso
## (enemies/cling.gd). Vale para todo chefe. Ele larga o que fazia, menos um ataque, e depois
## continua de onde estava.
##
## Não há dano por contato. Encostar nele só troca momento pela física, e ele
## é muito mais pesado que o personagem.

signal defeated

enum State {
	DORMANT,
	APPROACH,
	SLAM_WINDUP,
	SLAM_RECOVER,
	CHARGE_WINDUP,
	CHARGE,
	CHARGE_RECOVER,
	SNAP_WINDUP,
	SNAP,
	DEAD,
}

## Onde ele pode armar o golpe de quem cola nele. Nos outros estados ele já está atacando.
const CALM: Array[State] = [State.APPROACH, State.SLAM_RECOVER, State.CHARGE_RECOVER]

## Segundos antes de a casca voltar em que ela pisca, como aviso.
const REGROW_WARNING_TIME := 1.0
## Ticks da pose da pancada antes de o chefe mostrar o cansaço.
const SLAM_POSE_TICKS := 24
## Desses, quantos passam antes de o corpo começar a escurecer de cansaço. O instante da
## batida é o mais forte da luta e fica com a cor cheia.
const BRIGHT_TICKS := 8
## Folga, em pixels, entre a base e a borda da arena. Encostada na linha exata da parede, a
## base descia no vão da porta, prendia nas quinas dele e não saía mais para os lados: com
## o personagem ao lado, o chefe ficava ali a luta inteira (2026-12-24).
const ARENA_GAP := 0.5
## Quanto a investida alcança os pés de quem está fora da arena, no vão da porta.
const DOORWAY_REACH := 11.0
## Distância, em pixels, em que a tela sempre mostra o chefe inteiro o bastante para o
## aviso da investida ser visto. A câmera guarda mais do que isto dos dois lados
## (world/camera_follow.gd).
const SEEN_FROM := 6.0 * ChapterMap.TILE

## Ticks antes do fim da espera em que ele começa a acordar, os mesmos em que o desenho se
## levanta. No som, o corpo se mexe primeiro, e a voz sai com ele já de pé.
const WAKE_LEAD := 28
## Ticks de uma volta da corrida no desenho da investida. O som dela soa de novo a cada uma, e
## a poeira sobe a cada passada, que é meia volta.
const STRIDE_TICKS := 16
## Ticks do golpe de quem cola nele e da volta ao passo.
const SNAP_TICKS := 24
## Velocidade, em pixels por segundo, com que esse golpe joga o personagem para longe, e até onde
## ele chega com ela, em pixels. Com um buraco nesse caminho, o golpe fere sem empurrar.
const SNAP_PUSH_SPEED := 360.0
const SNAP_PUSH_REACH := 48.0

## Faixa da luta, em audio/music/.
@export var music := &"boss_early"

@export_group("Voz")
## Sons de quando ele acorda e do aviso de cada golpe, em audio/sfx/. Cada chefe tem os seus. A
## pancada pede um pulo, e a investida, sair da frente, então cada uma avisa de um jeito.
@export var wake_sound := &"crab_wake"
@export var warning_sound := &"crab_warn"
@export var charge_warning_sound := &"crab_charge_warn"
## Uma volta da corrida na investida, do que toca o chão: pernas, patas, estaca ou botas.
@export var charge_sound := &"charge_legs"
## O aviso do golpe de quem cola nele, e o golpe.
@export var snap_warning_sound := &"crab_snap_warn"
@export var snap_sound := &"crab_snap"

@export_group("Vida")
## Segundos até a casca de gelo voltar depois de quebrada.
@export_range(0.5, 20.0, 0.5) var shell_regrow_time := 6.0
## Ligado, a casca é de gelo grosso e só a chama forte a quebra.
@export var thick_shell := false
## Ligado, a casca é de pedra rachada e só a explosão da bomba a abre. É o
## colosso, o miniboss do castelo final.
@export var stone_shell := false
## Ligada, a pancada solta a onda alta, que só o pulo da mola forte passa.
@export var tall_waves := false

@export_group("Desenhos")
## Folha com a casca e folha do núcleo exposto (enemies/creature_art.gd). Quem
## não tem casca usa só a do núcleo.
@export var shell_sheet: SpriteSheet
@export var core_sheet: SpriteSheet
## Folha dos cacos em que a casca parte (enemies/shell_shards.gd).
@export var shards_sheet: SpriteSheet
## Casas entre o Giorgino e a borda de cima ou a de baixo da tela, até onde a câmera chega para
## mostrar o chefe inteiro.
@export_range(1.0, 4.0, 0.5) var view_edge := CameraFollow.SUBJECT_EDGE

@export_group("Comportamento")
## Segundos parado depois que o personagem entra na sala.
@export_range(0.0, 3.0, 0.1) var wake_time := 1.0
## Velocidade de aproximação, em pixels por segundo.
@export_range(0.0, 400.0, 1.0) var walk_speed := 56.0
## Segundos se aproximando entre um ataque e outro.
@export_range(0.1, 5.0, 0.1) var approach_time := 1.6
## Segundos de aviso antes da pancada no chão.
@export_range(0.1, 3.0, 0.05) var slam_windup_time := 0.9
## Segundos parado depois da pancada.
@export_range(0.1, 5.0, 0.1) var slam_recover_time := 1.4
## Segundos de aviso antes da investida, com a direção já travada.
@export_range(0.1, 3.0, 0.05) var charge_windup_time := 0.7
## Velocidade da investida, em pixels por segundo.
@export_range(0.0, 1200.0, 1.0) var charge_speed := 420.0
## Duração da investida, em segundos.
@export_range(0.05, 2.0, 0.05) var charge_time := 0.45
## Segundos parado depois da investida.
@export_range(0.1, 5.0, 0.1) var charge_recover_time := 1.0
## Dano da investida.
@export_range(1, 10, 1) var charge_damage := 2
## Ligado, a onda corre até a parede mais longe, quem está fora do alcance da investida
## leva outra pancada no lugar dela, e nenhum golpe joga o personagem para fora da sala.
@export var fills_arena := false
## Dano do golpe de quem cola nele (enemies/cling.gd).
@export_range(1, 10, 1) var snap_damage := 2

## Interior da sala, em coordenadas globais. A base do chefe nunca sai dele,
## nem pela porta. Vazio, sem limite.
var arena := Rect2()

var _state := State.DORMANT
var _state_tick := 0
var _shell := true
var _shell_break_tick := -100000
var _next_is_slam := true
var _charge_direction := Vector2.DOWN
var _charge_landed := false
var _defeated := false
var _look := Vector2.DOWN
## O lado em que ele está desenhado, que só muda quando o personagem passa bem da divisa.
var _drawn_look := Vector2.DOWN
var _cling := Cling.new()
## Ticks da aproximação que o golpe interrompeu, para ele não adiar o ataque seguinte.
var _approached := 0


func _ready() -> void:
	# Um chefe é sólido também para o personagem no ar.
	collision_layer = Layers.SCENERY
	collision_mask = Layers.SCENERY | Layers.ENEMY | Layers.AIR
	health = max_health


func is_dead() -> bool:
	return _defeated


## Deixa de barrar o caminho, para quem voa ou cava. A espada ainda a alcança.
func _let_pass() -> void:
	collision_layer = Layers.AIR


## Volta a barrar o caminho, assim que o Giorgino sai de dentro dela. Chamado a cada tick:
## o Godot não move quem começa o passo dentro de algo sólido.
func _bar_again() -> void:
	if collision_layer == Layers.AIR and not _player_in_reach(false):
		collision_layer = Layers.SCENERY


## Volta ao ponto inicial com vida e casca, a menos que já tenha sido derrotado.
func reset() -> void:
	if _defeated:
		return
	ShellShards.clear(get_tree())
	_restore()
	_shell = true
	_next_is_slam = true
	_approached = 0
	_enter(State.DORMANT)


## Liga ou desliga o chefe quando o personagem entra ou sai da sala.
func set_active(active: bool) -> void:
	reset()
	_set_running(active and not _defeated)


## Com a casca, só o fogo tem efeito, e ele quebra a casca. Sem a casca, cada
## tipo de golpe causa dano conforme o multiplicador.
func take_hit(amount: int, _direction: Vector2, kind := Hit.Kind.SWORD) -> void:
	if _state == State.DEAD:
		return
	if not _shell:
		_take_damage(amount, kind)
	elif _breaks_shell(kind):
		_break_shell(&"armor_break" if stone_shell else &"shell_break")
	else:
		_refuse()


## A casca comum cede a qualquer fogo. A casca grossa, só à chama forte. A
## casca de pedra, só à explosão.
func _breaks_shell(kind: Hit.Kind) -> bool:
	if stone_shell:
		return Hit.is_blast(kind)
	if thick_shell:
		return Hit.is_strong_fire(kind)
	return Hit.is_fire(kind)


## A casca se parte, e começa a contar o tempo até ela voltar.
func _break_shell(sound: StringName) -> void:
	_shell = false
	_shell_break_tick = Clock.tick
	_hit_tick = Clock.tick
	ShellShards.scatter(self, shards_sheet)
	Sfx.play(sound, self)


## Conta os ticks que faltam para a casca voltar. O som começa antes e fecha com ela: quem
## está batendo ouve que o tempo acaba.
func _regrow(left: int) -> void:
	if left == GameMath.ticks(_regrow_lead()):
		Sfx.play(_regrow_sound(), self)
	_shell = left <= 0


func _regrow_ticks_left() -> int:
	return GameMath.ticks(shell_regrow_time) - (Clock.tick - _shell_break_tick)


## Ticks até a casca fechar, zero com ela inteira. É o relógio dos cacos dela no chão.
func shell_ticks_left() -> int:
	return 0 if _shell else _regrow_ticks_left()


## O som da casca que volta, do material dela.
func _regrow_sound() -> StringName:
	return &"stone_regrow" if stone_shell else &"shell_regrow"


## Segundos entre o começo desse som e o instante em que a casca fecha nele. Os dois de casca
## correm enquanto ela pisca.
func _regrow_lead() -> float:
	return REGROW_WARNING_TIME


## O som da pancada, da matéria que bate no chão. O guardião só tem gelo nas pinças com a casca.
func _slam_sound() -> StringName:
	return &"slam_ice" if _shell and not stone_shell else &"boss_slam"


## Dano no chefe já sem proteção, conforme o multiplicador de cada golpe.
## Com room, o golpe tira no máximo room pontos de vida, já contado o fator dele (a
## bomba forte vale dois, a Bomba x3, quatro).
func _take_damage(amount: int, kind: Hit.Kind, room := -1) -> void:
	var before := health
	if not _lose_health(amount, kind):
		return
	if room >= 0:
		health = maxi(health, before - room)
	if health <= 0:
		Sfx.play(&"boss_die", self)
		_die()
	else:
		Sfx.play(&"boss_hit", self)


## O golpe em quem aceita um tanto de dano por vez e já levou taken dele: tira no máximo o
## que falta para cap e devolve quanto tirou. Antes de 2027-01-01 o teto vinha antes do
## fator, e a bomba forte e a Bomba x3 passavam dele.
func _take_capped(amount: int, kind: Hit.Kind, taken: int, cap: int) -> int:
	var before := health
	_take_damage(amount, kind, cap - taken)
	return before - health


func _physics_process(delta: float) -> void:
	if _state == State.DEAD:
		return
	_update_state()
	match _state:
		State.APPROACH:
			velocity = _look * _pace()
		State.CHARGE:
			# A investida segue pela física: só batidas mudam a velocidade.
			pass
		_:
			velocity = velocity.move_toward(Vector2.ZERO, friction * delta)
	move_with_impacts()
	_keep_in_arena()
	if _state == State.CHARGE and not _charge_landed:
		_check_charge_hit()
	if fills_arena:
		_keep_player_in()
	_play_state_sounds()
	if _state == State.CHARGE:
		_kick_dust()
	_update_visuals()


## A velocidade do andar agora, em pixels por segundo.
func _pace() -> float:
	return walk_speed * SPEED_SCALE


## O que soa no meio de um estado: ele acorda enquanto se levanta e corre enquanto investe.
func _play_state_sounds() -> void:
	var elapsed := Clock.tick - _state_tick
	if _state == State.DORMANT and elapsed == _state_ticks() - WAKE_LEAD:
		Sfx.play(wake_sound, self)
	elif _state == State.CHARGE and elapsed % STRIDE_TICKS == 0:
		Sfx.play(charge_sound, self)


## A poeira do piso que as patas deixam para trás na investida.
func _kick_dust() -> void:
	if (Clock.tick - _state_tick) % (STRIDE_TICKS / 2) == 0:
		_puff()


## Um tufo baixo da poeira do piso, a away pixels dos pés dele.
func _puff(away := Vector2.ZERO) -> void:
	var foot := _base.global_position + away
	foot.y += (_base.shape as RectangleShape2D).size.y / 2.0
	OneShot.spawn(self, Chapter.theme_under(self, foot).rubble, &"low", foot, false)


func _update_state() -> void:
	var now := Clock.tick
	if not _shell:
		_regrow(_regrow_ticks_left())
	if _state != State.SNAP:
		_face_player()
	if _update_snap() or now - _state_tick < _state_ticks():
		return
	match _state:
		State.DORMANT, State.SLAM_RECOVER, State.CHARGE_RECOVER:
			_enter(State.APPROACH)
		State.APPROACH:
			_charge_direction = _look
			var slams := _next_is_slam or (fills_arena and not _charge_reaches())
			_enter(State.SLAM_WINDUP if slams else State.CHARGE_WINDUP)
			_next_is_slam = not slams
		State.SLAM_WINDUP:
			_slam()
			_enter(State.SLAM_RECOVER)
		State.CHARGE_WINDUP:
			_charge()
		State.CHARGE:
			_enter(State.CHARGE_RECOVER)


## Conta a paciência com quem cola nele, avisa, golpeia e volta ao que fazia. Diz se ele está
## nisso.
func _update_snap() -> bool:
	var elapsed := Clock.tick - _state_tick
	if _state in CALM and _is_fed_up():
		_approached = elapsed if _state == State.APPROACH else 0
		_enter(State.SNAP_WINDUP)
	elif _state == State.SNAP_WINDUP and elapsed >= _state_ticks():
		_snap()
		_enter(State.SNAP)
	elif _state == State.SNAP and elapsed >= _state_ticks():
		_after_snap()
	return _state in [State.SNAP_WINDUP, State.SNAP]


## Um tick de descanso com o relógio de quem cola correndo. Diz se a paciência acabou.
func _is_fed_up() -> bool:
	return _cling.watch(Player.find(get_tree()), _base)


## Depois do golpe, a aproximação segue de onde parou.
func _after_snap() -> void:
	_enter(State.APPROACH)
	_state_tick -= _approached


## Ticks que o estado de agora dura.
func _state_ticks() -> int:
	var seconds := 0.0
	match _state:
		State.DORMANT:
			seconds = wake_time
		State.APPROACH:
			seconds = approach_time
		State.SLAM_WINDUP:
			seconds = slam_windup_time
		State.SLAM_RECOVER:
			seconds = slam_recover_time
		State.CHARGE_WINDUP:
			seconds = charge_windup_time
		State.CHARGE:
			seconds = charge_time
		State.CHARGE_RECOVER:
			seconds = charge_recover_time
		State.SNAP_WINDUP:
			seconds = Cling.WARNING
		State.SNAP:
			return SNAP_TICKS
	return GameMath.ticks(seconds)


## Segura a base dentro da arena, sem encostar na borda. As paredes já fazem isso, então na
## prática só a porta muda alguma coisa: o chefe não sai da sala atrás do personagem.
func _keep_in_arena() -> void:
	if not arena.has_area():
		return
	var half := (_base.shape as RectangleShape2D).size / 2.0 + Vector2.ONE * ARENA_GAP
	var low := arena.position + half - _base.position
	var high := arena.end - half - _base.position
	global_position = global_position.clamp(low, high)


## Para no vão da porta o personagem arremessado por um golpe. Sair da sala repõe o chefe
## inteiro, e um golpe tomado perto da porta custava a luta toda. Andando, ele sai.
func _keep_player_in() -> void:
	var player := Player.find(get_tree())
	if not player or not player.is_knocked_back() or not arena.has_area():
		return
	if not arena.grow(DOORWAY_REACH).has_point(player.global_position):
		player.velocity = Vector2.ZERO


func _face_player() -> void:
	var to_player := _to_player()
	if to_player != Vector2.ZERO:
		_look = GameMath.snap_8(to_player)
	_drawn_look = _drawn_toward(to_player)


## Para que lado ele se desenha. O corpo não gira no lugar no meio de um ataque: a investida
## vale na direção dela, e a pancada, do lado em que o aviso começou. Cansado, ele fica como está.
func _drawn_toward(to_player: Vector2) -> Vector2:
	match _state:
		State.CHARGE_WINDUP, State.CHARGE:
			return _charge_direction
		State.SLAM_WINDUP, State.SLAM_RECOVER, State.CHARGE_RECOVER:
			return _drawn_look
	return turned(_drawn_look, to_player)


## Diz se a investida pega quem ficar parado: perto o bastante, à vista e fora do vão da
## porta, onde a base dele não entra.
func _charge_reaches() -> bool:
	var to_player := _to_player()
	var run := charge_speed * SPEED_SCALE * charge_time
	var reach := minf(run + (_base.shape as RectangleShape2D).size.x / 2.0, SEEN_FROM)
	if to_player.length() > reach:
		return false
	return not arena.has_area() or arena.grow(DOORWAY_REACH).has_point(global_position + to_player)


## Pancada no chão: a onda nasce nos pés do chefe e corre pela sala.
func _slam() -> void:
	Sfx.play(_slam_sound(), self)
	var wave := Shockwave.new()
	if fills_arena and arena.has_area():
		wave.max_radius = _farthest_corner()
	FloorEffects.of(self).add_child(wave)
	wave.start(global_position, tall_waves)
	Scars.crack(self, global_position)


## Distância até o canto mais longe da arena.
func _farthest_corner() -> float:
	var middle := arena.get_center()
	return ((global_position - middle).abs() + arena.size / 2.0).length()


## Sai em linha reta, na direção travada durante o aviso.
func _charge() -> void:
	_charge_landed = false
	velocity = _charge_direction * charge_speed * SPEED_SCALE
	_enter(State.CHARGE)


## Durante a investida, procura o personagem numa área um pouco maior que a
## base. Uma investida acerta no máximo uma vez.
func _check_charge_hit() -> void:
	var target := _player_in_reach(false)
	if target:
		target.take_hit(charge_damage, _charge_direction)
		_charge_landed = true


## O aviso desse golpe, para quem não usa os estados daqui.
func _warn_snap() -> void:
	_face_player()
	Sfx.play(snap_warning_sound, self)


## O golpe de quem cola nele: pega quem ainda está onde a espada o alcança, de qualquer lado, e o
## joga para longe.
func _snap() -> void:
	Sfx.play(snap_sound, self)
	var player := Player.find(get_tree())
	if not Cling.reaches(player, _base):
		return
	player.take_hit(snap_damage, _look)
	if _is_firm_behind(player):
		player.add_impact_velocity(_look * SNAP_PUSH_SPEED - player.velocity)


## Se o chão é firme de onde o personagem está até onde o empurrão o leva.
func _is_firm_behind(player: Player) -> bool:
	var chapter := Chapter.find(get_tree())
	if not chapter:
		return true
	for share: float in [0.0, 0.5, 1.0]:
		var spot := player.global_position + _look * SNAP_PUSH_REACH * share
		if chapter.map.is_pit(ChapterMap.cell_of(spot)):
			return false
	return true


## O corpo começa a se levantar, e a poeira de quem estava parado faz tempo sobe.
func _stir() -> void:
	Debris.spout(self, global_position, {&"small": 3}, 4, 0.8, 0.0, false)


## Troca de estado. Os avisos têm som.
func _enter(state: State) -> void:
	if state != _state and state == State.SLAM_WINDUP:
		Sfx.play(warning_sound, self)
	elif state != _state and state == State.CHARGE_WINDUP:
		Sfx.play(charge_warning_sound, self)
	elif state != _state and state == State.SNAP_WINDUP:
		Sfx.play(snap_warning_sound, self)
	# Todo ataque recomeça a paciência dele.
	if state not in CALM:
		_cling.reset()
	_state = state
	_state_tick = Clock.tick
	# O aviso já começa do lado certo.
	if state in [State.CHARGE_WINDUP, State.SNAP_WINDUP]:
		_face_player()


func _die() -> void:
	_defeated = true
	_enter(State.DEAD)
	velocity = Vector2.ZERO
	# O chefe sai do jogo na hora, e a queda dele é um desenho à parte.
	BossFall.spawn(art, core_sheet, _drawn_look)
	get_tree().call_group(ShellShards.GROUP, &"crumble")
	get_tree().call_group(Shockwave.GROUP, &"disarm")
	visible = false
	_set_solid(false)
	defeated.emit()


## Folha de agora: a casca, que pisca antes de voltar, ou o núcleo.
func _sheet_now() -> SpriteSheet:
	if not shell_sheet:
		return core_sheet
	var returning := false
	if not _shell:
		var left := _regrow_ticks_left()
		returning = left < GameMath.ticks(REGROW_WARNING_TIME) and posmod(left, 10) < 4
	return shell_sheet if _shell or returning else _exposed_sheet()


## Folha sem a casca. A sentinela tem uma a mais no meio.
func _exposed_sheet() -> SpriteSheet:
	return core_sheet


## Escolhe a sequência e o clarão de cada estado: amarelo piscando no aviso de
## cada ataque e mais escuro parado depois de atacar. Antes da luta, ele descansa, e
## se levanta nos últimos ticks da espera.
func _update_visuals() -> void:
	var elapsed := Clock.tick - _state_tick
	var left := _state_ticks() - elapsed
	var clip := &"walk"
	var color := Hit.NO_FLASH
	match _state:
		State.DORMANT:
			clip = &"rest"
			if left == _sheet_now().exit_ticks(clip):
				_stir()
		State.APPROACH:
			# Do primeiro passo, que é a pose a que as outras levam.
			if velocity.length() <= 2.0:
				elapsed = 0
		State.SLAM_WINDUP:
			clip = &"slam_windup"
		State.SLAM_RECOVER:
			clip = &"slam"
			var tiring := float(elapsed - BRIGHT_TICKS) / (SLAM_POSE_TICKS - BRIGHT_TICKS)
			color = Hit.tiredness(clampf(tiring, 0.0, 1.0))
			if elapsed >= SLAM_POSE_TICKS:
				clip = &"recover"
				elapsed -= SLAM_POSE_TICKS
		State.CHARGE_WINDUP:
			clip = &"charge_windup"
		State.CHARGE:
			clip = &"charge"
		State.CHARGE_RECOVER:
			clip = &"halt"
			color = Hit.TIRED_FLASH
		State.SNAP_WINDUP:
			clip = &"snap_windup"
		State.SNAP:
			clip = &"snap"
	var warning := _state in [State.SLAM_WINDUP, State.CHARGE_WINDUP, State.SNAP_WINDUP]
	_show(clip, _drawn_look, elapsed, left, color, warning)


func _show(
	clip: StringName,
	look: Vector2,
	elapsed: int,
	left := SpriteSheet.ENDLESS,
	color := Hit.NO_FLASH,
	warning := false
) -> void:
	art.sheet = _sheet_now()
	super(clip, look, elapsed, left, color, warning)
