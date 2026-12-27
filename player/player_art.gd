class_name PlayerArt
extends Node2D
## O desenho do Giorgino, o nó que sobe e cresce no pulo enquanto a sombra e a
## colisão ficam no chão. Escolhe o quadro pela postura, pela frente e pela
## ferramenta em uso, e mostra o golpe recebido, a trava da espada e o cansaço.
## Só lê o estado do personagem (player/player.gd), que chama refresh no fim de
## cada passo da física.

## Clarão sobre o desenho sem vida (world/lighting/body.gdshader). A corrida não tem
## tom: o desenho inclinado e os passos rápidos bastam (pedido de Marcelo em
## 2026-11-08).
const DEAD_FLASH := Color(0.16, 0.12, 0.28, 0.4)
## Quanto do corpo aparece, por dentro do contorno, no pisca de quem acabou de apanhar, e
## os ticks do pisca. O contorno fica, senão ele some no piso claro.
const FADED := 0.3
const FADE_TICKS := 6
const SHEET := preload("res://art/giorgino.res")
## Sujo da gosma da granada do ugly, enquanto a espada está travada (pedido de
## Marcelo em 2026-11-08: a gosma tem que ser desenho).
const GOO_SHEET := preload("res://art/giorgino_goo.res")
## O pulo, limpo e sujo, e o golpe no ar, desenhados em cada tamanho por que ele passa:
## ampliado, um pixel sai maior que o outro, e os olhos, um diferente do outro.
const LEAP_SHEET := preload("res://art/giorgino_leap.res")
## O estalo do ponto em que ele apanha, o mesmo da espada, e a que distância do meio do corpo
## ele fica, do lado de onde veio o golpe.
const SPARK := preload("res://art/hit_spark.res")
const HIT_REACH := 12.0
## O bloco de gelo de quem caiu num lago (Player.FREEZE_TICKS). Ele se desenha por cima do corpo e
## deixa ver através, e a cor do frio vem só dele.
const ICED := preload("res://art/iced.res")
## Gotas de suor do cansaço.
const SWEAT := preload("res://art/sweat.res")
## Parado, ele pisca de tempos em tempos: a cada três respirações, e só enquanto dura o
## primeiro quadro delas, que é a pose do pisca. Fora disso, o corpo saltaria.
const BLINK_EVERY := 192
const BLINK_TICKS := 8
## Manias de quem espera: em que tick da volta cada uma começa e quantas vezes ela se
## repete. Qualquer botão o traz de volta.
const HABITS: Array[Array] = [
	[330, &"look", 1],
	[480, &"nag", 1],
	[960, &"scratch", 5],
	[1290, &"sniff", 1],
	[1620, &"stretch", 1],
	[1950, &"shake", 4],
]
const HABITS_LAP := 2100
## A reclamação de quem espera: os ticks dela em que a pata bate no chão e em que cada latido
## começa (TAPS e BARKS, em tools/pixel/models/giorgino_nag.py). Depois de tantas voltas ele
## desiste, para o jogo largado aberto não latir sem parar.
const NAG_TAPS: Array[int] = [15, 30, 45, 60, 159, 174]
const NAG_BARKS: Array[int] = [72, 102]
const NAG_LAPS := 3
## Ticks do passo em que o corpo passa por cima do pé apoiado. O pé fica parado no chão
## (_planted, em tools/pixel/models/giorgino_steps.py), e é ali que a pegada fica.
const OVER_FOOT := 5
## Barra da espada travada, na cor da gosma, e o branco dela ao apertar o ataque
## sem efeito, por tantos ticks.
const LOCK_WIDTH := 24.0
const LOCK_COLOR := Color("#f259d9")
const DENIED_COLOR := Color.WHITE
const DENIED_TICKS := 6
## Quanto o desenho alcança a posição real por tick depois de cruzar um degrau.
const CATCH_UP := 3.0
## Meio do corpo, que fica no lugar enquanto ele encolhe caindo num buraco, e os
## lados para onde ele vira na queda, um a cada tantos ticks.
const BODY_MIDDLE := -24.0
const TUMBLE: Array[Vector2] = [Vector2.DOWN, Vector2.RIGHT, Vector2.UP, Vector2.LEFT]
const TUMBLE_TICKS := 3
## O tick da pancada em que ele cai rodando: jogado para trás, de patas abertas.
const TUMBLE_POSE := 7
## Gestos curtos, que nada mudam no jogo: lançar o frisbee, lançar a chama, pôr a bomba,
## tocar o chão depois do pulo, se refazer da pancada e festejar um achado. O número
## são os ticks que cada um resiste a quem já saiu andando.
const GESTURES := {&"throw": 5, &"cast": 8, &"place": 6, &"land": 3, &"hurt": 0, &"cheer": 0}
## O fogo sai da palma da pata livre, como o feitiço da mão do mago (pedido de Marcelo em
## 2026-12-26). Onde ela fica com ele de frente, de lado e de costas, a partir da origem dele,
## em pixels de arte (PALM_AT, em tools/pixel/models/giorgino.py), e o clarão que se abre nela.
const PALM_DOWN := Vector2(4.0, -1.0)
const PALM_SIDE := Vector2(20.0, -10.0)
const PALM_UP := Vector2(-17.0, -25.0)
const PALM_FLASH := preload("res://art/palm_flash.res")
## Em quantos ticks o desenho do que saiu da palma entra na linha do voo (drift).
const JOIN_TICKS := 8.0
## Ticks parado contra uma parede, com o botão apertado, até ele a empurrar, e ticks
## que a pose dura depois do último toque num bloco.
const STUCK_TICKS := 12
const PUSH_HOLD := 6
## As poses de quem segura a carga: a que cresce, parado e andando, e a completa.
const CHARGING: Array[StringName] = [&"brace", &"prowl", &"brim", &"stalk"]
## Agachado, no pouso, a parte molhada do corpo fica mais perto do chão.
const SQUAT := 0.6
## Tick de um gesto que não está em curso.
const NEVER := -1000
## A sola das patas, a partir da origem dele.
const SOLE := 8.0
## A velocidade para a qual os passos foram desenhados (tools/pixel/models/giorgino_steps.py).
## Andando mais depressa, a folha passa mais depressa, e o pé continua grudado no chão.
const DRAWN_SPEED := 180.0

## Quanto ele cresce no alto do pulo comum, por estar mais perto da câmera. O
## pulo da mola forte cresce na mesma proporção, logo mais.
@export_range(0.0, 1.0, 0.05) var jump_growth := 0.25

## Quanto o desenho ainda está fora da posição real, em pixels, depois de
## cruzar um degrau.
var lag := 0.0

## Altura que o tamanho do desenho acompanha, com um pequeno atraso.
var _grown_height := 0.0
## Desde que tick ele está parado e sem botão apertado.
var _still_since := 0

## A pose de agora: a sequência, para que lado, quantos ticks dela já passaram e
## quantos faltam para outra tomar o lugar.
var _clip := &"idle"
var _toward := Vector2.DOWN
var _elapsed := 0
var _left := SpriteSheet.ENDLESS

var _gesture := &"land"
var _gesture_toward := Vector2.DOWN
var _gesture_tick := NEVER
var _was_airborne := false
## Há quantos ticks ele voa de uma pancada.
var _thrown := 0
## Há quantos ticks ele abana a ventarola. Todo sopro começa com ela no alto, e o som dela
## (HandFan.SOUND_TICKS) sai de duas em duas abanadas.
var _fanned := 0
## O que a água fez com o corpo, como o shader já sabe (Wading.soak).
var _soak := Vector4.ZERO
## O grau da espada na pata, como o shader já sabe (Sword.grade).
var _blade := 1
## Há quantos ticks ele está preso contra uma parede, e até que tick empurra.
var _stuck := 0
var _push_until := 0
## Há quantos ticks ele anda ou corre sem parar. Os passos contam daqui, e não do relógio,
## para o primeiro ser sempre o do pé que chega ao chão. Andando, cada tick vale quanto a
## velocidade dele passa de DRAWN_SPEED. Cansado, vale meio.
var _stride := 0.0
## Quanto ele já desceu para as quatro patas, em ticks da passagem (rise).
var _crouch := 0
## O último tick em que ele andou, para a freada (halt) contar dali.
var _walked_tick := NEVER

@onready var _player: Player = get_parent()
@onready var _body: Sprite2D = $Art
@onready var _sword: Sword = $Sword
@onready var _sweat: Sprite2D = $Sweat
@onready var _ice: Sprite2D = $Ice
@onready var _lock_bar: Node2D = $SwordLock


func _ready() -> void:
	_still_since = Clock.tick
	Footing.plant(_body, _player, SOLE)
	_lock_bar.z_index = Lighting.LAYER + 1
	_lock_bar.draw.connect(_draw_lock)


## Faz um gesto, a partir deste tick (GESTURES). elapsed é o quanto dele já passou.
func gesture(clip: StringName, elapsed := 0) -> void:
	_gesture = clip
	_gesture_toward = _player.facing
	_gesture_tick = Clock.tick - elapsed


## Onde está a palma aberta de quem lança o fogo para way, a partir da origem dele.
static func palm(way: Vector2) -> Vector2:
	if way.x != 0.0:
		return PALM_SIDE * Vector2(signf(way.x), 1.0) * ArtTexture.PIXEL
	return (PALM_DOWN if way.y > 0.0 else PALM_UP) * ArtTexture.PIXEL


## Quanto falta para o desenho do que saiu da palma, a from de distância da linha do voo,
## entrar nela, age ticks depois. Quem acerta é o tiro, que já nasce na linha.
static func drift(from: Vector2, age: int) -> Vector2:
	return from * (1.0 - smoothstep(0.0, JOIN_TICKS, age))


## Lança pela palma um tiro cujo desenho, sem isso, nasceria em at. Devolve a que distância
## dali a palma está (drift).
func cast(at: Vector2) -> Vector2:
	gesture(&"cast")
	flash_palm()
	return _player.position + palm(_player.facing) - at


## O clarão na palma. De costas para a câmera, ele fica atrás da pata.
func flash_palm() -> void:
	var clip := PALM_FLASH.clip_for(&"flash", _player.facing)
	OneShot.attach(self, PALM_FLASH, clip, palm(_player.facing), _player.facing == Vector2.UP)


## O passo que ele deu por último desde que saiu do lugar, contado quando o corpo passa por
## cima do pé apoiado. -1 antes do primeiro. Os pares são do pé do lado da espada.
func footfall() -> int:
	return floori((_stride - OVER_FOOT) / (SHEET.duration(&"walk_down") / 2.0))


## O estalo do golpe que ele recebeu, na direção em que o golpe veio.
func spark(direction: Vector2) -> void:
	var middle := _player.global_position + Vector2(0.0, BODY_MIDDLE - _player.get_height())
	OneShot.spawn(_player, SPARK, &"hit", middle - direction.normalized() * HIT_REACH)


func refresh() -> void:
	_place()
	_feel_ahead()
	_settle()
	_show_frame()
	_body.set_instance_shader_parameter(&"flash", _flash())
	var fades := _player.is_invincible() and not (_player.is_dead() or _is_frozen())
	fades = fades and Clock.tick % FADE_TICKS < FADE_TICKS / 2
	Footing.fade(_body, FADED if fades else 1.0)
	_show_water()
	_show_blade()
	_show_lock()
	_show_ice()
	_sweat.visible = _player.sprint.is_tired() and not _player.is_dead()
	if _sweat.visible:
		SWEAT.apply(_sweat, SWEAT.frame(&"drip", Clock.tick))


## No ar, o corpo sobe e cresce. O crescimento é por pixel de altura, então o
## pulo da mola forte cresce mais. Caindo num buraco, ele encolhe até sumir, e na água,
## afunda até a barriga.
func _place() -> void:
	var falls := _player.state == Player.State.FALL
	var height := _player.get_height()
	if falls and _player.vortex:
		height *= PitFall.height_left(_player.ticks_in_state())
	lag = move_toward(lag, 0.0, CATCH_UP)
	_grown_height = move_toward(_grown_height, height, 8.0)
	position = Vector2(0.0, lag - height + _player.wading.sunk)
	scale = Vector2.ONE * (1.0 + jump_growth * _grown_height / _player.leap.jump_height)
	if falls:
		scale *= PitFall.size_at(_fallen())
		var from := _player.global_position
		position += PitFall.shift(from, _fallen(), BODY_MIDDLE, _player.vortex)


## A água que corta o corpo e o pelo que ela molhou.
func _show_water() -> void:
	var soak := _player.wading.soak()
	if _clip == &"land":
		soak.y *= SQUAT
	if soak == _soak:
		return
	_soak = soak
	_body.set_instance_shader_parameter(&"soak", soak)
	Footing.sink(_body, _player.wading.sunk)


## A lâmina faz parte dos quadros dele, e a cor dela segue a espada que ele tem.
func _show_blade() -> void:
	if _sword.grade != _blade:
		_blade = _sword.grade
		_body.set_instance_shader_parameter(&"blade", _blade)


## Quanto da queda num buraco já passou, de 0 a 1.
func _fallen() -> float:
	return PitFall.progress(_player.ticks_in_state(), _player.vortex)


func _flash() -> Color:
	if _player.is_dead():
		var gone := float(_player.ticks_in_state()) / SHEET.duration(&"faint")
		return Color(DEAD_FLASH, DEAD_FLASH.a * minf(gone, 1.0))
	if _player.state == Player.State.FALL:
		return PitFall.shade(PitFall.depth_under(_player), _fallen())
	if _player.is_knocked_back() and _player.ticks_in_state() < Hit.FLASH_TICKS:
		return Hit.HURT_FLASH
	return Hit.NO_FLASH


## O pouso de quem estava no ar e o resto da pancada de quem voltou a ter o controle.
func _settle() -> void:
	if _was_airborne and not _player.is_airborne():
		gesture(&"land")
	_was_airborne = _player.is_airborne()
	if _player.is_knocked_back():
		_thrown = _player.ticks_in_state() + 1
	elif _thrown > 0:
		gesture(&"hurt", _thrown)
		_thrown = 0


## Empurra quem anda contra um bloco, e quem insiste contra uma parede.
func _feel_ahead() -> void:
	var stuck := false
	var wanted := Input.get_vector("move_left", "move_right", "move_up", "move_down")
	if wanted.dot(_player.facing) < 0.5 or _player.state != Player.State.WALK:
		_push_until = 0
	else:
		for index: int in _player.get_slide_collision_count():
			var touch := _player.get_slide_collision(index)
			if touch.get_normal().dot(_player.facing) > -0.7:
				continue
			if touch.get_collider() is HeavyBlock:
				_push_until = Clock.tick + PUSH_HOLD
			elif touch.get_collider() is StaticBody2D:
				stuck = not _is_moving()
	_stuck = _stuck + 1 if stuck else 0
	if _stuck >= STUCK_TICKS:
		_push_until = Clock.tick + 1


func _is_moving() -> bool:
	var on_foot := _player.state == Player.State.RUN or _player.state == Player.State.WALK
	return on_foot and _player.velocity.length() > 2.0


## Escolhe a pose e mostra o quadro dela. Da que manda mais para a que manda menos, vale
## a primeira que tem o que mostrar. Sem nenhuma, ele está parado.
func _show_frame() -> void:
	# Com a espada travada, a versão suja de gosma.
	var goo := _sword.is_locked()
	_toward = _player.facing
	var busy := _pose_harm() or _pose_swing() or _pose_tool() or _pose_jump()
	if busy:
		_gesture_tick = NEVER
	busy = busy or _pose_gesture(goo) or _pose_push()
	if busy:
		_stride = 0.0
		_crouch = 0
		_walked_tick = NEVER
	busy = busy or _pose_walk()
	if busy or goo or Input.is_anything_pressed():
		_still_since = Clock.tick
	if not busy:
		_pose_rest(goo)
	_sword.drawn_back = _toward if _clip in CHARGING else Vector2.ZERO
	if _clip == &"leap":
		# Do impulso ao alto do pulo e à queda, pela velocidade.
		_show_sized(&"goo" if goo else &"clean", _player.leap.progress())
	elif _clip == &"swing" and _grown_height > 0.0:
		_show_sized(&"swing", (_elapsed + 0.5) / SHEET.duration(&"swing_down"))
	else:
		var clean := not goo or _clip == &"swing" or _clip == &"spin"
		var sheet := SHEET if clean else GOO_SHEET
		var index := sheet.frame(sheet.clip_for(_clip, _toward), _elapsed, _left)
		sheet.apply(_body, index, _toward.x < 0.0)
		_body.scale = Vector2.ONE
	# Ferramenta pedida sem carga: o Giorgino treme de lado por um instante.
	_body.offset += BlockArt.shake_offset(_player.belt.denied_tick)
	_sound_step(_clip == &"run" and _is_moving())


## No ar, o quadro sai do momento da pose, de 0 a 1, e do tamanho, que vem da altura. Ele já
## tem o tamanho certo, então o corpo desfaz a ampliação do nó.
func _show_sized(clip: StringName, moment: float) -> void:
	var index := LEAP_SHEET.sized_frame(LEAP_SHEET.clip_for(clip, _toward), moment, scale.x)
	LEAP_SHEET.apply(_body, index, _toward.x < 0.0)
	_body.scale = Vector2.ONE / scale


func _pose(clip: StringName, elapsed: int, left := SpriteSheet.ENDLESS) -> bool:
	_clip = clip
	_elapsed = elapsed
	_left = left
	return true


## Sem vida, ele desmaia e fica no chão. Arremessado, apanha, num buraco cai rodando com a
## cara de susto, e com ela fica dentro do gelo.
func _pose_harm() -> bool:
	var ticks := _player.ticks_in_state()
	if _player.is_dead():
		return _pose(&"faint" if ticks < SHEET.duration(&"faint") else &"fallen", ticks)
	if _player.is_knocked_back():
		return _pose(&"hurt", ticks)
	if _is_frozen():
		return _pose(&"hurt", TUMBLE_POSE)
	if _player.state == Player.State.FALL:
		_toward = TUMBLE[ticks / TUMBLE_TICKS % TUMBLE.size()]
		return _pose(&"hurt", TUMBLE_POSE)
	return false


## O golpe mantém a direção em que saiu, mesmo que a frente já tenha virado para o
## próximo. No giro do golpe carregado, há um quadro para cada ângulo da lâmina, sem
## espelho.
func _pose_swing() -> bool:
	if not _sword.is_out():
		return false
	if _sword.is_spinning():
		_toward = Vector2.DOWN
		var poses := SHEET.length(&"spin")
		return _pose(&"spin", posmod(roundi(-_sword.blade_angle() / TAU * poses), poses))
	_toward = _sword.direction
	return _pose(&"swing", _sword.swing_tick())


## Soprando, com a guia fora ou batendo as orelhas, que seguem a pressa das
## batidas (items/ears.gd).
func _pose_tool() -> bool:
	if HandFan.holds(_player):
		_fanned = _fanned + 1 if _clip == &"blow" else 0
		return _pose(&"blow", _fanned)
	var leash := Leash.of(_player)
	if leash:
		_toward = leash.direction
		return _pose(&"reach", Clock.tick)
	if _player.belt.is_flying():
		var whole := SHEET.duration(&"flap_down")
		var clip := &"flap_strong" if _player.belt.ears.are_spread() else &"flap"
		return _pose(clip, mini(int(_player.belt.ears.beat_progress() * whole), whole - 1))
	return false


func _pose_jump() -> bool:
	return _player.is_floating() and _pose(&"leap", 0)


## O gesto em curso, que acaba quando ele sai andando. A festa só existe limpa.
func _pose_gesture(goo: bool) -> bool:
	var elapsed := Clock.tick - _gesture_tick
	var left := SHEET.span(SHEET.clip_for(_gesture, _gesture_toward)) - elapsed
	if left <= 0 or (goo and _gesture == &"cheer"):
		return false
	if elapsed >= GESTURES[_gesture] and _is_moving():
		_gesture_tick = NEVER
		return false
	_toward = _gesture_toward
	return _pose(_gesture, elapsed, left)


## Com o botão do ataque apertado, a espada e a carga seguem à vista também contra a parede.
func _pose_push() -> bool:
	var pushing := Clock.tick < _push_until and not _sword.is_charging()
	return pushing and _pose(&"push", Clock.tick)


## Entre correr nas quatro patas e ficar em pé há uma passagem, a mesma na ida e na volta,
## e quem para de andar ainda freia o corpo. É só desenho: a velocidade já mudou no tick
## em que o botão mandou.
func _pose_walk() -> bool:
	var running := _player.state == Player.State.RUN
	var passage := SHEET.duration(&"rise_down")
	_crouch = clampi(_crouch + (1 if running else -1), 0, passage + 1)
	if _crouch > 0 and _crouch <= passage:
		_stride = 0.0
		_walked_tick = Clock.tick
		return _pose(&"rise", passage - _crouch)
	if not running and not _is_moving():
		_stride = 0.0
		var stopped := Clock.tick - _walked_tick - 1
		var brakes := stopped < SHEET.duration(&"halt_down") and not _sword.is_charging()
		return brakes and _pose(&"halt", stopped)
	var elapsed := int(_stride)
	_walked_tick = Clock.tick
	if running:
		_stride += 1.0
		return _pose(&"run", elapsed)
	_stride += 0.5 if _player.sprint.is_tired() else _player.walk_pace() / DRAWN_SPEED
	if not _sword.is_charging():
		return _pose(&"walk", elapsed)
	return _pose(&"stalk" if _sword.is_charged() else &"prowl", elapsed)


## Parado, ele respira, pisca e, limpo, tem as suas manias. Com o botão do ataque
## apertado, segura a espada recuada e se encolhe com a carga. Completa, ele treme.
func _pose_rest(goo: bool) -> void:
	if _sword.is_charging():
		var charged := _sword.ready_for()
		if charged < 0:
			_pose(&"brace", SHEET.duration(&"brace_down") + charged)
		else:
			_pose(&"brim", charged)
		return
	# As manias são de quem tem as patas à vista.
	if not goo and not _player.wading.is_in and _pose_habit(Clock.tick - _still_since):
		return
	_pose(&"idle", Clock.tick)
	if not goo and Clock.tick % BLINK_EVERY < BLINK_TICKS and _toward.y >= 0.0:
		_clip = &"blink"


## A mania de quem está parado há tantos ticks. Na maior parte do tempo ele só respira e
## pisca.
func _pose_habit(still: int) -> bool:
	for entry: Array in HABITS:
		var elapsed := still % HABITS_LAP - (entry[0] as int)
		if elapsed < 0:
			break
		if entry[1] == &"nag":
			if still < HABITS_LAP * NAG_LAPS and _pose_nag(elapsed):
				return true
		elif elapsed < SHEET.duration(SHEET.clip_for(entry[1], _toward)) * (entry[2] as int):
			return _pose(entry[1], elapsed)
	return false


## Encara quem joga, de cara fechada, bate a pata no chão e late duas vezes. De lado ou de
## costas, ele antes se vira para a câmera, e no fim desvira. Não reclama com inimigo na sala
## nem de quem está lendo uma placa.
func _pose_nag(elapsed: int) -> bool:
	var turning := SHEET.duration(SHEET.clip_for(&"face", _toward))
	var since := elapsed - turning
	var past := since - SHEET.duration(&"nag")
	if past >= turning or MessagePlate.is_reading() or _has_company():
		return false
	if since < 0 or past >= 0:
		var turned := elapsed if since < 0 else turning - 1 - past
		# Para a esquerda o desenho é espelhado, e a orelha em pé trocaria de lado com ele já
		# de frente. Troca no meio da virada, onde não se nota.
		if _toward.x < 0.0 and turned >= turning / 2:
			_toward = Vector2.DOWN
		return _pose(&"face", turned)
	if since in NAG_TAPS:
		Sfx.play(&"paw_tap")
	elif since in NAG_BARKS:
		Sfx.play(&"hero_bark")
	_toward = Vector2.DOWN
	return _pose(&"nag", since)


## Se há inimigo ou chefe vivo na sala.
func _has_company() -> bool:
	var chapter := Chapter.find(get_tree())
	if not chapter:
		return false
	var room := chapter.rooms.current
	return chapter.rooms.enemies_alive(room) > 0 or chapter.rooms.boss_alive(room) != null


## Só a corrida soa, um passo a cada volta do galope, no meio dela, quando as patas de trás
## pisam. Andar é silencioso (pedido de Marcelo em 2026-11-06).
func _sound_step(running: bool) -> void:
	var lap := SHEET.duration(&"run_down")
	if running and _elapsed % lap == lap / 2:
		Sfx.play(&"step")


func _is_frozen() -> bool:
	return _player.state == Player.State.FROZEN


## O gelo que se fecha em volta dele e, na hora em que ele se solta, os cacos.
func _show_ice() -> void:
	if _ice.visible and not _is_frozen():
		OneShot.spawn(_player, ICED, &"thaw", _player.global_position)
	_ice.visible = _is_frozen()
	if _ice.visible:
		ICED.apply(_ice, ICED.frame(&"freeze", _player.ticks_in_state()))


func _show_lock() -> void:
	_lock_bar.visible = _sword.lock_left() > 0.0
	if _lock_bar.visible:
		_lock_bar.queue_redraw()


## A barra acima da cabeça esvazia até a trava da espada acabar, e fica branca num
## aperto sem efeito.
func _draw_lock() -> void:
	var denied := Clock.tick - _sword.denied_tick < DENIED_TICKS
	Gauge.draw(_lock_bar, LOCK_WIDTH, _sword.lock_left(), DENIED_COLOR if denied else LOCK_COLOR)
