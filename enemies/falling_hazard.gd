class_name FallingHazard
extends Node2D
## Coisa que cai do teto sobre o lugar onde o Giorgino estava: a pedra da
## toupeira e a lâmina do Rei de Ferro. A sombra cresce no chão, como aviso, e
## a coisa só aparece no fim da queda. Fere quem estiver no lugar ao bater.

const BURST := preload("res://art/rock_burst.res")
## Ticks da queda à vista.
const FALL_TICKS := 10

var _look: Texture2D
var _ticks := 0
var _radius := 0.0
var _damage := 0
## Quem está no ar escapa.
var _jumpable := true
var _drop := 14.0
var _born_tick := 0


static func drop(
	parent: Node,
	at: Vector2,
	look: Texture2D,
	ticks: int,
	radius: float,
	damage: int,
	jumpable: bool
) -> FallingHazard:
	var hazard := FallingHazard.new()
	hazard._look = look
	hazard._ticks = ticks
	hazard._radius = radius
	hazard._damage = damage
	hazard._jumpable = jumpable
	hazard.top_level = true
	hazard.z_index = 40
	parent.add_child(hazard)
	hazard.global_position = at
	return hazard


func _ready() -> void:
	_born_tick = Clock.tick


func _physics_process(_delta: float) -> void:
	if Clock.tick - _born_tick < _ticks:
		queue_redraw()
		return
	Sfx.play(&"bump")
	var player := get_tree().get_first_node_in_group("player") as Player
	if player and not (_jumpable and player.is_airborne()):
		var offset := player.global_position - global_position
		if offset.length() <= _radius:
			player.take_hit(
				_damage, offset.normalized() if offset != Vector2.ZERO else Vector2.DOWN
			)
	OneShot.spawn(self, BURST, &"burst", global_position)
	queue_free()


func _draw() -> void:
	var age := Clock.tick - _born_tick
	GroundShadow.draw(self, Vector2.ZERO, _radius * (0.6 + 2.0 * float(age) / _ticks))
	var left := _ticks - age
	if left <= FALL_TICKS:
		var size := _look.get_size()
		draw_texture(_look, Vector2(-size.x / 2.0, 4.0 - size.y - left * _drop))
