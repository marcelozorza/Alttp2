class_name PlayerArt
extends Node2D
## O desenho do Giorgino, o nó que sobe e cresce no pulo enquanto a sombra e a
## colisão ficam no chão. Escolhe o quadro pela postura, pela frente e pela
## ferramenta em uso, e mostra o golpe recebido, o golpe carregado, a trava da
## espada e o cansaço. Só lê o estado do personagem (player/player.gd), que
## chama refresh no fim de cada passo da física.

## Clarão sobre o desenho sem vida (world/lighting/body.gdshader). A corrida não tem
## tom: o desenho inclinado e os passos rápidos bastam (pedido de Marcelo em
## 2026-11-08).
const DEAD_FLASH := Color(0.16, 0.12, 0.28, 0.4)
## Tom e ritmo do pisca do golpe carregado.
const CHARGED_FLASH := Color(1.0, 0.95, 0.7, 0.7)
const CHARGED_BLINK_TICKS := 8
const SHEET := preload("res://art/giorgino.res")
## Sujo da gosma da granada do ugly, enquanto a espada está travada (pedido de
## Marcelo em 2026-11-08: a gosma tem que ser desenho).
const GOO_SHEET := preload("res://art/giorgino_goo.res")
## Gotas de suor do cansaço.
const SWEAT := preload("res://art/sweat.res")
## Parado, ele pisca por alguns ticks de tempos em tempos.
const BLINK_EVERY := 190
const BLINK_TICKS := 7
## Manias de quem espera, na ordem em que vêm, e quantas vezes cada uma se
## repete. Uma a cada tantos ticks parado, e qualquer botão o traz de volta.
const HABITS: Array[Array] = [
	[&"look", 1], [&"scratch", 5], [&"sniff", 1], [&"stretch", 1], [&"shake", 4]
]
const HABIT_EVERY := 330
## Ticks entre os sons de passo da corrida.
const RUN_STEP_TICKS := 9
## Cor da espada travada. A granada do ugly usa a mesma cor.
const LOCK_COLOR := Color(0.95, 0.35, 0.85, 1.0)
## Cor da barra da trava ao apertar o ataque com a espada travada, e por
## quantos ticks.
const DENIED_COLOR := Color(1.0, 1.0, 1.0, 1.0)
const DENIED_TICKS := 6
## Quanto o desenho alcança a posição real por tick depois de cruzar um degrau.
const CATCH_UP := 3.0
## Meio do corpo, que fica no lugar enquanto ele encolhe caindo num buraco, e os
## lados para onde ele vira na queda, um a cada tantos ticks.
const BODY_MIDDLE := -24.0
const TUMBLE: Array[Vector2] = [Vector2.DOWN, Vector2.RIGHT, Vector2.UP, Vector2.LEFT]
const TUMBLE_TICKS := 3
## A sola das patas, a partir da origem dele.
const SOLE := 8.0

## Quanto ele cresce no alto do pulo comum, por estar mais perto da câmera. O
## pulo da mola forte cresce na mesma proporção, logo mais.
@export_range(0.0, 1.0, 0.05) var jump_growth := 0.25

## Quanto o desenho ainda está fora da posição real, em pixels, depois de
## cruzar um degrau.
var lag := 0.0

## Altura que o tamanho do desenho acompanha, com um pequeno atraso.
var _grown_height := 0.0
## Passo mostrado no último tick, para o som de cada passo tocar uma vez.
var _last_step := 0
## Desde que tick ele está parado e sem botão apertado.
var _still_since := 0

@onready var _player: Player = get_parent()
@onready var _body: Sprite2D = $Art
@onready var _sword: Sword = $Sword
@onready var _sweat: Sprite2D = $Sweat
@onready var _lock_bar: ColorRect = $SwordLock
@onready var _lock_width: float = _lock_bar.size.x


func _ready() -> void:
	Footing.plant(_body, _player, SOLE)


func refresh() -> void:
	_place()
	_show_frame()
	_body.set_instance_shader_parameter(&"flash", _flash())
	_show_lock()
	_sweat.visible = _player.sprint.is_tired() and not _player.is_dead()
	if _sweat.visible:
		SWEAT.apply(_sweat, SWEAT.frame(&"drip", Clock.tick))


## No ar, o corpo sobe e cresce. O crescimento é por pixel de altura, então o
## pulo da mola forte cresce mais. Caindo num buraco, ele encolhe até sumir.
func _place() -> void:
	var height := _player.get_height()
	lag = move_toward(lag, 0.0, CATCH_UP)
	_grown_height = move_toward(_grown_height, height, 8.0)
	position = Vector2(0.0, lag - height)
	scale = Vector2.ONE * (1.0 + jump_growth * _grown_height / _player.leap.jump_height)
	if _player.state == Player.State.FALL:
		scale *= PitFall.size_at(_fallen())
		position += PitFall.shift(_player.global_position, _fallen(), BODY_MIDDLE)


## Quanto da queda num buraco já passou, de 0 a 1.
func _fallen() -> float:
	return float(_player.ticks_in_state()) / Player.FALL_TICKS


func _flash() -> Color:
	if _player.is_dead():
		return DEAD_FLASH
	if _player.state == Player.State.FALL:
		return PitFall.shade(PitFall.depth_under(_player), _fallen())
	if _player.is_knocked_back() and _player.ticks_in_state() < Hit.FLASH_TICKS:
		return Hit.HURT_FLASH
	if _sword.is_charged() and Clock.tick % CHARGED_BLINK_TICKS < CHARGED_BLINK_TICKS / 2:
		return CHARGED_FLASH
	return Hit.NO_FLASH


## Sequência da ferramenta em uso, ou vazia: planando, soprando, com a guia
## fora ou batendo as orelhas.
func _tool_clip() -> StringName:
	if Fusion.is_gliding(_player):
		return &"glide"
	if Fusion.holds(_player) or HandFan.holds(_player):
		return &"blow"
	if Leash.is_out(_player):
		return &"reach"
	if _player.belt.is_flying():
		return &"flap"
	return &""


## Escolhe o quadro pela postura e pela frente: sem vida, deitado, no golpe, o
## braço estendido com a espada, com uma ferramenta, a pose dela, e no resto,
## no ar, correndo, andando ou parado.
func _show_frame() -> void:
	var running := _player.state == Player.State.RUN
	var moving := running or _player.state == Player.State.WALK
	moving = moving and _player.velocity.length() > 2.0
	# Com a espada travada, a versão suja de gosma.
	var sheet := GOO_SHEET if _sword.is_locked() else SHEET
	var toward := _player.facing
	var clip := &"idle"
	var elapsed := Clock.tick
	var tool_clip := _tool_clip()
	if _player.is_dead():
		clip = &"fallen"
	elif _player.is_knocked_back():
		clip = &"hurt"
	elif _player.state == Player.State.FALL:
		# Cai rodando, com a cara de susto.
		clip = &"hurt"
		toward = TUMBLE[_player.ticks_in_state() / TUMBLE_TICKS % TUMBLE.size()]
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
			var beat := _player.belt.ears.beat_progress() * sheet.duration(&"flap_down")
			elapsed = mini(int(beat), sheet.duration(&"flap_down") - 1)
	elif _player.is_floating():
		clip = &"jump"
	elif running:
		clip = &"run"
	elif moving:
		clip = &"walk"
		if _player.sprint.is_tired():
			elapsed /= 2
	if clip != &"idle" or sheet != SHEET or Input.is_anything_pressed():
		_still_since = Clock.tick
	if clip == &"idle" and sheet == SHEET:
		var still := Clock.tick - _still_since
		var habit := _habit(still, toward)
		if not habit.is_empty():
			clip = habit
			elapsed = still % HABIT_EVERY
		elif Clock.tick % BLINK_EVERY < BLINK_TICKS and toward.y >= 0.0:
			clip = &"blink"
	sheet.apply(_body, sheet.frame(sheet.clip_for(clip, toward), elapsed), toward.x < 0.0)
	# Ferramenta pedida sem carga: o Giorgino treme de lado por um instante.
	_body.offset += BlockArt.shake_offset(_player.belt.denied_tick)
	_sound_step(running and moving and not _player.is_airborne())


## A mania de quem está parado há tantos ticks, ou vazia: na maior parte do
## tempo ele só respira e pisca.
func _habit(still: int, toward: Vector2) -> StringName:
	var turn := still / HABIT_EVERY - 1
	if turn < 0:
		return &""
	var entry := HABITS[turn % HABITS.size()]
	var ticks := SHEET.duration(SHEET.clip_for(entry[0], toward)) * (entry[1] as int)
	return entry[0] if still % HABIT_EVERY < ticks else &""


## Só a corrida soa, um passo a cada troca de pata. Andar é silencioso (pedido
## de Marcelo em 2026-11-06).
func _sound_step(running: bool) -> void:
	var step := Clock.tick / RUN_STEP_TICKS % 2
	if running and step == 1 and _last_step == 0:
		Sfx.play(&"step")
	_last_step = step


## A barra acima da cabeça encolhe até a trava da espada acabar, e fica branca
## num aperto sem efeito.
func _show_lock() -> void:
	var left := _sword.lock_left()
	_lock_bar.visible = left > 0.0
	if not _lock_bar.visible:
		return
	_lock_bar.size.x = _lock_width * left
	_lock_bar.position.x = -_lock_bar.size.x / 2.0
	var denied := Clock.tick - _sword.denied_tick < DENIED_TICKS
	_lock_bar.color = DENIED_COLOR if denied else LOCK_COLOR
