class_name BoneCrate
extends StaticBody2D
## Caixote de madeira com um osso de vida dentro, o pote de Zelda deste jogo (pedido de
## Marcelo em 2026-12-26). Um golpe qualquer o quebra, sempre há um osso, e ele não se move.
## Quebrado, só volta se a dungeon recomeçar do zero.
##
## Ator do mapa (MapLegend.BONE_CRATE), montado pela cena do capítulo, que solta o osso. A
## origem fica na base, abaixo do centro da casa, para a ordenação por profundidade.

signal broken(crate: BoneCrate)

const SHEET := preload("res://art/bone_crate.res")
const SIZE := Vector2(28.0, 20.0)
## Deslocamento do centro da casa até a base.
const BASE_OFFSET := Vector2(0.0, 10.0)
const SHADOW := 34.0
## O miolo dele, que o HUD não pode esconder.
const CORE := Rect2(-8.0, -18.0, 16.0, 16.0)


func _ready() -> void:
	collision_layer = Layers.SCENERY
	collision_mask = 0
	add_child(BoxShape.standing(SIZE))


func take_hit(_amount: int, _direction: Vector2, _kind := Hit.Kind.SWORD) -> void:
	if is_queued_for_deletion():
		return
	OneShot.spawn(self, SHEET, &"break", global_position)
	Sfx.play(&"crate_break", self)
	broken.emit(self)
	queue_free()


## O lugar dele no mundo.
func area() -> Rect2:
	return Rect2(global_position + CORE.position, CORE.size)


## Casa do mapa em que ele está.
func cell() -> Vector2i:
	return ChapterMap.cell_of(global_position - BASE_OFFSET)


func _draw() -> void:
	Footing.stand(self, SHEET, SHEET.frame(&"idle", 0), SHADOW)
