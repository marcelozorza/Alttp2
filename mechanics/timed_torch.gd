class_name TimedTorch
extends RoomTrigger
## Tocha de chão com tempo, um braseiro que a chama acende. O fogo e a luz
## dele encolhem em três tamanhos com o tempo que resta.
##
## Acesa, a tocha apaga sozinha depois de burn_time segundos. Com todas as
## tochas da sala acesas ao mesmo tempo, as portas amarelas abrem de vez e as
## tochas ficam acesas. O tempo é curto de propósito: é preciso correr de uma
## tocha à outra e não gastar chamas à toa, porque a recarga da chama não cabe
## no tempo de uma tocha.

const SIZE := Vector2(20.0, 14.0)
const SHEET := preload("res://art/brazier.res")
const FLAME := preload("res://art/brazier_flame.res")
const SMOKE := preload("res://art/smoke.res")
## Sequências da chama, da maior à menor. A tocha que tem outra na casa de cima usa as
## baixas, para o fogo não tapar o braseiro da outra.
const FLAMES: Array[StringName] = [&"big", &"mid", &"small"]
const LOW_FLAMES: Array[StringName] = [&"big_low", &"mid_low", &"small_low"]
## Altura, a partir da origem, das brasas, onde nasce a chama.
const FLAME_BASE := Vector2(0.0, -17.0)
const LIGHT_REACH := 128.0
## Ticks que o fogo que pega passa em cada um dos dois tamanhos menores.
const CATCH_TICKS := 4

## Segundos acesa (pedido de Marcelo em 2026-11-14: 4 segundos).
var burn_time := 4.0
var lit := false
## Há outra tocha na casa de cima (mechanics/mechanism_builder.gd).
var is_crowded := false

var _lit_tick := 0
## Quando o fogo pegou. Outra chama só renova o tempo dele.
var _caught_tick := -1000
var _light: Lighting.Source


func _ready() -> void:
	collision_layer = Layers.SCENERY
	add_child(BoxShape.standing(SIZE))
	_light = Lighting.add(self, 0.0, Lighting.FIRE, 0.18, FLAME_BASE)


func is_on() -> bool:
	return lit


func heart() -> Vector2:
	return global_position + FLAME_BASE


func hold() -> void:
	lit = true
	super()


func take_hit(_amount: int, _direction: Vector2, kind := Hit.Kind.SWORD) -> void:
	if not Hit.is_fire(kind):
		return
	_lit_tick = Clock.tick
	if not lit:
		lit = true
		_caught_tick = Clock.tick
		Lighting.burst(heart(), 150.0, Lighting.FIRE, 14)
		Sfx.play(&"torch_lit", self)
		changed.emit()
	queue_redraw()


func _physics_process(_delta: float) -> void:
	if _light:
		_light.radius = LIGHT_REACH * (0.55 + 0.45 * _remaining()) if lit else 0.0
	if not lit:
		return
	queue_redraw()
	if not held and Clock.tick - _lit_tick >= GameMath.ticks(burn_time):
		lit = false
		OneShot.spawn(self, SMOKE, &"rise", heart())
		Sfx.play(&"torch_out", self)
		changed.emit()


## Fração do tempo que ainda resta, de 1 a 0.
func _remaining() -> float:
	if held:
		return 1.0
	return clampf(1.0 - float(Clock.tick - _lit_tick) / GameMath.ticks(burn_time), 0.0, 1.0)


func _draw() -> void:
	Footing.stand(self, SHEET, SHEET.frame(&"lit" if lit else &"cold", 0), 24.0)
	if not lit:
		return
	var size := clampi(floori((1.0 - _remaining()) * 3.0), 0, 2)
	size = maxi(size, 2 - (Clock.tick - _caught_tick) / CATCH_TICKS)
	var clip := (LOW_FLAMES if is_crowded else FLAMES)[size]
	# Cada fogo tem o momento e o lado dele, e os de uma coluna não dançam juntos.
	var cell := ChapterMap.cell_of(global_position)
	var frame := FLAME.frame(clip, Clock.tick + cell.x * 5 + cell.y * 11)
	FLAME.draw(self, frame, FLAME_BASE, cell.y % 2 == 0)
