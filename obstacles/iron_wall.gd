class_name IronWall
extends CrackedWall
## Muralha de ferro (bloqueio da bazuca, decisão de 2026-12-04): parede cinza
## chumbo com placas rebitadas. A bomba, a bomba forte, a espada e a chama só
## a fazem tremer. Só a explosão pesada da bazuca, a combinação da chama com
## a bomba pela coleira de fusão (items/fusion.gd), abre a passagem. É igual
## em todos os temas: o ferro não muda com a dungeon.

const SHEET := preload("res://art/iron_wall.res")


func _draw() -> void:
	if cleared:
		return
	_draw_shadow()
	BlockArt.draw(self, SHEET, size, _shake_offset())


func _opens_with(kind: Hit.Kind) -> bool:
	return kind == Hit.Kind.HEAVY_BLAST


func _texture() -> Texture2D:
	return SHEET.texture


func _parts() -> Array[Array]:
	var whole := SHEET.regions[SHEET.frame(&"2x2", 0)]
	return [[Rect2(whole.end - size, size), Rect2(Vector2.ZERO, size)]]
