class_name HeavyBlock
extends MomentumBody
## Bloco pesado: tomba de casa em casa, como um dado, dentro de um trilho
## rebaixado no chão que vai do lugar dele até o interruptor
## (objects/floor_switch.gd). O personagem empurra andando contra ele: depois
## de um pequeno esforço, o bloco levanta devagar sobre a aresta, cai na casa
## seguinte com um baque e para. Empurrar de novo repete o ciclo. Fora do
## trilho ele não anda, então não há como prendê-lo num canto (pedidos de
## Marcelo em 2026-11-12, depois de um amigo dele encostar o bloco na parede
## e não saber que ele voltava ao lugar ao sair da sala). Em cima do
## interruptor, trava e vira parte do chão, com o losango aceso no ouro da gema que ele
## cobriu. Enquanto não travou, volta ao lugar inicial sempre que o personagem entra de
## novo na sala.
##
## A origem fica no centro da base, para a ordenação por profundidade.

const SHADOW_WIDTH := 34.0
## Massa do bloco, que nenhuma batida move: só o tombo o desloca.
const LOCKED_MASS := 1000.0
## Ticks de esforço, empurrando sem parar, antes de o bloco começar a tombar.
const EFFORT_TICKS := 14
## Ticks do tombo, do levantar ao baque.
const TUMBLE_TICKS := 22
## Ticks do tremor do baque.
const THUD_TICKS := 6
const SHEET := preload("res://art/heavy_block.res")
const TWINKLE := preload("res://art/twinkle.res")
## O losango da face da frente, a partir da origem, e o clarão dele ao acender. Nenhuma luz
## fica depois: a do ouro deixaria cinza a pedra azul do bloco.
const GEM := Vector2(0.0, -12.0)
const LIGHT := Lighting.GOLD
## Altura do centro da base acima da origem, e o canto da casa a partir dela.
const CENTER_HEIGHT := 12.0
const BASE_CORNER := Vector2(-16.0, -28.0)
## Distância entre o centro do bloco e o do personagem encostado nele, de
## lado e de cima ou de baixo, a folga dessa medida, e quanto ele pode estar
## fora do eixo do empurrão.
const TOUCH_DISTANCE := Vector2(28.0, 20.0)
const PUSH_REACH := 4.0
const PUSH_SIDE := 12.0

var locked := false
## Casas do trilho, as chaves de um dicionário de Vector2i. Vazio, o bloco
## não anda. Quem monta a sala preenche (world/chapter/gate_mechanism.gd).
var rail := {}

var _effort := 0
var _effort_direction := Vector2.ZERO
var _tumble_tick := -1
var _tumble_from := Vector2.ZERO
var _tumble_direction := Vector2.ZERO
var _thud_tick := -1000

@onready var _home := global_position


func _ready() -> void:
	collision_layer = Layers.SCENERY
	collision_mask = Layers.SCENERY | Layers.ENEMY
	mass = LOCKED_MASS


## Liga ou desliga com a sala. Ao entrar na sala, o bloco solto volta ao
## lugar inicial.
func set_active(active: bool) -> void:
	if active and not locked:
		reset()


func reset() -> void:
	global_position = _home
	velocity = Vector2.ZERO
	_stop_tumble()
	_effort = 0


## Trava o bloco em cima do interruptor.
func lock_at(point: Vector2) -> void:
	locked = true
	global_position = point
	velocity = Vector2.ZERO
	_stop_tumble()


## O losango acende agora, com o bloco que acabou de travar.
func shine() -> void:
	OneShot.spawn(self, TWINKLE, &"pop", global_position + GEM)
	Lighting.flash(global_position + GEM, LIGHT)


func is_tumbling() -> bool:
	return _tumble_tick >= 0


## Puxão da guia retrátil (items/leash.gd): tomba uma casa na direção dada,
## com o mesmo tombo do empurrão, se a casa seguinte for do trilho e o
## Giorgino não estiver espremido nela. Diz se tombou.
func pull(direction: Vector2) -> bool:
	if locked or is_tumbling() or not rail.has(_cell() + Vector2i(direction)):
		return false
	if _would_crush(direction):
		return false
	_effort = 0
	Sfx.play(&"block_drag", self)
	_start_tumble(direction)
	return true


func add_impact_velocity(_delta_velocity: Vector2) -> void:
	pass


func _physics_process(_delta: float) -> void:
	velocity = Vector2.ZERO
	if Clock.tick - _thud_tick <= THUD_TICKS:
		queue_redraw()
	if locked:
		return
	if is_tumbling():
		_advance_tumble()
		return
	var direction := _push_direction()
	if direction == Vector2.ZERO or direction != _effort_direction:
		_effort = 0
	_effort_direction = direction
	if direction == Vector2.ZERO:
		return
	if _effort == 0:
		Sfx.play(&"block_drag", self)
	_effort += 1
	if _effort >= EFFORT_TICKS:
		_effort = 0
		_start_tumble(direction)


## Direção em que o personagem empurra o bloco agora, ou zero: ele tem de
## estar encostado numa face, virado para o bloco e andando contra ele, e a
## casa seguinte tem de ser do trilho.
func _push_direction() -> Vector2:
	var player := Player.find(get_tree())
	if not player or player.is_airborne():
		return Vector2.ZERO
	var direction := player.facing
	var input := Input.get_vector("move_left", "move_right", "move_up", "move_down")
	if input.dot(direction) < 0.5:
		return Vector2.ZERO
	var center := global_position + Vector2(0.0, -CENTER_HEIGHT)
	var offset := player.global_position - center
	var touch := TOUCH_DISTANCE.x if direction.x != 0.0 else TOUCH_DISTANCE.y
	var behind := offset.dot(-direction) - touch
	var aside := absf(offset.dot(Vector2(direction.y, direction.x)))
	if absf(behind) > PUSH_REACH or aside > PUSH_SIDE:
		return Vector2.ZERO
	if not rail.has(_cell() + Vector2i(direction)):
		return Vector2.ZERO
	return direction


## Diz se o tombo espremeria o Giorgino: ele está na casa seguinte, e atrás dele falta
## lugar para o tanto que o bloco o empurraria. Dentro da parede, ele não sairia mais.
func _would_crush(direction: Vector2) -> bool:
	var player := Player.find(get_tree())
	if not player:
		return false
	var landing := global_position + Vector2(0.0, -CENTER_HEIGHT) + direction * ChapterMap.TILE
	var offset := player.global_position - landing
	if absf(offset.x) >= TOUCH_DISTANCE.x or absf(offset.y) >= TOUCH_DISTANCE.y:
		return false
	var push := TOUCH_DISTANCE.dot(direction.abs()) - offset.dot(direction)
	return player.test_move(player.global_transform, direction * push)


## Casa do trilho em que o bloco está.
func _cell() -> Vector2i:
	return ChapterMap.cell_of(global_position + Vector2(0.0, -CENTER_HEIGHT))


func _start_tumble(direction: Vector2) -> void:
	_tumble_tick = 0
	_tumble_from = global_position
	_tumble_direction = direction


## O tombo começa devagar, o esforço de levantar o bloco sobre a aresta, e
## acelera até o baque.
func _advance_tumble() -> void:
	_tumble_tick += 1
	queue_redraw()
	if _tumble_tick >= TUMBLE_TICKS:
		global_position = _tumble_from + _tumble_direction * ChapterMap.TILE
		_stop_tumble()
		_thud_tick = Clock.tick
		Sfx.play(&"block_drop", self)
		Shake.start(self, 2.0)
		BlockArt.raise_dust(self, Vector2.ONE * ChapterMap.TILE, BASE_CORNER)
		return
	global_position = _tumble_from + _tumble_direction * ChapterMap.TILE * _progress()


## Quanto do tombo já foi, de 0 a 1.
func _progress() -> float:
	var linear := float(_tumble_tick) / TUMBLE_TICKS
	return linear * linear


func _stop_tumble() -> void:
	_tumble_tick = -1
	queue_redraw()


## O corpo anda em linha reta, e os quadros do tombo já trazem o giro sobre a
## aresta em relação a ele.
func _draw() -> void:
	if not is_tumbling():
		var sink := (
			1.0 if Clock.tick - _thud_tick <= THUD_TICKS and posmod(Clock.tick, 4) < 2 else 0.0
		)
		var still := SHEET.frame(&"locked" if locked else &"still", 0)
		Footing.stand(self, SHEET, still, SHADOW_WIDTH, Vector2(0.0, sink))
		return
	var clip := &"side"
	if _tumble_direction.y != 0.0:
		clip = &"down" if _tumble_direction.y > 0.0 else &"up"
	var index := SHEET.frame(clip, floori(_progress() * SHEET.duration(clip)))
	Footing.stand(self, SHEET, index, SHADOW_WIDTH, Vector2.ZERO, _tumble_direction.x < 0.0)
