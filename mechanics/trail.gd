class_name Trail
extends Enemy
## Rastro: inimigo que anda devagar atrás do personagem e
## deixa uma trilha de fogo no chão, que fica alguns segundos e fere quem
## pisa. A trilha divide a sala e fecha caminhos por um tempo. Ele morre com
## a espada.
##
## Arte de tools/art/gba_mecanismos.py: uma bolha de lava com chama na cabeça,
## de frente, de costas e de lado, com um passo cada. A cena (trail.tscn) só
## tem o corpo provisório; o desenho entra aqui, antes de Enemy procurar o nó
## Art, e Enemy cuida dos quadros, do tom e da sombra como nos outros.

## Ticks entre uma chama da trilha e a seguinte.
const DROP_TICKS := 12

var _last_drop_tick := 0


func _init() -> void:
	walk_frames = [
		preload("res://art/trail_down.svg"),
		preload("res://art/trail_down_step.svg"),
	]
	back_frames = [
		preload("res://art/trail_up.svg"),
		preload("res://art/trail_up_step.svg"),
	]
	side_frames = [
		preload("res://art/trail_side.svg"),
		preload("res://art/trail_side_step.svg"),
	]
	anchor_feet = true
	var art := Sprite2D.new()
	art.name = "Art"
	art.centered = false
	art.texture = walk_frames[0]
	add_child(art)


func _physics_process(delta: float) -> void:
	super(delta)
	if is_dead() or velocity.length() < 10.0:
		return
	if Clock.tick - _last_drop_tick < DROP_TICKS:
		return
	_last_drop_tick = Clock.tick
	var patch := FirePatch.new()
	patch.position = global_position
	get_tree().get_first_node_in_group("floor_effects").add_child(patch)
