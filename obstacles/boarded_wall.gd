class_name BoardedWall
extends CrackedWall
## Parede rachada com uma tábua pregada. A bomba comum só a faz tremer: a
## tábua segura a parede. Só a explosão da bomba forte (ou a da bazuca, que
## faz tudo o que ela faz) abre a passagem.

const BOARDED_TEXTURES := {
	"stone": preload("res://art/boarded_wall.svg"),
	"castle": preload("res://art/boarded_wall_castle.svg"),
	"ice": preload("res://art/boarded_wall_ice.svg"),
	"moss": preload("res://art/boarded_wall_moss.svg"),
	"kennel": preload("res://art/boarded_wall_kennel.svg"),
	"windmill": preload("res://art/boarded_wall_windmill.svg"),
	"sky": preload("res://art/boarded_wall_sky.svg"),
	"keep": preload("res://art/boarded_wall_keep.svg"),
	"mine": preload("res://art/boarded_wall_mine.svg"),
}


func _opens_with(kind: Hit.Kind) -> bool:
	return Hit.is_strong_blast(kind)


func _texture() -> Texture2D:
	return BOARDED_TEXTURES.get(theme_name, BOARDED_TEXTURES["stone"])
