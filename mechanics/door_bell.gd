class_name DoorBell
extends RoomTrigger
## Guizo de uma vez só: a espada e o frisbee o acionam. Ele é roxo como a porta que abre.
## Acertado, toca, balança e escurece até o cinza, em que fica para sempre, e com todos os
## guizos roxos da sala tocados as portas da cor deles abrem de vez.
##
## A chama e a explosão só o empurram, porque elas passam por cima de um buraco e tirariam a
## vez do frisbee. O cinza também só balança.

const SIZE := Vector2(22.0, 14.0)
const LIGHT: Color = MechDoor.LIGHTS[ChapterMap.Block.EYE_DOOR]
const LIGHT_REACH := 74.0
## A cor dele, pelo tick depois do toque em que ela começa.
const FADE := {0: &"purple", 14: &"fading", 21: &"faded", 28: &"spent"}
const FADE_FROM := 14
const FADE_TO := 28

var _rung_tick := -1000
var _swing := BellSwing.new()
var _light: Lighting.Source


func _ready() -> void:
	collision_layer = Layers.SCENERY
	add_child(BoxShape.standing(SIZE))
	material = Lighting.BODY
	_light = Lighting.add(self, LIGHT_REACH, LIGHT, 0.1, BellSwing.HEART)


func take_hit(_amount: int, direction: Vector2, kind := Hit.Kind.SWORD) -> void:
	if held or kind != Hit.Kind.SWORD:
		_swing.nudge(direction)
		return
	_rung_tick = Clock.tick
	hold()
	_swing.ring(direction, &"purple")
	Lighting.flash(heart(), LIGHT)
	Sfx.play(&"jingle_spent", self)
	changed.emit()


## O meio do guizo no mundo, de onde sai o fio de centelhas.
func heart() -> Vector2:
	return global_position + BellSwing.HEART


func _physics_process(_delta: float) -> void:
	if held and _light:
		_light.radius = LIGHT_REACH * (1.0 - smoothstep(FADE_FROM, FADE_TO, _since()))
	_swing.step(self, not held)


func _draw() -> void:
	_swing.draw(self, _color(), not held)


func _color() -> StringName:
	var color := &"purple"
	if held:
		for tick: int in FADE:
			if _since() >= tick:
				color = FADE[tick]
	return color


func _since() -> int:
	return Clock.tick - _rung_tick
