class_name Obstacle
extends StaticBody2D
## Bloqueio do mapa que só um tipo de golpe remove. Os outros golpes só fazem
## o bloqueio tremer, para mostrar que ali falta outra ferramenta.
##
## A origem fica no canto superior esquerdo. O construtor do mapa define o
## tamanho antes de adicionar o bloqueio à cena. Como as paredes, o bloqueio
## projeta uma sombra curta no chão ao sul.

## Tamanho em pixels.
@export var size := Vector2(32.0, 32.0)

var cleared := false

var _shape: CollisionShape2D
var _opened := false
var _shake_tick := -1000
var _clear_tick := -1000


func _ready() -> void:
	_shape = BoxShape.make(size, size / 2.0)
	add_child(_shape)


## Recebe um golpe. Só o golpe certo remove o bloqueio.
func take_hit(_amount: int, _direction: Vector2, kind := Hit.Kind.SWORD) -> void:
	if cleared:
		return
	if _opens_with(kind):
		_clear()
	else:
		_shake_tick = Clock.tick
		Sfx.play(_deny_sound(), self, size)
	queue_redraw()


## Remove o bloqueio sem som nem animação, para a dungeon voltar como o
## jogador a deixou.
func clear_silently() -> void:
	cleared = true
	_opened = true
	_shape.set_deferred("disabled", true)
	queue_redraw()


func _physics_process(_delta: float) -> void:
	if cleared and not _opened and _ticks_since_clear() >= _open_delay():
		_opened = true
		_shape.set_deferred("disabled", true)
	var shaking := Clock.tick - _shake_tick <= BlockArt.SHAKE_TICKS
	if shaking or (cleared and _ticks_since_clear() <= _clear_animation_ticks()):
		queue_redraw()


## O golpe certo chegou: o bloqueio começa a sair do caminho.
func _clear() -> void:
	cleared = true
	_clear_tick = Clock.tick
	Sfx.play(_clear_sound(), self, size)


## Diz se o golpe remove o bloqueio.
func _opens_with(kind: Hit.Kind) -> bool:
	return Hit.is_blast(kind)


## Som do golpe errado, do material do bloqueio.
func _deny_sound() -> StringName:
	return &"deny"


## Som do golpe certo.
func _clear_sound() -> StringName:
	return &"wall_break"


## Ticks entre o golpe certo e a passagem abrir.
func _open_delay() -> int:
	return 0


## Ticks em que o desenho ainda muda depois do golpe certo.
func _clear_animation_ticks() -> int:
	return 0


## Deslocamento do tremor, para os desenhos das subclasses.
func _shake_offset() -> Vector2:
	return BlockArt.shake_offset(_shake_tick)


func _ticks_since_clear() -> int:
	return Clock.tick - _clear_tick


## Sombra no chão logo ao sul do bloqueio, enquanto ele está de pé.
func _draw_shadow() -> void:
	if not cleared:
		BlockArt.draw_shadow(self, size)
