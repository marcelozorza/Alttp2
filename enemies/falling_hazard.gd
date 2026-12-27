class_name FallingHazard
extends Node2D
## Coisa que cai do teto: a lâmina do Rei de Ferro, no lugar onde o Giorgino estava, e a pedra
## da toupeira, que cai nela (enemies/boulder.gd). Um alvo enche no chão, como aviso, com o som
## da queda, que acaba na batida, e a coisa só aparece no fim dela. Fere quem estiver
## no lugar ao bater.
##
## Fica na camada dos efeitos do chão, e o que está no ar, por cima de todos. A
## folha tem a sequência fall, e quem tem também a stuck fica fincado no chão
## por um tempo. É só desenho: depois da batida, nada mais fere.

const GROUP := &"falling_hazards"
const BLADE_FALL := &"blade_fall"
const ROCK_FALL := &"rock_fall"
const AIM := preload("res://art/fall_aim.res")
const AIR_LAYER := 40
## Ticks da queda à vista, e quanto ela cai em cada um.
const FALL_TICKS := 10
const FALL_STEP := 14.0
## Sombras de si mesma que ela deixa na queda, da mais forte para a mais fraca.
const SMEARS: Array[float] = [0.42, 0.24, 0.12]
## Ticks fincada no chão, e quantos deles são de sumir.
const STUCK_TICKS := 46
const BLINK_TICKS := 14

var _look: SpriteSheet
var _ticks := 0
var _radius := 0.0
var _damage := 0
## Quem está no ar escapa.
var _jumpable := true
var _born_tick := 0
## Ticks que ela passa fincada no chão.
var _stay := 0
var _air := Node2D.new()


static func drop(
	near: Node2D,
	at: Vector2,
	look: SpriteSheet,
	ticks: int,
	radius: float,
	damage: int,
	jumpable: bool
) -> void:
	var hazard := FallingHazard.new()
	hazard._look = look
	hazard._stay = STUCK_TICKS if look.clips.has(&"stuck") else 0
	hazard._ticks = ticks
	hazard._radius = radius
	hazard._damage = damage
	hazard._jumpable = jumpable
	FloorEffects.of(near).add_child(hazard)
	hazard.global_position = at
	Sfx.play(BLADE_FALL if hazard._stay > 0 else ROCK_FALL, hazard)


## Tira do jogo tudo o que está caindo ou fincado no chão, e cala a queda.
static func clear(tree: SceneTree) -> void:
	tree.call_group(GROUP, &"queue_free")
	for sound: StringName in [BLADE_FALL, ROCK_FALL]:
		Sfx.hush(sound)


func _ready() -> void:
	add_to_group(GROUP)
	_born_tick = Clock.tick
	_air.z_as_relative = false
	_air.z_index = AIR_LAYER
	_air.draw.connect(_draw_air)
	add_child(_air)


func _physics_process(_delta: float) -> void:
	var age := _age()
	if age == _ticks:
		_land()
	if age >= _ticks + _stay:
		queue_free()
	queue_redraw()
	_air.queue_redraw()


func _age() -> int:
	return Clock.tick - _born_tick


func _land() -> void:
	Sfx.play(&"blade_stick" if _stay > 0 else &"rock_crash", self)
	Debris.spout(self, global_position, {&"mid": 3, &"small": 9}, 4, 0.75, 0.0, false)
	Scars.crack(self, global_position, true)
	# Fincada, ela fica no chão, na frente da poeira, e quem passa a cobre.
	_air.z_index = 0
	move_to_front()
	var player := Player.find(get_tree())
	if not player or (_jumpable and player.is_airborne()):
		return
	var offset := player.global_position - global_position
	if offset.length() <= _radius:
		var away := offset.normalized() if offset != Vector2.ZERO else Vector2.DOWN
		player.take_hit(_damage, away)


func _draw() -> void:
	var age := _age()
	if age >= _ticks:
		return
	var data: PackedInt32Array = AIM.clips[&"aim"]
	AIM.draw(self, data[0] + age * data[1] / _ticks)
	GroundShadow.draw(self, Vector2.ZERO, _radius * (0.4 + 1.4 * float(age) / _ticks))


func _draw_air() -> void:
	var age := _age()
	if age >= _ticks:
		_draw_stuck(age - _ticks)
		return
	var left := _ticks - age
	if left > FALL_TICKS:
		return
	var frame := _look.frame(&"fall", age)
	for index: int in range(SMEARS.size() - 1, -1, -1):
		_draw_fall(frame, left + index + 1, Color(1.0, 1.0, 1.0, SMEARS[index]))
	_draw_fall(frame, left, Color.WHITE)


func _draw_fall(frame: int, left: int, tint: Color) -> void:
	_look.draw(_air, frame, Vector2(0.0, -left * FALL_STEP), false, tint)


## Os últimos ticks piscam, para ela não sumir de uma vez.
func _draw_stuck(age: int) -> void:
	var left := _stay - age
	if left > BLINK_TICKS or left > 0 and left % 4 < 2:
		_look.draw(_air, _look.frame(&"stuck", age))
