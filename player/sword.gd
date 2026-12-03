class_name Sword
extends Node2D
## Espada de estocada, a primeira arma.
##
## Cada aperto do botão de ataque entrega o golpe no mesmo tick, com a lâmina
## toda estendida na direção da frente. Um novo aperto cancela o recolhimento
## e golpeia de novo, sem esperar a animação. Cada golpe acerta cada alvo uma
## vez, causa dano em quem tem take_hit e empurra corpos com massa.
##
## O golpe carregado (charged_attack) varre os 180 graus à frente, de um lado
## ao outro, mais forte e mais lento que a estocada.
##
## O dano é calculado no plano do chão, a partir dos pés de quem empunha. Assim
## o golpe acerta o que está encostado e não muda durante o pulo, quando o
## desenho da lâmina sobe junto com o corpo.
##
## A espada não tem desenho próprio. Ela faz parte dos desenhos do Giorgino:
## fica na pata em todas as poses, e os quadros de golpe (giorgino_thrust_*)
## mostram o braço estendido com a lâmina sobre a área de dano. O personagem
## pergunta a is_out() e a direction qual quadro mostrar (pedido de Marcelo em
## 2026-11-10: a espada desenhada junto do corpo, e não saindo da cabeça).

## Centro e meia extensão do corpo desenhado do personagem, a partir da origem
## nos pés. A área de dano sai da borda do corpo.
const BODY_CENTER := Vector2(0.0, -8.0)
const BODY_HALF_EXTENTS := Vector2(12.0, 16.0)
## Meia extensão dos pés, a colisão do personagem.
const FEET_HALF_EXTENTS := Vector2(12.0, 8.0)
## Ticks em que o desenho volta à espada recolhida quando um golpe sai com a
## espada ainda estendida. Sem isso, apertar o botão bem rápido deixava o
## quadro de golpe parado na tela (pedido de Marcelo em 2026-11-11: um
## piscar a cada aperto). Só o desenho recolhe: o dano sai no mesmo tick.
const RESTART_TICKS := 2
## Tick de um golpe que nunca aconteceu.
const NEVER := -1000
## Multiplicador de dano da espada forte.
const STRONG_MULTIPLIER := 1.5

## Comprimento da lâmina para fora do corpo, em pixels.
@export_range(8.0, 80.0, 1.0) var reach := 24.0
## Largura da área de dano, em pixels. É maior que a lâmina desenhada, para
## perdoar pequenos desalinhamentos.
@export_range(4.0, 48.0, 1.0) var hit_width := 16.0
## Dano por golpe.
@export_range(1, 10, 1) var damage := 1
## Empurrão no alvo, em pixels por segundo para massa 1. Alvos mais pesados
## são empurrados menos.
@export_range(0.0, 1200.0, 10.0) var impulse := 200.0
## Segundos em que a lâmina estendida causa dano.
@export_range(0.0, 0.5, 0.01) var active_time := 0.1
## Segundos em que o quadro de golpe continua à vista depois disso, sem dano.
@export_range(0.0, 0.5, 0.01) var retract_time := 0.08

## Golpe carregado (pedido de Marcelo em 2026-12-03): vezes o dano da
## estocada. Como a vida dos inimigos é inteira, a fração que sobra de um golpe
## passa para o próximo: sem a espada forte, os carregados valem 2, 3, 2, 3.
@export_range(1.0, 5.0, 0.1) var charged_multiplier := 2.5
## Segundos de cada terço da varredura do golpe carregado: um lado, a frente
## e o outro lado. A lâmina causa dano durante os três.
@export_range(0.02, 0.5, 0.01) var charged_step_time := 0.08

## Direção do último golpe, uma das 4 direções retas.
var direction := Vector2.DOWN
## Espada forte: metade a mais de dano (pedido de Marcelo em 2026-11-13). A
## vida dos inimigos é inteira, então um golpe sim, um não, vale 1 a mais: a
## cada dois golpes saem 3 de dano no lugar de 2.
var strong := false

var _attack_tick := NEVER
## Fração de dano que sobrou dos golpes anteriores (ver _next_strike).
var _damage_debt := 0.0
var _strike_damage := 1
## As três direções da varredura do golpe carregado, na ordem em que a lâmina
## passa. Vazia numa estocada.
var _sweep: Array[Vector2] = []
var _restart_tick := NEVER
var _already_hit: Array[Object] = []
var _hit_shape := RectangleShape2D.new()

@onready var _wielder := owner as CollisionObject2D


## Golpeia na direção dada, uma das 4 direções retas.
func attack(toward: Vector2) -> void:
	# Um golpe que sai com a espada ainda estendida recolhe o desenho por um
	# instante, para cada aperto aparecer (ver RESTART_TICKS).
	_restart_tick = Clock.tick if is_out() else NEVER
	_sweep = []
	direction = toward
	_attack_tick = Clock.tick
	_already_hit.clear()
	_next_strike(1.0)
	_apply_hits()


## Golpe carregado: a lâmina varre os 180 graus à frente, começando pelo lado
## da pata da espada (a direita dele), passando pela frente e terminando no
## outro lado. Acerta cada alvo uma vez, quando a lâmina chega ao terço em que
## ele está, e o empurra para esse lado.
func charged_attack(toward: Vector2) -> void:
	_restart_tick = NEVER
	_sweep = [Vector2(-toward.y, toward.x), toward, Vector2(toward.y, -toward.x)]
	direction = _sweep[0]
	_attack_tick = Clock.tick
	_already_hit.clear()
	_next_strike(charged_multiplier)
	_apply_hits()


## Segundos da varredura inteira do golpe carregado.
func charged_time() -> float:
	return charged_step_time * 3.0


## Verdadeiro enquanto a espada está estendida ou recolhendo. É quando o
## personagem mostra o quadro de golpe.
func is_out() -> bool:
	if Clock.tick - _restart_tick < RESTART_TICKS:
		return false
	return _elapsed() < _active_ticks() + GameMath.ticks(retract_time)


func _physics_process(_delta: float) -> void:
	if _elapsed() < _active_ticks():
		if not _sweep.is_empty():
			direction = _sweep[_sweep_step()]
		_apply_hits()


## Ticks em que a lâmina causa dano: os da estocada ou os da varredura.
func _active_ticks() -> int:
	if _sweep.is_empty():
		return GameMath.ticks(active_time)
	return GameMath.ticks(charged_step_time) * _sweep.size()


## Terço da varredura em que a lâmina está.
func _sweep_step() -> int:
	@warning_ignore("integer_division")
	return clampi(_elapsed() / GameMath.ticks(charged_step_time), 0, _sweep.size() - 1)


## Decide o dano do golpe. A conta pode dar fração (espada forte, golpe
## carregado), e a vida dos inimigos é inteira: o golpe causa a parte inteira,
## e a fração fica guardada para o golpe seguinte.
func _next_strike(multiplier: float) -> void:
	_damage_debt += damage * multiplier * (STRONG_MULTIPLIER if strong else 1.0)
	_strike_damage = floori(_damage_debt)
	_damage_debt -= _strike_damage


func _elapsed() -> int:
	return Clock.tick - _attack_tick


func _apply_hits() -> void:
	var area := _hit_rect()
	_hit_shape.size = area.size
	var query := PhysicsShapeQueryParameters2D.new()
	query.shape = _hit_shape
	query.transform = Transform2D(0.0, _wielder.global_position + area.get_center())
	var excluded: Array[RID] = [_wielder.get_rid()]
	query.exclude = excluded
	query.collide_with_areas = true
	for result: Dictionary in get_world_2d().direct_space_state.intersect_shape(query):
		var target: Object = result["collider"]
		if target in _already_hit:
			continue
		var toward := direction
		if not _sweep.is_empty():
			# Na varredura, o alvo espera a lâmina chegar ao terço dele.
			var third := _sweep_third(target)
			if third > _sweep_step():
				continue
			toward = _sweep[third]
		_already_hit.append(target)
		if target.has_method("take_hit"):
			target.call("take_hit", _strike_damage, toward, Hit.Kind.SWORD)
		var body := target as MomentumBody
		if body:
			body.add_impact_velocity(toward * impulse / body.mass)


## Terço da varredura em que o alvo está: a direção, das três, para a qual ele
## mais se afasta de quem empunha. No empate, vale a frente.
func _sweep_third(target: Object) -> int:
	var node := target as Node2D
	if node == null:
		return 0
	var offset := node.global_position - _wielder.global_position
	var best := 1
	for third: int in _sweep.size():
		if offset.dot(_sweep[third]) > offset.dot(_sweep[best]):
			best = third
	return best


## Área de dano no chão, relativa aos pés. Vai da borda dos pés até a ponta da
## lâmina. Para cima, a lâmina sai do alto do corpo, então a área também cobre
## o trecho entre os pés e a cabeça.
func _hit_rect() -> Rect2:
	if _sweep.is_empty():
		return _thrust_rect(direction)
	# Na varredura, o retângulo que contém as três estocadas: os dois lados e
	# a frente, com os cantos entre elas.
	var area := _thrust_rect(_sweep[0])
	return area.merge(_thrust_rect(_sweep[1])).merge(_thrust_rect(_sweep[2]))


## Área de dano de uma estocada na direção dada.
func _thrust_rect(toward: Vector2) -> Rect2:
	var horizontal := toward.x != 0.0
	var edge := BODY_HALF_EXTENTS.x if horizontal else BODY_HALF_EXTENTS.y
	var tip := BODY_CENTER + toward * (edge + reach)
	var near := toward * (FEET_HALF_EXTENTS.x if horizontal else FEET_HALF_EXTENTS.y)
	if horizontal:
		return Rect2(minf(near.x, tip.x), -hit_width / 2.0, absf(tip.x - near.x), hit_width)
	return Rect2(-hit_width / 2.0, minf(near.y, tip.y), hit_width, absf(tip.y - near.y))
