class_name OneShot
extends Node2D
## Efeito que toca uma sequência uma vez e some: poeira, faísca, estouro. É só
## desenho, sem efeito no jogo.

var _sheet: SpriteSheet
var _clip := &""
var _born_tick := 0


## Toca o efeito num ponto do mundo, na camada dos efeitos do chão, que some
## ao trocar de sala. above o põe por cima dos personagens.
static func spawn(
	near: Node, sheet: SpriteSheet, clip: StringName, at: Vector2, above := true
) -> void:
	var effect := OneShot.new()
	effect._sheet = sheet
	effect._clip = clip
	if above:
		effect.z_as_relative = false
		effect.z_index = 50
	var layer := near.get_tree().get_first_node_in_group("floor_effects")
	(layer if layer else near.get_parent()).add_child(effect)
	effect.global_position = at


func _ready() -> void:
	_born_tick = Clock.tick


func _physics_process(_delta: float) -> void:
	if Clock.tick - _born_tick >= _sheet.duration(_clip):
		queue_free()
	else:
		queue_redraw()


func _draw() -> void:
	_sheet.draw(self, _sheet.frame(_clip, Clock.tick - _born_tick))
