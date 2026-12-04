class_name IronKing
extends Boss
## Chefe do Castelo final, a dungeon 8 (2026-12-04): o Rei de Ferro, de
## armadura inteira, elmo fechado com a coroa e martelo de guerra. É o chefe
## final do jogo e o exame da bazuca, a combinação da chama com a bomba pela
## coleira de fusão (items/fusion.gd).
##
## De armadura, nada o fere: espada, chama, chama forte, bomba e bomba forte
## só o fazem piscar em cinza. Só a explosão pesada do foguete da bazuca
## (Hit.Kind.HEAVY_BLAST, items/rocket_bomb.gd) parte a armadura. Ele cai de
## joelhos por stagger_time, sem atacar, e a espada fere. Cada vez sem a
## armadura, ele aguenta no máximo exposed_damage_cap de dano e a armadura se
## refaz na hora. Sem chegar ao limite, ela volta depois de shell_regrow_time,
## como a casca do chefe comum. Sem a armadura, só a espada fere.
##
## Os ataques são os do chefe comum (enemies/boss.gd), avisados em amarelo: a
## pancada do martelo, que solta a onda de choque, e a investida. Com metade
## da vida, ele se enfurece: a onda passa a ser a alta, que só a mola forte
## pula, e, de armadura, lâminas caem do alto sobre o Giorgino, com a sombra
## no chão de aviso.
##
## Desenhos em art/source/iron_king_*.txt, decalcados do Magnific por tools/art/gba_*.py.

const BLADE_COLOR := Color("#d6d8e6")
const BLADE_EDGE := Color("#1e181e")
const BLADE_HILT := Color("#d99a1c")
const BLADE_SHADOW := Color(0.0, 0.0, 0.0, 0.4)
## Ticks da lâmina caindo, com a sombra crescendo, e da queda final.
const BLADE_TICKS := 54
const BLADE_FALL_TICKS := 10
const BLADE_RADIUS := 16.0
## Tom avermelhado do desenho depois que ele se enfurece.
const RAGE_TINT := Color(1.0, 0.8, 0.8, 1.0)

@export_group("Rei de Ferro")
## Segundos de joelhos depois que a armadura parte, sem atacar.
@export_range(0.5, 10.0, 0.5) var stagger_time := 3.5
## Dano máximo por vez sem a armadura.
@export_range(1, 60, 1) var exposed_damage_cap := 6
## Segundos entre uma lâmina e outra, enfurecido e de armadura.
@export_range(0.3, 5.0, 0.1) var blade_interval := 1.6
## Dano de cada lâmina.
@export_range(1, 10, 1) var blade_damage := 2

var _exposed_damage := 0
var _stagger_until_tick := -1
var _last_blade_tick := 0
## Lâminas caindo: cada uma é [posição global, tick em que começou].
var _blades: Array[Array] = []


func reset() -> void:
	super()
	if _defeated:
		return
	_blades.clear()
	_exposed_damage = 0
	_stagger_until_tick = -1
	tall_waves = false
	modulate = Color.WHITE


## Verdadeiro enquanto a armadura está inteira.
func is_armored() -> bool:
	return _shell


## Verdadeiro de joelhos, logo depois que a armadura parte.
func is_staggered() -> bool:
	return not _shell and Clock.tick < _stagger_until_tick


## Verdadeiro com metade da vida ou menos.
func is_enraged() -> bool:
	return health * 2 <= max_health


## De armadura, só o foguete da bazuca tem efeito, e ele parte a armadura.
## Sem ela, só a espada fere, até o limite de dano da vez.
func take_hit(amount: int, _direction: Vector2, kind := Hit.Kind.SWORD) -> void:
	if _state == State.DEAD or _defeated:
		return
	if _shell:
		if kind == Hit.Kind.HEAVY_BLAST:
			_break_armor()
		else:
			_refuse()
		return
	if kind != Hit.Kind.SWORD:
		_refuse()
		return
	var damage := mini(amount, exposed_damage_cap - _exposed_damage)
	_exposed_damage += damage
	_take_damage(damage, kind)
	if health > 0 and _exposed_damage >= exposed_damage_cap:
		_reforge()


func _physics_process(delta: float) -> void:
	if _state == State.DEAD or _defeated:
		return
	tall_waves = is_enraged()
	modulate = RAGE_TINT if tall_waves else Color.WHITE
	_update_blades()
	if is_staggered():
		# De joelhos: não anda nem ataca, só perde a velocidade que tinha.
		_state_tick = Clock.tick
		velocity = velocity.move_toward(Vector2.ZERO, friction * delta)
		move_with_impacts()
		_keep_in_arena()
		queue_redraw()
		return
	super(delta)
	if _shell and is_enraged() and _state != State.DORMANT:
		if Clock.tick - _last_blade_tick >= GameMath.ticks(blade_interval):
			_last_blade_tick = Clock.tick
			_drop_blade()


func _refuse() -> void:
	_immune_tick = Clock.tick
	Sfx.play(&"immune")


func _break_armor() -> void:
	_shell = false
	_shell_break_tick = Clock.tick
	_hit_tick = Clock.tick
	_exposed_damage = 0
	_stagger_until_tick = Clock.tick + GameMath.ticks(stagger_time)
	_blades.clear()
	Sfx.play(&"armor_break")
	_enter(State.CHARGE_RECOVER)


## A armadura se refaz antes da hora, e ele volta a andar.
func _reforge() -> void:
	_shell = true
	_stagger_until_tick = -1
	_last_blade_tick = Clock.tick
	Sfx.play(&"shell_regrow")
	_enter(State.APPROACH)


## Uma lâmina cai do alto onde o Giorgino está agora.
func _drop_blade() -> void:
	var player := get_tree().get_first_node_in_group("player") as Player
	if player:
		_blades.append([player.global_position, Clock.tick])


func _update_blades() -> void:
	var still: Array[Array] = []
	for blade: Array in _blades:
		var age: int = Clock.tick - blade[1]
		if age < BLADE_TICKS:
			still.append(blade)
			continue
		Sfx.play(&"bump")
		var player := get_tree().get_first_node_in_group("player") as Player
		if player:
			var offset: Vector2 = player.global_position - blade[0]
			if offset.length() <= BLADE_RADIUS:
				var away := offset.normalized() if offset != Vector2.ZERO else Vector2.DOWN
				player.take_hit(blade_damage, away)
	_blades = still


## Na investida o desenho vem em três quartos, virado para a direita: espelha
## quando ele corre para a esquerda. Fora dela, de frente, nunca vira.
func _faces_left() -> bool:
	if _state == State.CHARGE or _state == State.CHARGE_WINDUP:
		return _charge_direction.x < 0.0
	return false


func _draw() -> void:
	if _state == State.DEAD or _defeated:
		return
	_draw_blades()
	super()


## A sombra de cada lâmina cresce no chão, e a lâmina desce nos últimos
## ticks, de ponta para baixo.
func _draw_blades() -> void:
	for blade: Array in _blades:
		var spot: Vector2 = blade[0]
		var center := spot - global_position
		var age: int = Clock.tick - blade[1]
		var grow := clampf(float(age) / BLADE_TICKS, 0.0, 1.0)
		var half := Vector2(BLADE_RADIUS, BLADE_RADIUS * 0.45) * (0.4 + 0.6 * grow)
		draw_rect(Rect2(center - half, half * 2.0), BLADE_SHADOW)
		var left := BLADE_TICKS - age
		if left > BLADE_FALL_TICKS:
			continue
		var height := 160.0 * float(left) / BLADE_FALL_TICKS
		var tip := center + Vector2(0.0, -height)
		draw_rect(Rect2(tip + Vector2(-4.0, -30.0), Vector2(8.0, 30.0)), BLADE_EDGE)
		draw_rect(Rect2(tip + Vector2(-2.0, -29.0), Vector2(4.0, 27.0)), BLADE_COLOR)
		draw_rect(Rect2(tip + Vector2(-7.0, -34.0), Vector2(14.0, 4.0)), BLADE_HILT)
