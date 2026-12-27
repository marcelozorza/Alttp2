class_name BoardedWall
extends CrackedWall
## Parede rachada com tábuas pregadas. A bomba comum só a faz tremer: as
## tábuas seguram a parede. Só a explosão da bomba forte, ou a da Bomba x3, que faz
## tudo o que ela faz, abre a passagem.

const BOARDS := preload("res://art/boards.res")


func _draw() -> void:
	super()
	if not cleared:
		BlockArt.draw(self, _cover(), size, _shake_offset(), 1.0, _prefix())


func _clear() -> void:
	super()
	_scatter(_cover())


func _opens_with(kind: Hit.Kind) -> bool:
	return Hit.is_strong_blast(kind)


func _deny_sound() -> StringName:
	return &"deny_wood"


func _clear_sound() -> StringName:
	return &"boards_break"


## A folha do que vai pregado por cima da rachadura, com os pedaços dele.
func _cover() -> SpriteSheet:
	return BOARDS
