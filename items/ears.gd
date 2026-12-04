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
## Arte provisória, em formas simples.

## Cores das orelhas, do vento e do indicador, todas da paleta mestra.
const EAR_INK := Color("7c7b99")
const EAR_FILL := Color("2a2329")
const EAR_INNER := Color("e49aa4")
const WIND_COLOR := Color("c6efff")
const DOT_EMPTY := Color("262335")
const DOT_FILL := Color("6cc3f2")
const DOT_READY := Color("fff1a8")
const DOT_MISS := Color("d83a3a")
## Ticks em que o ponto fica vermelho depois de um erro de ritmo, e claro
## depois de uma batida na janela.
const MISS_TICKS := 24
const HIT_TICKS := 5
## Onde cada orelha se prende à cabeça, a partir dos pés, com o desenho em pé.
const EAR_ROOT := Vector2(7.0, -33.0)
## Centro do indicador de ritmo, acima da cabeça.
const DOT_CENTER := Vector2(0.0, -54.0)
const DOT_RADIUS := 3.5
## Contorno de uma orelha que aponta para +x, a partir da raiz.
const EAR_SHAPE: Array[Vector2] = [
	Vector2(0.0, -3.0),
	Vector2(8.0, -4.0),
	Vector2(14.0, -1.0),
	Vector2(9.0, 3.0),
	Vector2(0.0, 3.0)
]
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
			draw_circle(DOT_CENTER, DOT_RADIUS + 1.0, EAR_INK)
			draw_circle(DOT_CENTER, DOT_RADIUS, DOT_MISS)
		return
	var since := Clock.tick - _last_flap_tick
	var angle: float
	if since < STROKE_TICKS:
		angle = lerpf(EAR_UP, EAR_DOWN, float(since) / STROKE_TICKS)
	else:
		var rise := float(since - STROKE_TICKS) / maxf(1.0, beat_ticks - STROKE_TICKS)
		angle = lerpf(EAR_DOWN, EAR_UP, clampf(rise, 0.0, 1.0))
	for side: float in [-1.0, 1.0]:
		_draw_ear(Vector2(EAR_ROOT.x * side, EAR_ROOT.y), side, angle)
		if since < STROKE_TICKS + 4:
			# Vento da batida, logo abaixo da ponta da orelha.
			var tip := Vector2(EAR_ROOT.x * side + 10.0 * side, EAR_ROOT.y + 8.0)
			draw_line(tip, tip + Vector2(4.0 * side, 3.0), WIND_COLOR, 1.0)
			draw_line(
				tip + Vector2(-3.0 * side, 4.0), tip + Vector2(1.0 * side, 7.0), WIND_COLOR, 1.0
			)
	_draw_rhythm_dot(since)


## Uma orelha, espelhada para a esquerda com side negativo.
func _draw_ear(root: Vector2, side: float, angle: float) -> void:
	var outline := PackedVector2Array()
	var inner := PackedVector2Array()
	for point: Vector2 in EAR_SHAPE:
		var turned := point.rotated(angle)
		outline.append(root + Vector2(turned.x * side, turned.y))
		var small := (point * Vector2(0.7, 0.4) + Vector2(2.0, 0.0)).rotated(angle)
		inner.append(root + Vector2(small.x * side, small.y))
	var closed := outline.duplicate()
	closed.append(outline[0])
	draw_colored_polygon(outline, EAR_FILL)
	draw_colored_polygon(inner, EAR_INNER)
	draw_polyline(closed, EAR_INK, 1.0)


## O ponto acima da cabeça: um aro que enche até o começo da janela e acende
## dentro dela.
func _draw_rhythm_dot(since: int) -> void:
	draw_circle(DOT_CENTER, DOT_RADIUS + 1.0, EAR_INK)
	draw_circle(DOT_CENTER, DOT_RADIUS, DOT_EMPTY)
	if since < HIT_TICKS and _last_flap_tick > 0:
		# Logo depois de uma batida, o ponto pisca claro e maior.
		draw_circle(DOT_CENTER, DOT_RADIUS + 1.0, WIND_COLOR)
		return
	if in_window():
		draw_circle(DOT_CENTER, DOT_RADIUS, DOT_READY)
		return
	var fill := clampf(float(since) / _window_start(), 0.0, 1.0)
	if fill > 0.0:
		draw_circle(DOT_CENTER, DOT_RADIUS * fill, DOT_FILL)
