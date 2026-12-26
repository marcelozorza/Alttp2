class_name Wheat
extends Node2D
## O trigal em volta do moinho. O Giorgino passa por dentro dele, com o trigo pelas pernas, e as
## espigas perto dele balançam e fazem barulho (pedido de Marcelo em 2026-12-26: "Não consigo
## passar dentro dele. Tem que ser possível"). As casas do campo não barram, menos as que ficam
## atrás do moinho, onde está o prédio (world/overworld/scenery.gd).
##
## Cada casa do campo é um desenho só, com vários feixes, uns atrás e outros na frente de quem
## está nela. Por isso ele aparece duas vezes, no alto e no pé da casa. O que fica na frente do
## Giorgino se abre em volta dele, da cintura para cima (world/overworld/sway.gdshader).

## O nome das sequências dele em world_props.
const CLIPS := "wheat"
## Do pé do desenho ao alto da casa, em pixels, um a menos para a fileira de trás ficar atrás.
const BACK := ChapterMap.TILE - 1.0
## Altura do Giorgino que as espigas da frente cobrem, em pixels.
const COVERS := 10.0
## Quanto as espigas em volta dele saem do lugar, em pixels de arte.
const STIR := 3.0

var rustle := Rustle.new()

var _look: ShaderMaterial
var _cells: Dictionary[Vector2i, bool] = {}


func _init(look: ShaderMaterial) -> void:
	_look = look
	_look.set_shader_parameter(&"covers", COVERS)


## Põe no campo a casa deste desenho, que já está no lugar dele.
func take(sprite: Sprite2D) -> void:
	_cells[cell_of(sprite.position)] = true
	var back := sprite.duplicate() as Sprite2D
	back.position.y -= BACK
	back.offset.y += BACK
	sprite.add_sibling(back)
	for part: Sprite2D in [sprite, back]:
		part.material = _look


## A casa do campo de um desenho, pelo pé dele, que fica na beira de baixo dela.
static func cell_of(foot: Vector2) -> Vector2i:
	return ChapterMap.cell_of(foot - Vector2(0.0, 1.0))


func _physics_process(_delta: float) -> void:
	var player := Player.find(get_tree())
	if player:
		var spot := player.global_position
		rustle.feel(player, _cells.has(ChapterMap.cell_of(spot)), player)
		_look.set_shader_parameter(&"feet", spot)
	_look.set_shader_parameter(&"stir", rustle.swing() * STIR)
