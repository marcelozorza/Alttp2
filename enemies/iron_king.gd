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

const BLADE := preload("res://art/falling_blade.res")
## Ticks da lâmina caindo, com a sombra crescendo.
const BLADE_TICKS := 54
const BLADE_RADIUS := 16.0
## Brilho avermelhado que vai e volta depois que ele se enfurece.
const RAGE_FLASH := Color(1.0, 0.16, 0.1, 0.26)
const RAGE_BEAT := 0.12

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
## Lâminas que ele chamou. As que já bateram no chão saem da lista sozinhas.
var _blades: Array[Node] = []


func reset() -> void:
	super()
	if _defeated:
		return
	_clear_blades()
	_exposed_damage = 0
	_stagger_until_tick = -1
	tall_waves = false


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
	if is_staggered():
		# De joelhos: não anda nem ataca, só perde a velocidade que tinha.
		_state_tick = Clock.tick
		velocity = velocity.move_toward(Vector2.ZERO, friction * delta)
		move_with_impacts()
		_keep_in_arena()
		_update_visuals()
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
	_clear_blades()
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
		var at := player.global_position
		_blades.append(
			FallingHazard.drop(self, at, BLADE, BLADE_TICKS, BLADE_RADIUS, blade_damage, false)
		)


func _die() -> void:
	_clear_blades()
	super()


func _clear_blades() -> void:
	for blade: Variant in _blades:
		if is_instance_valid(blade):
			(blade as Node).queue_free()
	_blades.clear()


## Enfurecido, um brilho vermelho vai e volta sobre a armadura.
func _show(clip: StringName, look: Vector2, elapsed: int, color: Color, blink: bool) -> void:
	if is_enraged() and color.a == 0.0:
		color = RAGE_FLASH
		color.a *= 0.6 + 0.4 * sin(Clock.tick * RAGE_BEAT)
	super(clip, look, elapsed, color, blink)
