class_name TimedTorch
extends RoomTrigger
## Tocha de chão com tempo, uma pira de lenha que a chama acende. O fogo e a
## luz dela encolhem em três tamanhos com o tempo que resta. Apagada, a lenha
## meio queimada solta um fio de fumaça, que diz que ela pega fogo.
##
## Acesa, a tocha apaga sozinha depois de burn_time segundos. Com todas as
## tochas da sala acesas ao mesmo tempo, as portas amarelas abrem de vez e as
## tochas ficam acesas. O tempo é curto de propósito: é preciso correr de uma
## tocha à outra e não gastar chamas à toa, porque a recarga da chama não cabe
## no tempo de uma tocha.
##
## Onde o desafio é outro, a tocha não tem tempo (lasts): acesa, fica no fogo maior, e a
## partida salva a guarda assim.

const GROUP := &"torches"
const SIZE := Vector2(28.0, 18.0)
const SHEET := preload("res://art/brazier.res")
const SMOKE := preload("res://art/smoke.res")
const WISP := preload("res://art/wisp.res")
## Ticks de cada quadro do fio de fumaça, os mesmos da folha dele.
const WISP_TICKS := 5
## A pira acesa, do fogo maior ao menor.
const FIRES: Array[StringName] = [&"big", &"mid", &"small"]
## A boca do cesto, a partir da origem, de onde saem a luz e a fumaça.
const EMBERS := Vector2(0.0, -28.0)
## A lenha queimada de onde sai o fio de fumaça.
const CHAR := Vector2(-2.0, -36.0)
const SHADOW := 30.0
const LIGHT_REACH := 128.0
## Ticks que o fogo que pega passa em cada um dos dois tamanhos menores.
const CATCH_TICKS := 4

## Segundos acesa (pedido de Marcelo em 2026-11-14: 4 segundos). Uma sala pode pedir outra conta
## (TORCH_TIMES, nos dados).
var burn_time := 4.0
## Ligado, uma chama a acende de vez.
var lasts := false
var lit := false

var _lit_tick := 0
## Quando o fogo pegou. Outra chama só renova o tempo dele.
var _caught_tick := -1000
var _light: Lighting.Source


func _ready() -> void:
	add_to_group(GROUP)
	collision_layer = Layers.SCENERY
	add_child(BoxShape.standing(SIZE))
	_light = Lighting.add(self, 0.0, Lighting.FIRE, 0.18, EMBERS)


func is_on() -> bool:
	return lit


func heart() -> Vector2:
	return global_position + EMBERS


func hold() -> void:
	lit = true
	super()


func take_hit(_amount: int, _direction: Vector2, kind := Hit.Kind.SWORD) -> void:
	if not Hit.is_fire(kind):
		return
	_lit_tick = Clock.tick
	if not lit:
		lit = true
		held = lasts
		_caught_tick = Clock.tick
		Lighting.burst(heart(), 150.0, Lighting.FIRE, 14)
		Sfx.play(&"torch_lit", self)
		changed.emit()
	queue_redraw()


func _physics_process(_delta: float) -> void:
	if _light:
		_light.radius = LIGHT_REACH * (0.55 + 0.45 * _remaining()) if lit else 0.0
	if not lit:
		if _moment() % WISP_TICKS == 0:
			queue_redraw()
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


## Cada pira tem o momento dela, e as de uma coluna não dançam juntas.
func _moment() -> int:
	return Clock.tick + int(position.x + 3.0 * position.y)


func _draw() -> void:
	var clip := &"cold"
	if lit:
		var size := clampi(floori((1.0 - _remaining()) * 3.0), 0, 2)
		clip = FIRES[maxi(size, 2 - (Clock.tick - _caught_tick) / CATCH_TICKS)]
	Footing.stand(self, SHEET, SHEET.frame(clip, _moment()), SHADOW)
	if not lit:
		WISP.draw(self, WISP.frame(&"rise", _moment()), CHAR)
