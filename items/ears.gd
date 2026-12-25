class_name Ears
extends Node2D
## Orelhas de voo, a levitação por ritmo (pedido de Marcelo em 2026-12-04):
## "uma levitação para passar por cima de buracos, mas que exigisse apertar o
## botão no ritmo para não cair".
##
## A primeira batida, com os pés no chão, ergue o Giorgino uns pixels e o faz
## flutuar (soma 1 em Player.floating_sources). Cada batida seguinte tem de
## cair beat_ticks depois da anterior, dentro de uma janela de window_ticks
## centrada ali: com 30 e 12, entre 24 e 36 ticks. Batida cedo demais, ou
## nenhuma até o fim da janela, encerra o voo, e ele desce. Sobre um buraco,
## cai (world/hole_field.gd). O voo não tem limite de tempo.
##
## Voando, ele anda a speed_factor da velocidade, não usa a espada nem outro
## item (Toolbelt.is_flying) e passa por cima de buraco, fogo no chão, gelo e
## placas de pressão, que só olham Player.is_floating.
##
## Fica dentro do Visual do personagem, criado na primeira batida. Como filho,
## roda depois do personagem em cada tick e ergue o desenho que ele acabou de
## posicionar. O próprio desenho do Giorgino bate as orelhas (sequência flap,
## no passo de since_flap). Aqui fica o marcador de ritmo: a medalha da coleira,
## acima da cabeça, que se enche de luz de baixo para cima. Ela brilha enquanto a
## batida vale, e a luz chega ao alto no tempo exato, o meio da janela, para quem
## segue a subida dela não bater cedo demais. A sombra que pulsa a cada batida
## fica num nó irmão, atrás do personagem.

const MEDAL := preload("res://art/flight_medal.res")
const POOF := preload("res://art/poof.res")
## Ticks em que a medalha fica vermelha depois de um erro de ritmo, e clara
## depois de uma batida na janela.
const MISS_TICKS := 24
const HIT_TICKS := 5
## Centro da medalha, 6 pixels de arte acima da orelha mais alta do voo.
const MEDAL_CENTER := Vector2(0.0, -86.0 * ArtTexture.PIXEL)

## Ticks entre uma batida e a seguinte.
@export_range(10, 120, 1) var beat_ticks := 30
## Largura da janela em volta de beat_ticks, em ticks.
@export_range(2, 40, 1) var window_ticks := 12
## Quanto o desenho sobe voando, em pixels. Não cresce como no pulo.
@export_range(0.0, 24.0, 0.5) var lift_height := 6.0
## Velocidade de andar e correr voando, como fração da normal.
@export_range(0.1, 1.0, 0.05) var speed_factor := 0.8

var player: Player
var flying := false

var _last_flap_tick := 0
## Tick do último erro de ritmo, para a medalha vermelha, e se o toque da
## janela já soou nesta batida.
var _miss_tick := -1000
var _cue_played := false
var _lift := 0.0
var _pulse: EarsPulse


## Sombra extra sob o personagem, que cresce a cada batida e encolhe até a
## seguinte. Fica atrás do desenho, como a sombra comum.
class EarsPulse:
	extends Node2D

	var ears: Ears

	func _draw() -> void:
		if not ears.flying:
			return
		var beat := ears.beat_progress()
		GroundShadow.draw(self, Player.SHADOW_CENTER, Player.SHADOW_WIDTH * (1.25 - 0.35 * beat))


func _ready() -> void:
	_pulse = EarsPulse.new()
	_pulse.ears = self
	_pulse.show_behind_parent = true
	player.add_child.call_deferred(_pulse)


## Uma batida, a cada aperto do botão. No chão, começa o voo. Voando, mantém
## o voo se cair na janela, e o encerra se vier cedo demais.
func flap() -> void:
	var now := Clock.tick
	if not flying:
		if player.is_airborne() or player.is_dead():
			return
		flying = true
		player.floating_sources += 1
	elif now - _last_flap_tick < _window_start():
		_miss()
		return
	_last_flap_tick = now
	_cue_played = false
	Sfx.play(&"ears_flap")
	OneShot.spawn(player, POOF, &"puff", player.global_position, false)


## Ticks desde a última batida.
func since_flap() -> int:
	return Clock.tick - _last_flap_tick


## Fração do ritmo desde a última batida, de 0 a 1 no começo da janela.
func beat_progress() -> float:
	return clampf(float(Clock.tick - _last_flap_tick) / _window_start(), 0.0, 1.0)


## Verdadeiro dentro da janela da próxima batida.
func in_window() -> bool:
	var since := Clock.tick - _last_flap_tick
	return flying and since >= _window_start() and since <= _window_end()


func _physics_process(_delta: float) -> void:
	if flying:
		if player.is_knocked_back():
			# Arremessado, sem controle: o ritmo espera junto.
			_last_flap_tick += 1
		if player.is_dead():
			_land()
		elif Clock.tick - _last_flap_tick > _window_end():
			_miss()
		elif not _cue_played and in_window():
			_cue_played = true
			Sfx.play(&"ears_ready")
	var was_up := _lift > 0.0
	_lift = move_toward(_lift, lift_height if flying else 0.0, 1.0)
	if was_up and _lift <= 0.0:
		player.leap.touch_down()
	# O personagem acabou de posicionar o desenho neste tick: sobe por cima.
	get_parent().position.y -= _lift
	# No chão e sem erro recente, não há marcador nem sombra a desenhar.
	if flying or _lift > 0.0 or Clock.tick - _miss_tick <= MISS_TICKS:
		queue_redraw()
		_pulse.queue_redraw()


func _exit_tree() -> void:
	if flying:
		flying = false
		player.floating_sources -= 1
	if _pulse:
		_pulse.queue_free()


## Erro de ritmo, cedo demais ou tarde demais: som de erro, medalha vermelha
## e o voo acaba.
func _miss() -> void:
	_miss_tick = Clock.tick
	Sfx.play(&"ears_miss")
	_land()


## Fim do voo: ele desce, e o som do pouso espera as patas encostarem. Sobre um buraco, o buraco
## o derruba.
func _land() -> void:
	flying = false
	player.floating_sources -= 1


func _window_start() -> int:
	return beat_ticks - window_ticks / 2


func _window_end() -> int:
	return beat_ticks + window_ticks / 2


## A medalha acima da cabeça: enche até o começo da janela, brilha dentro dela, pisca
## depois de uma batida certa e fica vermelha no erro.
func _draw() -> void:
	var clip := &"fill"
	var elapsed := int(beat_progress() * MEDAL.duration(&"fill"))
	if not flying:
		elapsed = Clock.tick - _miss_tick
		if elapsed >= MISS_TICKS or player.is_dead():
			return
		clip = &"miss"
	elif since_flap() < HIT_TICKS:
		clip = &"flash"
		elapsed = since_flap()
	elif in_window():
		clip = &"ready"
		elapsed = (since_flap() - _window_start()) * MEDAL.duration(&"ready") / (window_ticks + 1)
	MEDAL.draw(self, MEDAL.frame(clip, elapsed), MEDAL_CENTER)
