class_name BoardedWall
extends CrackedWall
## Parede rachada com uma tábua pregada. A bomba comum só a faz tremer: a
## tábua segura a parede. Só a explosão da bomba forte (ou a da bazuca, que
## faz tudo o que ela faz) abre a passagem.

const BOARDED_TEXTURES := {
	"stone": preload("res://art/boarded_wall.res"),
	"castle": preload("res://art/boarded_wall_castle.res"),
	"ice": preload("res://art/boarded_wall_ice.res"),
	"moss": preload("res://art/boarded_wall_moss.res"),
	"kennel": preload("res://art/boarded_wall_kennel.res"),
	"windmill": preload("res://art/boarded_wall_windmill.res"),
	"sky": preload("res://art/boarded_wall_sky.res"),
	"keep": preload("res://art/boarded_wall_keep.res"),
	"mine": preload("res://art/boarded_wall_mine.res"),
}


func _opens_with(kind: Hit.Kind) -> bool:
	return Hit.is_strong_blast(kind)


func _texture() -> Texture2D:
	return BOARDED_TEXTURES.get(theme_name, BOARDED_TEXTURES["stone"])
