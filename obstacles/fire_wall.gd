class_name FireWall
extends Obstacle
## Parede de fogo (bloqueio da ventarola, decisão de 2026-12-04): labaredas
## altas que fecham a passagem. Fere quem encosta: empurra para trás e tira
## 1 ponto de vida. Nenhum golpe a apaga, nem a espada nem a chama, que só a
## fazem tremer. Só o sopro da ventarola (items/hand_fan.gd) apaga, com
## BLOW_TIME segundos de sopro seguido. Soprada, a chama baixa, e se o sopro
## para antes do tempo ela volta inteira.
##
## A origem fica no canto superior esquerdo, como todo bloqueio. As chamas
## sobem acima da casa.

const LOOK := preload("res://obstacles/fire_wall.tres")
const SMOKE := preload("res://art/smoke.res")
## Quanto o desenho passa dos lados da parede, em pixels do mundo: em cima as línguas, e dos
## lados as que o vento dobra.
const SPILL := Vector4(44.0, 60.0, 44.0, 6.0)
## De quantos em quantos ticks o fogo muda, como o das tochas.
const PACE := 4
## Segundos de sopro seguido para apagar.
const BLOW_TIME := 0.5
## Quanto a chama baixa com o sopro quase completo.
const BLOWN_SHRINK := 0.5
## Quanto as línguas dobram com o sopro quase completo.
const BLOWN_BEND := 0.9
## Ticks em que a chama que o vento largou volta inteira.
const RECOVERY := 14
## Ticks em que a chama apagada afunda até sumir.
const FADE_TICKS := 26
## Ticks em que o chão queimado fica à vista, e os do fim em que ele some, em tantos degraus.
const SOOT_TICKS := 300
const SOOT_FADE := 100
const SOOT_STEPS := 5.0
## Nuvens de fumaça por casa apagada, e os ticks em que elas saem, uma a uma.
const PUFFS := 2
const PUFF_TICKS := 24
const DAMAGE := 1
## Velocidade com que a chama empurra quem encosta, e a folga do encosto.
const PUSH_SPEED := 260.0
const TOUCH_MARGIN := 3.0
## Até onde a luz vai além do tamanho da parede, em pixels.
const LIGHT_REACH := 70.0
## Meia largura e meia altura dos pés do personagem (player.tscn).
const FEET_HALF := Vector2(12.0, 8.0)

var _wind := SteadyWind.new(BLOW_TIME)
var _light: Lighting.Source
## Para onde sopraram, quanto as línguas dobram e quanto do fogo ainda queima.
var _blown := Vector2.ZERO
var _bend := Vector2.ZERO
var _force := 1.0
## O tom do chão queimado, e quanto dele ainda se vê.
var _soot := Color.BLACK


func _ready() -> void:
	super()
	_light = Lighting.add(self, 0.0, Lighting.FIRE, 0.12, size / 2.0)
	material = LOOK
	set_instance_shader_parameter(&"area", size * ArtTexture.DENSITY)
	set_instance_shader_parameter(&"seed", fposmod(position.x * 0.17 + position.y * 0.29, 40.0))
	_soot = Chapter.theme_under(self, global_position + size / 2.0).colors[Scars.DARK]
	_burn()


## Sopro da ventarola, a cada tick.
func blow(direction: Vector2) -> void:
	if cleared:
		return
	_blown = direction
	if _wind.feel():
		_go_out()


## A chama apaga, e a fumaça sai do chão queimado aos poucos.
func _go_out() -> void:
	cleared = true
	_clear_tick = Clock.tick
	Sfx.play(_clear_sound(), self, size)
	for cell: Vector2i in ChapterMap.cells_in(Rect2i(Vector2i.ZERO, size / ChapterMap.TILE)):
		var corner := global_position + Vector2(cell) * ChapterMap.TILE
		for i: int in PUFFS:
			var lot := CellLot.chance(ChapterMap.cell_of(corner), i) / 100.0
			var spot := Vector2((i + lot) / PUFFS, 0.6 + 0.3 * lot) * ChapterMap.TILE
			OneShot.spawn(self, SMOKE, &"rise", corner + spot, true, roundi(lot * PUFF_TICKS))


func _opens_with(_kind: Hit.Kind) -> bool:
	return false


func _deny_sound() -> StringName:
	return &"deny_fire"


func _clear_sound() -> StringName:
	return &"fire_out"


func _clear_animation_ticks() -> int:
	return SOOT_TICKS


func _physics_process(delta: float) -> void:
	super(delta)
	if not cleared or _ticks_since_clear() <= SOOT_TICKS:
		_burn()
	if cleared:
		return
	var player := Player.find(get_tree())
	if player and not player.is_dead() and _touches(player.global_position):
		var away := _away(player.global_position)
		player.take_hit(DAMAGE, away, Hit.Kind.FIRE)
		player.add_impact_velocity(away * PUSH_SPEED - player.velocity)


## Diz se os pés do personagem encostam nas chamas.
func _touches(feet: Vector2) -> bool:
	var area := Rect2(global_position, size).grow_individual(
		FEET_HALF.x + TOUCH_MARGIN,
		FEET_HALF.y + TOUCH_MARGIN,
		FEET_HALF.x + TOUCH_MARGIN,
		FEET_HALF.y + TOUCH_MARGIN
	)
	return area.has_point(feet)


## Direção reta da chama para quem encosta, pelo lado de maior folga.
func _away(feet: Vector2) -> Vector2:
	var offset := feet - (global_position + size / 2.0)
	var relative := Vector2(offset.x / size.x, offset.y / size.y)
	if absf(relative.x) > absf(relative.y):
		return Vector2(signf(offset.x), 0.0)
	return Vector2(0.0, 1.0 if offset.y >= 0.0 else -1.0)


## O fogo deste tick: baixa e dobra com o sopro, volta quando ele para e some ao apagar.
func _burn() -> void:
	var share := 1.0 if cleared else _wind.share()
	var spent := _ticks_since_clear() if cleared else 0
	if cleared:
		_force = (1.0 - BLOWN_SHRINK) * maxf(1.0 - float(spent) / FADE_TICKS, 0.0)
	else:
		_force = move_toward(_force, 1.0 - BLOWN_SHRINK * share, 1.0 / RECOVERY)
	_bend = _bend.move_toward(_blown * share * BLOWN_BEND, 1.0 / RECOVERY)
	if _light:
		_light.radius = (LIGHT_REACH + maxf(size.x, size.y)) * _force
	if Clock.tick % PACE == 0:
		var left := clampf(float(SOOT_TICKS - spent) / SOOT_FADE, 0.0, 1.0)
		set_instance_shader_parameter(&"seconds", Clock.tick / 60.0)
		set_instance_shader_parameter(&"force", _force)
		set_instance_shader_parameter(&"wind", _bend)
		set_instance_shader_parameter(&"spent", spent / 60.0)
		set_instance_shader_parameter(&"soot", Color(_soot, ceilf(left * SOOT_STEPS) / SOOT_STEPS))


## O fogo e o chão queimado saem do material, num retângulo só.
func _draw() -> void:
	if not cleared or _ticks_since_clear() < SOOT_TICKS:
		draw_set_transform(_shake_offset())
		var spill := Rect2(Vector2.ZERO, size).grow_individual(SPILL.x, SPILL.y, SPILL.z, SPILL.w)
		draw_rect(spill, Color.WHITE)
