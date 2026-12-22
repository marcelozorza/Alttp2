class_name BoardedWall
extends CrackedWall
## Parede rachada com tábuas pregadas. A bomba comum só a faz tremer: as
## tábuas seguram a parede. Só a explosão da bomba forte (ou a da bazuca, que
## faz tudo o que ela faz) abre a passagem.


func _opens_with(kind: Hit.Kind) -> bool:
	return Hit.is_strong_blast(kind)


func _row() -> Vector2i:
	return TileAtlas.BOARDED
