class_name HurtFloor
extends Node2D
## Chão que machuca: as casas "ж" do mapa (MapLegend.HURT_FLOOR). Espinheiro nas ruínas e cama de
## pregos nos outros temas (pedido de Marcelo em 2026-12-26, desenhos aprovados por ele no mesmo
## dia). Anda-se por cima perdendo vida: a cada pisada tira DAMAGE, e a invencibilidade de depois
## do dano dá o passo, então quem atravessa depressa perde menos. No ar, no pulo ou no voo, não
## fere, e o vento do ventilador pode jogar o Giorgino em cima dele, no lugar do buraco.
##
## Cada grupo de casas vizinhas é um retângulo, com um desenho inteiro, do tamanho dele, feito por
## tools/pixel/hurt_floor.py (hurt_<tipo>_<colunas>x<linhas>). Um só nó cuida de todos os trechos
## do capítulo, logo acima do chão das salas, como o gelo (mechanics/ice_field.gd).

const DAMAGE := 1
## A margem de cada desenho em volta das casas, em pixels de arte, igual à de
## tools/pixel/hurt_floor.py (MARGINS).
const MARGINS := {&"nails": 9, &"briar": 24}
## Temas de floresta, com o espinheiro. Nos outros, a cama de pregos.
const BRIAR_THEMES: Array[String] = ["moss"]
## O som de cada tipo, por cima do ganido do dano: diz de onde veio a dor.
const SOUNDS := {&"nails": &"nail_prick", &"briar": &"thorn_prick"}

## Casas do chão que machuca, as chaves de um dicionário de Vector2i.
var cells := {}
## Cada trecho, pelo retângulo em casas: o desenho dele, ou null se faltar.
var _patches: Dictionary[Rect2i, Texture2D] = {}
var _kinds: Dictionary[Rect2i, StringName] = {}


## Junta as casas em trechos e carrega o desenho de cada um. view diz o tema de cada casa.
func build(view: MapView) -> void:
	var left := cells.duplicate()
	while not left.is_empty():
		var first: Vector2i = left.keys()[0]
		var group := ChapterMap.spread(first, func(cell: Vector2i) -> bool: return left.has(cell))
		var place := Rect2i(first, Vector2i.ONE)
		for cell: Vector2i in group:
			left.erase(cell)
			place = place.merge(Rect2i(cell, Vector2i.ONE))
		var kind := kind_of(view.theme_of(first).name)
		var path := "res://art/hurt_%s_%dx%d.res" % [kind, place.size.x, place.size.y]
		_kinds[place] = kind
		_patches[place] = load(path) if ResourceLoader.exists(path) else null
		if not _patches[place]:
			push_warning("chão que machuca sem desenho: %s" % path)
	queue_redraw()


static func kind_of(theme: String) -> StringName:
	return &"briar" if theme in BRIAR_THEMES else &"nails"


## Verdadeiro na casa do chão que machuca.
func hurts(cell: Vector2i) -> bool:
	return cells.has(cell)


func _physics_process(_delta: float) -> void:
	var player := Player.find(get_tree())
	if not player or player.is_floating() or player.is_dead():
		return
	var cell := ChapterMap.cell_of(player.global_position)
	if not cells.has(cell):
		return
	var before := player.health
	player.take_hit(DAMAGE, Vector2.ZERO)
	if player.health < before:
		Sfx.play(SOUNDS[kind_at(cell)], player)


## O tipo do trecho que tem a casa.
func kind_at(cell: Vector2i) -> StringName:
	for place: Rect2i in _kinds:
		if place.has_point(cell):
			return _kinds[place]
	return &"nails"


func _draw() -> void:
	for place: Rect2i in _patches:
		var texture := _patches[place]
		if texture:
			var margin := Vector2.ONE * float(MARGINS[_kinds[place]]) * ArtTexture.PIXEL
			draw_texture(texture, Vector2(place.position * ChapterMap.TILE) - margin)
