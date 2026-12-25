class_name IronWall
extends BoardedWall
## Muralha de ferro (bloqueio da bazuca, decisão de 2026-12-04): a parede rachada com
## chapas de ferro rebitadas no lugar das tábuas. A bomba, a bomba forte, a espada e a
## chama só a fazem tremer. Só a explosão pesada da bazuca, a combinação da chama com
## a bomba pela coleira de fusão (items/fusion.gd), abre a passagem. A chapa de cima tem a
## marca queimada de uma explosão que não bastou.

const PLATES := preload("res://art/iron_plates.res")


func _opens_with(kind: Hit.Kind) -> bool:
	return kind == Hit.Kind.HEAVY_BLAST


func _deny_sound() -> StringName:
	return &"deny_iron"


func _clear_sound() -> StringName:
	return &"iron_break"


func _cover() -> SpriteSheet:
	return PLATES
