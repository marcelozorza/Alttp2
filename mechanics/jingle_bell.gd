class_name JingleBell
extends StaticBody2D
## Guizo de coleira: interruptor de golpe. Reage a qualquer golpe, de perto ou de
## longe: espada, chama ou explosão. Cada golpe troca o estado da sala, que
## abre as barreiras azuis e fecha as laranja, ou o contrário
## (mechanics/room_mechanisms.gd).
##
## Ele é o mesmo das estacas, com a cor das que estão de pé: azul com a sala no estado
## apagado e laranja no aceso, e ilumina o chão em volta. Um golpe que vale o faz tocar,
## balançar no gancho e trocar de cor, e os outros que mudam com ele tocam de leve.
##
## A origem fica no centro da base, para a ordenação por profundidade.

## Emitido a cada golpe que vale.
signal struck

const SIZE := Vector2(22.0, 14.0)
## Ticks em que um golpe novo é ignorado depois de um que valeu.
const DEBOUNCE_TICKS := 10
const LIGHTS := {
	false: MechDoor.LIGHTS[ChapterMap.Block.BARRIER],
	true: MechDoor.LIGHTS[ChapterMap.Block.BARRIER_ALT],
}
const LIGHT_REACH := 84.0

## Estado da sala, mostrado pela cor.
var lit := false

var _struck_tick := -1000
var _swing := BellSwing.new()
var _light: Lighting.Source


func _ready() -> void:
	collision_layer = Layers.SCENERY
	add_child(BoxShape.standing(SIZE))
	material = Lighting.BODY
	_light = Lighting.add(self, LIGHT_REACH, LIGHTS[lit], 0.1, BellSwing.HEART)


func take_hit(_amount: int, direction: Vector2, _kind := Hit.Kind.SWORD) -> void:
	if Clock.tick - _struck_tick < DEBOUNCE_TICKS:
		return
	_struck_tick = Clock.tick
	struck.emit()
	_swing.ring(direction, _color())
	Sfx.play(&"crystal_orange" if lit else &"crystal_blue", self)


## Mostra o estado da sala. Em silêncio, sem o clarão, ao voltar à dungeon.
func turn(on: bool, silently := false) -> void:
	lit = on
	if _light:
		_light.color = LIGHTS[lit]
	if not silently:
		_swing.ring(Vector2.RIGHT, _color(), BellSwing.NUDGED)
		Lighting.flash(heart(), LIGHTS[lit])
	queue_redraw()


## O meio do guizo no mundo, de onde sai o fio de centelhas.
func heart() -> Vector2:
	return global_position + BellSwing.HEART


func _physics_process(_delta: float) -> void:
	_swing.step(self, true)


func _draw() -> void:
	_swing.draw(self, _color(), true)


func _color() -> StringName:
	return &"orange" if lit else &"blue"
