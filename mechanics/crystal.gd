class_name Crystal
extends StaticBody2D
## Cristal: interruptor de golpe. Reage a qualquer golpe, de perto ou de
## longe: espada, chama ou explosão. Cada golpe troca o estado da sala, que
## abre as barreiras azuis e fecha as laranja, ou o contrário
## (mechanics/room_mechanisms.gd).
##
## A gema é a mesma das estacas, com a cor das que estão de pé: azul com a sala no estado
## apagado e laranja no aceso. Ela gira nas garras do pedestal e ilumina o chão em volta.
## Um golpe que vale a faz clarear e girar depressa, e as outras que mudam com ela também.
##
## A origem fica no centro da base, para a ordenação por profundidade.

## Emitido a cada golpe que vale.
signal struck

const SIZE := Vector2(22.0, 14.0)
## Ticks em que um golpe novo é ignorado depois de um que valeu.
const DEBOUNCE_TICKS := 10
## Ticks em que a gema fica clara depois de mudar de cor.
const FLASH_TICKS := 6
const SHEET := preload("res://art/crystal.res")
const LIGHTS := {
	false: MechDoor.LIGHTS[ChapterMap.Block.BARRIER],
	true: MechDoor.LIGHTS[ChapterMap.Block.BARRIER_ALT],
}
const LIGHT_REACH := 84.0
const SHADOW := 28.0
## Meio da gema, de onde sai a luz.
const HEART := Vector2(0.0, -28.0)
## Quadros do giro por tick, em repouso, e quantos a mais logo depois de mudar de cor, que se
## perdem em KICK_TICKS ticks.
const SPIN := 1.0 / 6.0
const KICK := 1.2
const KICK_TICKS := 45

## Estado da sala, mostrado pela cor.
var lit := false

var _struck_tick := -1000
var _turn_tick := -1000
## Quadros que a gema já girou.
var _turn := 0.0
var _light: Lighting.Source


func _ready() -> void:
	collision_layer = Layers.SCENERY
	add_child(BoxShape.standing(SIZE))
	material = Lighting.BODY
	_light = Lighting.add(self, LIGHT_REACH, LIGHTS[lit], 0.1, HEART)


func take_hit(_amount: int, _direction: Vector2, _kind := Hit.Kind.SWORD) -> void:
	if Clock.tick - _struck_tick < DEBOUNCE_TICKS:
		return
	_struck_tick = Clock.tick
	struck.emit()
	Sfx.play(&"crystal_orange" if lit else &"crystal_blue", self)


## Mostra o estado da sala. Em silêncio, sem o clarão, ao voltar à dungeon.
func turn(on: bool, silently := false) -> void:
	lit = on
	if _light:
		_light.color = LIGHTS[lit]
	if not silently:
		_turn_tick = Clock.tick
		Lighting.flash(heart(), LIGHTS[lit])


## O meio da gema no mundo, de onde sai o fio de centelhas.
func heart() -> Vector2:
	return global_position + HEART


func _physics_process(_delta: float) -> void:
	var since := float(Clock.tick - _turn_tick)
	var flash := maxf(1.0 - since / FLASH_TICKS, 0.0)
	set_instance_shader_parameter(&"flash", Color(1.0, 1.0, 1.0, 0.8 * flash))
	_turn += SPIN + KICK * maxf(1.0 - since / KICK_TICKS, 0.0)
	queue_redraw()


func _draw() -> void:
	var clip := &"orange" if lit else &"blue"
	Footing.stand(self, SHEET, SHEET.frame(clip, int(_turn) * SHEET.pace(clip)), SHADOW)
