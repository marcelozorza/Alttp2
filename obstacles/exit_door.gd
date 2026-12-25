class_name ExitDoor
extends Node2D
## Porta de saída da dungeon: um vão aberto na parede de baixo da primeira
## sala, com a luz de fora entrando, sem folhas nem colunas (quarta versão,
## pedida por Marcelo em 2026-11-13). O personagem sai ao andar para baixo
## contra ela, e a saída vale o mesmo que "Sair" na pausa. Sem porta, o
## jogador não pensava em sair para procurar um item em outra dungeon
## (Marcelo, 2026-11-12). A parede continua sólida: a porta só percebe o toque.

signal used

const TEXTURE := preload("res://art/exit_door.res")
## Tamanho do desenho, que cobre o trecho de parede. A origem fica no canto
## de cima desse trecho.
const SIZE := Vector2(72.0, 32.0)
## Vão livre, por dentro da moldura.
const OPENING := Rect2(8.0, 0.0, 56.0, 32.0)
const TOUCH_MARGIN := 4.0
## Luz de fora no chão da sala, diante do vão: o facho pintado e um ponto de
## luz no mapa de luz.
const BEAM := preload("res://art/exit_beam.res")
const LIGHT := Color("#ffe9a0")
const LIGHT_REACH := 120.0

var _touch: Area2D
var _used := false
## Só vale depois de o jogador soltar a direção para baixo uma vez, para não
## sair da dungeon no instante em que entra.
var _armed := false


func _ready() -> void:
	var reach := Vector2(OPENING.size.x, SIZE.y + TOUCH_MARGIN)
	var center := Vector2(SIZE.x / 2.0, (SIZE.y - TOUCH_MARGIN) / 2.0)
	_touch = BoxShape.touch_area(BoxShape.make(reach, center))
	add_child(_touch)
	Lighting.add(self, LIGHT_REACH, LIGHT, 0.0, Vector2(SIZE.x / 2.0, 0.0))


func _physics_process(_delta: float) -> void:
	if not Input.is_action_pressed("move_down"):
		_armed = true
		return
	if _used or not _armed:
		return
	for body: Node2D in _touch.get_overlapping_bodies():
		var player := body as Player
		if player and player.facing == Vector2.DOWN:
			_used = true
			Sfx.play(&"leave_dungeon")
			used.emit()
			return


func _draw() -> void:
	draw_texture(BEAM, Vector2((SIZE.x - BEAM.get_width()) / 2.0, -BEAM.get_height()))
	draw_texture(TEXTURE, Vector2.ZERO)
