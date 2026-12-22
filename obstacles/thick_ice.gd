class_name ThickIce
extends IceBlock
## Gelo grosso. Azul profundo com a borda branca de geada, e nos mapas sempre
## com duas casas de fundo, para ser maior que o gelo comum à primeira vista.
## A chama comum só o faz tremer. Só a chama forte derrete, e demora mais.

const THICK_SHEET := preload("res://art/ice_thick.res")
const THICK_MELT_TICKS := 30


func _opens_with(kind: Hit.Kind) -> bool:
	return kind == Hit.Kind.STRONG_FIRE


func _sheet() -> SpriteSheet:
	return THICK_SHEET


func _melt_ticks() -> int:
	return THICK_MELT_TICKS
