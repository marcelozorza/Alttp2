class_name IronWall
extends CrackedWall
## Muralha de ferro (bloqueio da bazuca, decisão de 2026-12-04): parede cinza
## chumbo com placas rebitadas. A bomba, a bomba forte, a espada e a chama só
## a fazem tremer. Só a explosão pesada da bazuca, a combinação da chama com
## a bomba pela coleira de fusão (items/fusion.gd), abre a passagem. É igual
## em todos os temas: o ferro não muda com a dungeon.

const IRON_TEXTURE := preload("res://art/iron_wall.svg")
const IRON_DEBRIS_COLOR := Color("55526f")


func _opens_with(kind: Hit.Kind) -> bool:
	return kind == Hit.Kind.HEAVY_BLAST


func _texture() -> Texture2D:
	return IRON_TEXTURE


func _draw_debris() -> void:
	var elapsed := _ticks_since_clear()
	if elapsed >= DEBRIS_TICKS:
		return
	var color := Color(IRON_DEBRIS_COLOR, 1.0 - float(elapsed) / DEBRIS_TICKS)
	for i: int in 10:
		var angle := TAU * i / 10.0
		var center := size / 2.0 + Vector2(cos(angle), sin(angle)) * (8.0 + elapsed * 1.6)
		draw_rect(Rect2(center - Vector2(3.0, 2.0), Vector2(6.0, 4.0)), color)
