class_name Boulder
extends FallingHazard
## A pedra enorme que a manivela (mechanics/wall_crank.gd) solta do teto em cima da toupeira.
## A sombra cresce no chão e vai com ela, onde quer que ela cave, e nos últimos ticks ela para
## e olha para cima. Ao bater, a pedra se parte. Não fere o Giorgino.

const BOULDER := preload("res://art/boulder.res")
## Ticks da queda, os do som (rock_fall, em tools/sfx.py).
const TICKS := 48
## Ticks antes da batida em que a toupeira para.
const DOOM_TICKS := 14
## Largura da sombra no começo e no fim da queda.
const SHADOW := Vector2(22.0, 72.0)
const RUBBLE := {&"mid": 5, &"small": 14}

var _victim: DrillMole


static func drop_on(victim: DrillMole) -> Boulder:
	var boulder := Boulder.new()
	boulder._victim = victim
	boulder._look = BOULDER
	boulder._ticks = TICKS
	FloorEffects.of(victim).add_child(boulder)
	boulder.global_position = victim.global_position
	Sfx.play(ROCK_FALL, boulder)
	return boulder


func _physics_process(delta: float) -> void:
	if is_instance_valid(_victim):
		global_position = _victim.global_position
	super(delta)


## Se ela já ouve a pedra chegar.
func is_near() -> bool:
	return _age() >= _ticks - DOOM_TICKS


func _land() -> void:
	Sfx.play(&"rock_crash", self)
	Shake.start(self, 5.0)
	OneShot.spawn(self, BOULDER, &"shatter", global_position)
	Debris.spout(self, global_position, RUBBLE, 9, 1.4, 0.0, false)
	Scars.crack(self, global_position, true)
	if is_instance_valid(_victim):
		_victim.crush()


func _draw() -> void:
	if _age() < _ticks:
		var width := lerpf(SHADOW.x, SHADOW.y, float(_age()) / _ticks)
		GroundShadow.draw(self, Vector2.ZERO, width)
