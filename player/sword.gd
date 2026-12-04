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
## forte e um pouco mais lento, que começa do mesmo lado e acerta em volta.
##
## O dano é calculado no plano do chão, a partir do centro do corpo de quem
## empunha. Assim o golpe não muda durante o pulo, quando o desenho da lâmina
## sobe junto com o corpo.
##
## O desenho é o nó Blade: os quadros art/source/sword_sweep_*.txt, um a cada
## 22,5 graus de um quarto de volta, girados em múltiplos de 90 graus, que não
## borram a pixel art. Ele mostra o quadro mais perto do ângulo da lâmina. O
## personagem põe este nó na pata do quadro de golpe (giorgino_swing_*) e o
## passa para trás do corpo quando a lâmina aponta para cima na tela.

## Centro do corpo desenhado, a partir da origem nos pés. É o eixo da
## varredura no chão.
const BODY_CENTER := Vector2(0.0, -8.0)
## Raio do corpo: a lâmina alcança reach pixels além dele. É a média da meia
## largura (12) e da meia altura (16) do corpo, de onde a estocada saía.
const BODY_RADIUS := 14.0
## Tick de um golpe que nunca aconteceu.
const NEVER := -1000
## Multiplicador de dano da espada forte.
const STRONG_MULTIPLIER := 1.5
## Passo entre os quadros desenhados da lâmina, em radianos (22,5 graus).
const DRAW_STEP := PI / 8.0
## Quadros da lâmina num quarto de volta, apontando para a direita e girando
## no sentido do relógio na tela.
const FRAMES: Array[Texture2D] = [
	preload("res://art/sword_sweep_0.svg"),
	preload("res://art/sword_sweep_1.svg"),
	preload("res://art/sword_sweep_2.svg"),
	preload("res://art/sword_sweep_3.svg"),
]
## Ponto do punho em cada quadro (o centro do quadro de 88 pixels).
const FRAME_PIVOT := Vector2(44.0, 44.0)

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

## Golpe carregado (pedido de Marcelo em 2026-12-03): vezes o dano do golpe
## comum. Como a vida dos inimigos é inteira, a fração que sobra de um golpe
## passa para o próximo: sem a espada forte, os carregados valem 2, 3, 2, 3.
@export_range(1.0, 5.0, 0.1) var charged_multiplier := 2.5
## Ticks do giro do golpe carregado. Com 16, a lâmina passa por cada um dos
## 16 quadros desenhados, um por tick.
@export_range(4, 60, 1) var charged_ticks := 16

## Frente do último golpe. O golpe comum empurra para ela.
var direction := Vector2.DOWN
## Espada forte: metade a mais de dano (pedido de Marcelo em 2026-11-13). A
## vida dos inimigos é inteira, então um golpe sim, um não, vale 1 a mais: a
## cada dois golpes saem 3 de dano no lugar de 2.
var strong := false

var _attack_tick := NEVER
## Fração de dano que sobrou dos golpes anteriores (ver _next_strike).
var _damage_debt := 0.0
var _strike_damage := 1
## Ângulo inicial da lâmina, em radianos na tela (sentido do relógio), e o
## giro total da varredura, negativo: do lado direito dele para o esquerdo.
var _start_angle := 0.0
var _turn := 0.0
var _ticks := 6
var _charged := false
## Último tick em que a área de dano foi testada, para não testar duas vezes.
var _swept_tick := NEVER
var _already_hit: Array[Object] = []
var _sector := ConvexPolygonShape2D.new()

@onready var _wielder := owner as CollisionObject2D
@onready var _blade: Sprite2D = $Blade


func _ready() -> void:
	_blade.centered = false
	_blade.offset = -FRAME_PIVOT
	_blade.visible = false


## Golpe comum: a varredura de 140 graus à frente.
func attack(toward: Vector2) -> void:
	_begin(toward, deg_to_rad(sweep_degrees), -2.0 * deg_to_rad(sweep_degrees), sweep_ticks)
	_charged = false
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


## Segundos do giro do golpe carregado.
func charged_time() -> float:
	return charged_ticks / float(Engine.physics_ticks_per_second)


## Verdadeiro enquanto a lâmina gira ou fica parada no fim. É quando o
## personagem mostra o quadro de golpe.
func is_out() -> bool:
	return _elapsed() <= _ticks + hold_ticks


## Ângulo da lâmina agora, em radianos na tela.
func blade_angle() -> float:
	return _angle_at(_elapsed())


## Para que lado o corpo olha durante o golpe: a frente do golpe, ou, no giro,
## a direção reta mais perto da lâmina, para o Giorgino girar junto.
func body_direction() -> Vector2:
	if not _charged:
		return direction
	return _straight(Vector2.from_angle(blade_angle()))


## Verdadeiro quando a lâmina aponta para cima na tela: ela passa por trás do
## corpo.
func points_up() -> bool:
	return sin(_snapped_angle()) < -0.01


func _physics_process(_delta: float) -> void:
	if _elapsed() <= _ticks:
		_apply_hits()
	_update_blade()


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


## Ângulo do quadro desenhado: o múltiplo de 22,5 graus mais perto.
func _snapped_angle() -> float:
	return roundf(blade_angle() / DRAW_STEP) * DRAW_STEP


func _update_blade() -> void:
	_blade.visible = is_out()
	if not _blade.visible:
		return
	var index := posmod(roundi(blade_angle() / DRAW_STEP), 16)
	_blade.texture = FRAMES[index % 4]
	@warning_ignore("integer_division")
	_blade.rotation = (index / 4) * PI / 2.0


## Decide o dano do golpe. A conta pode dar fração (espada forte, golpe
## carregado), e a vida dos inimigos é inteira: o golpe causa a parte inteira,
## e a fração fica guardada para o golpe seguinte.
func _next_strike(multiplier: float) -> void:
	_damage_debt += damage * multiplier * (STRONG_MULTIPLIER if strong else 1.0)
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
	var query := PhysicsShapeQueryParameters2D.new()
	query.shape = _sector
	query.transform = Transform2D(0.0, pivot)
	var excluded: Array[RID] = [_wielder.get_rid()]
	query.exclude = excluded
	query.collide_with_areas = true
	for result: Dictionary in get_world_2d().direct_space_state.intersect_shape(query, 64):
		var target: Object = result["collider"]
		if target in _already_hit:
			continue
		_already_hit.append(target)
		var toward := direction
		var node := target as Node2D
		if _charged and node != null and node.global_position != pivot:
			# No giro, cada alvo é empurrado para longe do Giorgino.
			toward = _straight(node.global_position - pivot)
		if target.has_method("take_hit"):
			target.call("take_hit", _strike_damage, toward, Hit.Kind.SWORD)
		var body := target as MomentumBody
		if body:
			body.add_impact_velocity(toward * impulse / body.mass)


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


## A direção reta (uma das 4) mais perto do vetor.
static func _straight(vector: Vector2) -> Vector2:
	if absf(vector.x) >= absf(vector.y):
		return Vector2(signf(vector.x), 0.0)
	return Vector2(0.0, signf(vector.y))
