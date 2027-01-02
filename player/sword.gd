class_name Sword
extends Node2D
## Espada de varredura (pedido de Marcelo em 2026-12-04, no lugar da estocada).
##
## Cada aperto do botão de ataque começa uma varredura: a lâmina gira à frente
## do Giorgino, de 70 graus do lado da pata da espada (a direita dele), pela
## frente, até 70 graus do outro lado, um arco de 140 graus, como o golpe do
## Link no ALttP. Nunca passa por trás. A cada tick de física a lâmina avança
## um passo, e a área de dano daquele tick é o setor que ela varreu desde o
## tick anterior, então nada escapa entre dois passos. Cada varredura acerta
## cada alvo uma vez, causa dano em quem tem take_hit e empurra corpos com
## massa. Um novo aperto recomeça a varredura, como a estocada recomeçava.
##
## O golpe carregado (charged_attack) é um giro inteiro, de 360 graus, mais
## forte e um pouco mais lento, que começa do mesmo lado e acerta em volta. Sai
## ao soltar o botão de ataque depois de charge_time segundos apertado.
##
## A espada pode ficar travada por um tempo, como faz a granada do ugly. Uma
## barra magenta acima da cabeça mostra quanto falta, e as ferramentas seguem
## funcionando.
##
## O dano é calculado no plano do chão, a partir do centro do corpo de quem
## empunha. Assim o golpe não muda durante o pulo, quando o desenho da lâmina
## sobe junto com o corpo.
##
## A espada faz parte dos quadros de golpe do Giorgino. Este nó desenha só o
## rastro do corte, que nasce na lâmina e tem o tamanho exato do alcance, e a
## carga que cresce na ponta dela enquanto o botão segue apertado. As contas da
## lâmina e do rastro são as mesmas (tools/pixel/models/giorgino.py).

## Rastro do corte e brilho da carga, com o eixo da varredura na origem.
const SLASH := preload("res://art/slash.res")
const SPARK := preload("res://art/hit_spark.res")

## Centro do corpo desenhado, a partir da origem nos pés. É o eixo da
## varredura no chão.
const BODY_CENTER := Vector2(0.0, -8.0)
## O ponto em que o corpo pisa, abaixo da origem. No pulo ele cresce a partir dali, e este
## nó, a partir da origem: o rastro sobe a diferença, para não se soltar da lâmina.
const STANDS := 6.0
## Raio do corpo: a lâmina alcança reach pixels além dele. É a média da meia
## largura (12) e da meia altura (16) do corpo, de onde a estocada saía.
const BODY_RADIUS := 14.0
## Tick de um golpe que nunca aconteceu.
const NEVER := -1000
## Vezes o dano da espada comum em cada grau: ela, a x2 e a x3. O selo diz x2 e x3, como o das
## outras melhorias, e Marcelo aprovou o dano menor que o número (2026-12-27).
const POWER: Array[float] = [1.0, 1.5, 2.0]
## Onde fica o estalo, do eixo (0) ao meio do corpo atingido (1).
const CONTACT := 0.8
## Comprimento da lâmina para fora do corpo, em pixels. Era 24 na estocada, e
## a lâmina nova tem uma vez e meia esse tamanho (pedido de Marcelo).
@export_range(8.0, 80.0, 1.0) var reach := 36.0
## Largura da área de dano na ponta, em pixels. Abre o setor de cada tick um
## pouco para os lados, para perdoar pequenos desalinhamentos.
@export_range(4.0, 48.0, 1.0) var hit_width := 16.0
## Dano por golpe.
@export_range(1, 10, 1) var damage := 1
## Empurrão no alvo, em pixels por segundo para massa 1. Alvos mais pesados
## são empurrados menos.
@export_range(0.0, 1200.0, 10.0) var impulse := 200.0
## Graus da varredura para cada lado da frente (70: de 70 a 290 graus, com a
## frente em 0).
@export_range(10.0, 90.0, 1.0) var sweep_degrees := 70.0
## Ticks de física da varredura, do primeiro ao último ângulo. São
## sweep_ticks + 1 posições da lâmina, uma por tick, e o dano vale em todas.
@export_range(1, 30, 1) var sweep_ticks := 6
## Ticks em que a lâmina fica parada no fim da varredura, à vista, sem dano.
@export_range(0, 30, 1) var hold_ticks := 3

## Segundos com o botão apertado até o golpe carregar (pedido de Marcelo em
## 2026-12-03). Carregado, a lâmina acende. Zero desliga. Era 1 s, e Marcelo
## achou que não combinava com a velocidade dos ataques (2026-12-04).
@export_range(0.0, 3.0, 0.05) var charge_time := 0.5
## Segundos parado depois do giro do golpe carregado, além dos do próprio
## giro. É o que o deixa mais lento que o golpe comum.
@export_range(0.0, 0.5, 0.01) var charged_recover_time := 0.1
## Golpe carregado (pedido de Marcelo em 2026-12-03): vezes o dano do golpe
## comum. Como a vida dos inimigos é inteira, a fração que sobra de um golpe
## passa para o próximo: sem a espada forte, os carregados valem 2, 3, 2, 3.
@export_range(1.0, 5.0, 0.1) var charged_multiplier := 2.5
## Ticks do giro do golpe carregado. Com 16, a lâmina passa por cada um dos
## 16 quadros desenhados, um por tick.
@export_range(4, 60, 1) var charged_ticks := 16

## Frente do último golpe. O golpe comum empurra para ela.
var direction := Vector2.DOWN
## O grau da espada, de 1 a 3 (Item.sword_grade), que decide o dano (POWER) e o desenho dela. A
## vida dos inimigos é inteira, então com a x2 um golpe sim, um não, vale 1 a mais: a
## cada dois golpes saem 3 de dano no lugar de 2.
var grade := 1:
	set(value):
		grade = value
		(material as ShaderMaterial).set_shader_parameter(&"grade", grade)
## Tick do último ataque pedido com a espada travada.
var denied_tick := NEVER
## Para que lado ele segura a espada recuada, ou zero. É onde a carga aparece, e
## quem diz é o desenho do corpo (player/player_art.gd).
var drawn_back := Vector2.ZERO

var _attack_tick := NEVER
## Tick do golpe cujo botão segue apertado desde então, ou NEVER.
var _hold_tick := NEVER
var _lock_until_tick := 0
var _lock_ticks := 1
## Fração de dano que sobrou dos golpes anteriores (ver _next_strike).
var _damage_debt := 0.0
var _strike_damage := 1
## Ângulo inicial da lâmina, em radianos na tela (sentido do relógio), e o
## giro total da varredura, negativo: do lado direito dele para o esquerdo.
var _start_angle := 0.0
var _turn := 0.0
var _ticks := 6
var _charged := false
## Há rastro ou carga na tela.
var _light_shown := false
## Último tick em que a área de dano foi testada, para não testar duas vezes.
var _swept_tick := NEVER
var _already_hit: Array[Object] = []
var _sector := ConvexPolygonShape2D.new()

@onready var _wielder := owner as CollisionObject2D


## Golpe comum: a varredura de 140 graus à frente, do lado da pata da espada
## para o outro. Olhando para a direita, a varredura desce, de cima para
## baixo, como os quadros de golpe de lado, que o jogo espelha para a
## esquerda (onde a conta de sempre já desce).
func attack(toward: Vector2) -> void:
	var side := deg_to_rad(sweep_degrees)
	if toward.x > 0.0:
		_begin(toward, -side, 2.0 * side, sweep_ticks)
	else:
		_begin(toward, side, -2.0 * side, sweep_ticks)
	_charged = false
	_hold_tick = Clock.tick
	_next_strike(1.0)
	_apply_hits()


## Golpe carregado: um giro inteiro, começando do lado da pata da espada.
## Acerta tudo em volta, cada alvo uma vez, e o empurra para longe do
## Giorgino.
func charged_attack(toward: Vector2) -> void:
	_begin(toward, PI / 2.0, -TAU, charged_ticks)
	_charged = true
	_next_strike(charged_multiplier)
	_apply_hits()


## Segundos parado no golpe carregado: o giro e o que vem depois dele.
func charged_time() -> float:
	return charged_ticks / float(Engine.physics_ticks_per_second) + charged_recover_time


## A carga conta enquanto o botão segue apertado desde o golpe comum. firm diz
## se quem empunha está andando no chão: correr, pular, perder o controle ou a
## trava da espada desfazem a carga. Devolve verdadeiro no tick em que o botão é
## solto com a carga completa. Chamada uma vez por tick.
func update_charge(firm: bool) -> bool:
	if _hold_tick == NEVER:
		return false
	if not firm or charge_time <= 0.0 or is_locked():
		_hold_tick = NEVER
		return false
	if Input.is_action_pressed("attack"):
		return false
	var charged := is_charged()
	_hold_tick = NEVER
	return charged


## Verdadeiro com o botão de ataque apertado há mais de charge_time.
func is_charged() -> bool:
	return _hold_tick != NEVER and ready_for() >= 0


## Verdadeiro enquanto ele segura o botão depois da varredura, com ou sem a carga
## completa.
func is_charging() -> bool:
	return _hold_tick != NEVER and not is_out()


## Ticks desde que a carga ficou completa, negativos antes disso.
func ready_for() -> int:
	return Clock.tick - _hold_tick - GameMath.ticks(charge_time) - 1


## Trava a espada por alguns ticks. Uma trava nova nunca encurta a que já existe.
func lock(ticks: int) -> void:
	var until := Clock.tick + ticks
	if until > _lock_until_tick:
		_lock_until_tick = until
		_lock_ticks = maxi(ticks, 1)
		Sfx.play(&"sword_lock")


func is_locked() -> bool:
	return Clock.tick < _lock_until_tick


## Quanto falta da trava, de 1 a 0.
func lock_left() -> float:
	return maxf(0.0, float(_lock_until_tick - Clock.tick) / _lock_ticks)


## Ataque pedido com a espada travada: só a barra da trava pisca.
func deny() -> void:
	denied_tick = Clock.tick
	Sfx.play(&"sword_denied")


## Verdadeiro enquanto a lâmina gira ou fica parada no fim. É quando o
## personagem mostra o quadro de golpe.
func is_out() -> bool:
	return _elapsed() <= _ticks + hold_ticks


## Verdadeiro no golpe carregado, do primeiro ao último ângulo da volta.
func is_spinning() -> bool:
	return _charged and is_out()


## Ângulo da lâmina agora, em radianos na tela.
func blade_angle() -> float:
	return _angle_at(_elapsed())


## Tick do golpe para o desenho do corpo.
func swing_tick() -> int:
	return _elapsed()


## O botão solto com a pausa ou o menu de itens aberto desfaz a carga: o giro saía ao voltar.
func _notification(what: int) -> void:
	if what == NOTIFICATION_UNPAUSED and not Input.is_action_pressed("attack"):
		_hold_tick = NEVER


func _physics_process(_delta: float) -> void:
	if _elapsed() <= _ticks:
		_apply_hits()
	if _light_shown or is_out() or is_charging():
		queue_redraw()


func _draw() -> void:
	var clip := &"spin" if _charged else SLASH.clip_for(&"cut", direction)
	_light_shown = true
	if _elapsed() < SLASH.duration(clip):
		var frame := SLASH.frame(clip, _elapsed())
		if _charged:
			# O giro é desenhado para quem olha para a direita. Para os outros lados, a folha
			# gira um quarto de volta por vez, sem mudar nenhum pixel.
			draw_set_transform(BODY_CENTER, direction.angle())
			SLASH.draw(self, frame)
		else:
			var lift := Vector2(0.0, STANDS / global_scale.y - STANDS)
			SLASH.draw(self, frame, BODY_CENTER + lift, direction.x < 0.0)
	elif is_charging() and drawn_back != Vector2.ZERO:
		_draw_charge()
	else:
		_light_shown = false


## A carga cresce na ponta da lâmina, e chega ao fim no tick em que fica completa. Aí vem
## um clarão, e a lâmina segue acesa.
func _draw_charge() -> void:
	var clip := SLASH.clip_for(&"charge", drawn_back)
	var elapsed := ready_for() + SLASH.duration(clip)
	if is_charged():
		clip = SLASH.clip_for(&"ready", drawn_back)
		elapsed = ready_for()
	SLASH.draw(self, SLASH.frame(clip, elapsed), BODY_CENTER, drawn_back.x < 0.0)


func _begin(toward: Vector2, start_offset: float, turn: float, ticks: int) -> void:
	direction = toward
	_start_angle = toward.angle() + start_offset
	_turn = turn
	_ticks = ticks
	_attack_tick = Clock.tick
	_swept_tick = NEVER
	_already_hit.clear()


## Ângulo da lâmina depois de alguns ticks da varredura.
func _angle_at(elapsed: int) -> float:
	return _start_angle + _turn * clampi(elapsed, 0, _ticks) / float(_ticks)


## Decide o dano do golpe. A conta pode dar fração (espada forte, golpe
## carregado), e a vida dos inimigos é inteira: o golpe causa a parte inteira,
## e a fração fica guardada para o golpe seguinte.
func _next_strike(multiplier: float) -> void:
	_damage_debt += damage * multiplier * POWER[grade - 1]
	_strike_damage = floori(_damage_debt)
	_damage_debt -= _strike_damage


func _elapsed() -> int:
	return Clock.tick - _attack_tick


## Testa o setor que a lâmina varreu desde o tick anterior e acerta o que
## estiver nele.
func _apply_hits() -> void:
	if _swept_tick == Clock.tick:
		return
	_swept_tick = Clock.tick
	var elapsed := _elapsed()
	_sector.points = _sector_points(_angle_at(elapsed - 1), _angle_at(elapsed))
	var pivot := _wielder.global_position + BODY_CENTER
	var probe := Probe.new(_sector, pivot, [_wielder.get_rid()])
	probe.collide_with_areas = true
	for target: Object in probe.touched(self):
		if target in _already_hit:
			continue
		_already_hit.append(target)
		if PitRailing.shields(target, pivot):
			continue
		var toward := direction
		var node := target as Node2D
		if _charged and node != null and node.global_position != pivot:
			# No giro, cada alvo é empurrado para longe do Giorgino.
			toward = GameMath.snap_4(node.global_position - pivot)
		if target is Creature:
			_strike_creature(target as Creature, toward, pivot)
		elif target.has_method("take_hit"):
			target.call("take_hit", _strike_damage, toward, Hit.Kind.SWORD)
		var body := target as MomentumBody
		if body:
			body.add_impact_velocity(toward * impulse / body.mass)


## Golpe num inimigo ou chefe, com o estalo onde a lâmina encontra o corpo:
## dourado quando fere, prateado quando bate em algo duro.
func _strike_creature(target: Creature, toward: Vector2, pivot: Vector2) -> void:
	var life := target.health
	target.take_hit(_strike_damage, toward, Hit.Kind.SWORD)
	var hurt := target.health < life
	var body := target.art.painted_area().get_center() - pivot
	var reached := minf(body.length() * CONTACT, reach)
	OneShot.spawn(self, SPARK, &"hit" if hurt else &"clink", pivot + body.limit_length(reached))


## Setor convexo, relativo ao eixo, entre dois ângulos da lâmina, aberto para
## os dois lados pela meia largura da ponta.
func _sector_points(from: float, to: float) -> PackedVector2Array:
	var radius := BODY_RADIUS + reach
	var pad := atan(hit_width / 2.0 / radius)
	var low := minf(from, to) - pad
	var high := maxf(from, to) + pad
	var steps := maxi(1, ceili((high - low) / 0.2))
	var points := PackedVector2Array([Vector2.ZERO])
	for step: int in steps + 1:
		points.append(Vector2.from_angle(lerpf(low, high, float(step) / steps)) * radius)
	return points
