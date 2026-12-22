class_name LockedDoor
extends StaticBody2D
## Porta trancada. Abre quando o personagem encosta nela com a chave certa.
##
## A porta comum gasta uma chave pequena. A porta do chefe pede a chave grande,
## que nunca se gasta. Sem a chave, encostar só faz a porta tremer, como os
## outros bloqueios fazem com o golpe errado.
##
## A origem fica no canto superior esquerdo. O construtor do mapa define o
## tamanho antes de adicionar a porta à cena.

## Ticks entre duas tremidas, para a porta não tremer sem parar com o
## personagem encostado.
const SHAKE_COOLDOWN_TICKS := 30
## Ticks da animação de abrir.
const OPEN_TICKS := 12
## Quanto a área de toque passa da porta, em pixels.
const TOUCH_MARGIN := 4.0
const SHEET := preload("res://art/door_locked.res")
const BOSS_SHEET := preload("res://art/door_boss.res")

## Tamanho em pixels.
@export var size := Vector2(32.0, 32.0)
## Ligado, é a porta do chefe, que pede a chave grande.
@export var needs_boss_key := false

var opened := false

var _shape: CollisionShape2D
var _touch: Area2D
var _shake_tick := -1000
var _open_tick := -1000


func _ready() -> void:
	_shape = BoxShape.make(size, size / 2.0)
	add_child(_shape)
	var reach := size + Vector2.ONE * TOUCH_MARGIN * 2.0
	_touch = BoxShape.touch_area(BoxShape.make(reach, size / 2.0))
	add_child(_touch)


## Abre a porta sem som nem animação e sem gastar chave, para a dungeon
## voltar como o jogador a deixou.
func open_silently() -> void:
	opened = true
	_shape.set_deferred("disabled", true)
	queue_redraw()


func _physics_process(_delta: float) -> void:
	var now := Clock.tick
	if not opened:
		for body: Node2D in _touch.get_overlapping_bodies():
			var player := body as Player
			if player:
				_try_open(player, now)
	var shaking := now - _shake_tick <= BlockArt.SHAKE_TICKS
	if shaking or (opened and now - _open_tick <= OPEN_TICKS):
		queue_redraw()


func _try_open(player: Player, now: int) -> void:
	var unlocked := false
	if needs_boss_key:
		unlocked = player.has_tool(Item.Id.BOSS_KEY)
	else:
		unlocked = player.use_key()
	if unlocked:
		opened = true
		_open_tick = now
		_shape.set_deferred("disabled", true)
		Sfx.play(&"door_unlock")
	elif now - _shake_tick > SHAKE_COOLDOWN_TICKS:
		_shake_tick = now
		Sfx.play(&"door_locked")


## Ao abrir, a porta afunda no chão.
func _draw() -> void:
	var height := 1.0
	if opened:
		height = 1.0 - float(Clock.tick - _open_tick) / OPEN_TICKS
	else:
		BlockArt.draw_shadow(self, size)
	var sheet := BOSS_SHEET if needs_boss_key else SHEET
	BlockArt.draw(self, sheet, size, BlockArt.shake_offset(_shake_tick), height)
