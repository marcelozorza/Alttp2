class_name Ears
extends Node2D
## Orelhas de voo, a levitação por ritmo (pedido de Marcelo em 2026-12-04):
## "uma levitação para passar por cima de buracos, mas que exigisse apertar o
## botão no ritmo para não cair".
##
## A primeira batida, com os pés no chão, ergue o Giorgino uns pixels e o faz
## flutuar (soma 1 em Player.floating_sources). Cada batida seguinte tem de
## cair beat_ticks depois da anterior, dentro de uma janela de window_ticks
## centrada ali: com 30 e 8, entre 26 e 34 ticks. Batida cedo demais, ou
## nenhuma até o fim da janela, encerra o voo, e ele desce. Sobre um buraco,
## cai (world/hole_field.gd). O voo não tem limite de tempo.
##
## Voando, ele anda a speed_factor da velocidade, não usa a espada nem outro
## item (player.gd, _is_flying) e passa por cima de buraco, fogo no chão, gelo
## e placas de pressão, que só olham Player.is_floating.
##
## Fica dentro do Visual do personagem, criado na primeira batida. Como filho,
## roda depois do personagem em cada tick e ergue o desenho que ele acabou de
## posicionar. Desenha por cima da sprite as orelhas batendo e o indicador de
## ritmo: um ponto acima da cabeça que enche até a janela e acende nela. A
## sombra que pulsa a cada batida fica num nó irmão, atrás do personagem.
## Arte de tools/art/gba_mecanismos.py: quatro quadros da orelha direita, do
## alto para baixo (a esquerda é o espelho), o risco de vento e o ponto em
## cada estado.

## Quadros da orelha direita, do alto (EAR_UP) para baixo (EAR_DOWN).
const EAR_FRAMES: Array[Texture2D] = [
	preload("res://art/ears_flap_0.svg"),
	preload("res://art/ears_flap_1.svg"),
	preload("res://art/ears_flap_2.svg"),
	preload("res://art/ears_flap_3.svg"),
]
## Onde a raiz da orelha fica no quadro.
const EAR_FRAME_ROOT := Vector2(4.0, 10.0)
const WIND_TEXTURE := preload("res://art/ears_wind.svg")
## Onde a ponta do risco de vento fica no quadro dele.
const WIND_FRAME_TIP := Vector2(3.0, 0.0)
## O ponto do ritmo: vazio, enchendo em três níveis, na janela, no erro e
## no lampejo logo depois da batida.
const DOT_EMPTY := preload("res://art/ears_dot_empty.svg")
const DOT_FILLS: Array[Texture2D] = [
	preload("res://art/ears_dot_fill_1.svg"),
	preload("res://art/ears_dot_fill_2.svg"),
	preload("res://art/ears_dot_fill_3.svg"),
]
const DOT_READY := preload("res://art/ears_dot_ready.svg")
const DOT_MISS := preload("res://art/ears_dot_miss.svg")
const DOT_FLASH := preload("res://art/ears_dot_flash.svg")
## Ticks em que o ponto fica vermelho depois de um erro de ritmo, e claro
## depois de uma batida na janela.
const MISS_TICKS := 24
const HIT_TICKS := 5
## Onde cada orelha se prende à cabeça, a partir dos pés, com o desenho em pé.
const EAR_ROOT := Vector2(7.0, -33.0)
## Centro do indicador de ritmo, acima da cabeça.
const DOT_CENTER := Vector2(0.0, -54.0)
## Giro da orelha no alto e no fim da batida, em radianos.
const EAR_UP := -0.9
const EAR_DOWN := 0.8
## Ticks da descida da orelha a cada batida. No resto do ritmo ela sobe.
const STROKE_TICKS := 6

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
## Tick do último erro de ritmo, para o ponto vermelho, e se o toque da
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
	_lift = move_toward(_lift, lift_height if flying else 0.0, 1.0)
	# O personagem acabou de posicionar o desenho neste tick: sobe por cima.
	get_parent().position.y -= _lift
	queue_redraw()
	if _pulse:
		_pulse.queue_redraw()


func _exit_tree() -> void:
	if flying:
		flying = false
		player.floating_sources -= 1
	if _pulse:
		_pulse.queue_free()


## Erro de ritmo, cedo demais ou tarde demais: som de erro, ponto vermelho
## e o voo acaba.
func _miss() -> void:
	_miss_tick = Clock.tick
	Sfx.play(&"ears_miss")
	_land()


## Fim do voo: ele desce. Sobre um buraco, o buraco o derruba.
func _land() -> void:
	flying = false
	player.floating_sources -= 1
	if not player.is_dead():
		Sfx.play(&"land")


func _window_start() -> int:
	return beat_ticks - window_ticks / 2


func _window_end() -> int:
	return beat_ticks + window_ticks / 2


func _draw() -> void:
	if not flying:
		if Clock.tick - _miss_tick < MISS_TICKS and not player.is_dead():
			# O erro: o ponto vermelho fica um instante sobre a cabeça.
			_draw_dot(DOT_MISS)
		return
	var since := Clock.tick - _last_flap_tick
	var angle: float
	if since < STROKE_TICKS:
		angle = lerpf(EAR_UP, EAR_DOWN, float(since) / STROKE_TICKS)
	else:
		var rise := float(since - STROKE_TICKS) / maxf(1.0, beat_ticks - STROKE_TICKS)
		angle = lerpf(EAR_DOWN, EAR_UP, clampf(rise, 0.0, 1.0))
	var last := EAR_FRAMES.size() - 1
	var index := clampi(roundi((angle - EAR_UP) / (EAR_DOWN - EAR_UP) * last), 0, last)
	for side: float in [-1.0, 1.0]:
		# A esquerda é o espelho da direita, em volta da raiz.
		draw_set_transform(Vector2(EAR_ROOT.x * side, EAR_ROOT.y), 0.0, Vector2(side, 1.0))
		draw_texture(EAR_FRAMES[index], -EAR_FRAME_ROOT)
		if since < STROKE_TICKS + 4:
			# Vento da batida, logo abaixo da ponta da orelha.
			draw_texture(WIND_TEXTURE, Vector2(10.0, 8.0) - WIND_FRAME_TIP)
	draw_set_transform(Vector2.ZERO)
	_draw_rhythm_dot(since)


## Um quadro do ponto, centrado acima da cabeça.
func _draw_dot(texture: Texture2D) -> void:
	draw_texture(texture, DOT_CENTER - texture.get_size() / 2.0)


## O ponto acima da cabeça: um aro que enche até o começo da janela e acende
## dentro dela.
func _draw_rhythm_dot(since: int) -> void:
	if since < HIT_TICKS and _last_flap_tick > 0:
		# Logo depois de uma batida, o ponto pisca claro.
		_draw_dot(DOT_FLASH)
		return
	if in_window():
		_draw_dot(DOT_READY)
		return
	var fill := clampf(float(since) / _window_start(), 0.0, 1.0)
	var level := ceili(fill * DOT_FILLS.size())
	_draw_dot(DOT_FILLS[level - 1] if level > 0 else DOT_EMPTY)
