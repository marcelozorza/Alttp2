class_name Scenery
extends Node2D
## Chão do mundo de chegada e os objetos em cima dele. O chão é uma imagem só,
## com a mata fechada e as sombras já pintadas e a água viva por shader. As
## árvores, moitas e pedras que podem ficar na frente de um personagem são
## nós na camada dos personagens, ordenados pelo pé, e as plantas da relva
## também. Todas saem de duas folhas, então o mundo inteiro cabe em poucos
## pedidos de desenho.
##
## O vento balança a folhagem, e as plantas da relva se abrem para quem passa
## por elas (world/overworld/sway.gdshader). As moitas (world/overworld/bush.gd) e o
## trigo (world/overworld/wheat.gd) se atravessam.
##
## O sol também já está pintado no chão, com a sombra de tudo o que está de pé.
## O mapa dela (SHADE) escurece as plantas que nasceram nela, e quem passa.

const GROUND := preload("res://art/world_ground.res")
const RAMP := preload("res://art/water_ramp.res")
const TREES := preload("res://art/world_trees.res")
const PROPS := preload("res://art/world_props.res")
const FLAME := preload("res://art/campfire_flame.res")
const MIST := preload("res://art/cascade_mist.res")
const SHADE := preload("res://art/world_shade.res")
const BURROW := preload("res://art/den_burrow.res")
## O chão em que a pata marca: a transparência diz qual dos SOILS é, do primeiro ao
## último em partes iguais (tools/pixel/world/place.py).
const SOIL := preload("res://art/world_soil.res")
const SOILS: Array[StringName] = [PawPrints.NONE, &"dirt", &"snow", &"ash", &"sand"]
## Do canto do desenho da toca do coelho à porta dela, no pé do barranco.
const BURROW_DOOR := Vector2(14.0, 14.0)
## Meio do pé da cascata, onde a névoa nasce.
const CASCADE_FOOT := Vector2(992.0, 434.0)
## Do alto do barranco ao que a água reflete dele, em pixels.
const BANK := 10.0
## Quanto o chão passa das bordas do mundo, em pixels.
const OVERHANG := 8.0
## Objetos duros, que o vento não balança.
const STIFF: Array[String] = ["rock", "column", "sign", "fence", "lantern", "ore", "campfire"]
## Casas que um prédio ocupa atrás da porta dele.
const BUILDING_DEPTH := 2

## Quanto balança cada pixel de altura: as árvores, pouco, e as plantas da
## relva, que são baixas, bem mais.
const TREE_SWAY := 0.012
const PLANT_SWAY := 0.075

## Materiais do vento, um para todas as árvores e outro para toda a relva.
var _wind := _sway(TREE_SWAY)
var _breeze := _sway(PLANT_SWAY)
## O das folhas da frente de uma moita, que cobrem o Giorgino só até o peito.
var _brush := _sway(TREE_SWAY)
var _wheat := _sway(TREE_SWAY)
## A água por cima dos peixes.
var _surface := ShaderMaterial.new()
var _soil := SOIL.get_image()


func _ready() -> void:
	var water := ShaderMaterial.new()
	water.shader = preload("res://world/overworld/ground.gdshader")
	water.set_shader_parameter(&"ramp", RAMP)
	material = water
	_loop(self, MIST, &"rise", CASCADE_FOOT)
	_surface.shader = preload("res://world/overworld/fish.gdshader")
	_surface.set_shader_parameter(&"ground", GROUND)
	for entry: Array in WorldLayout.SHOALS:
		var shoal := Shoal.of(entry[0], entry[1], entry[2])
		shoal.material = _surface
		add_child(shoal)
	var mirror := Mirror.new()
	mirror.on_water(GROUND, BANK)
	add_child(mirror)
	var trail := PawPrints.new()
	trail.soil_at = _soil_at
	add_child(trail)
	_breeze.set_shader_parameter(&"shade", SHADE)
	_breeze.set_shader_parameter(&"area", GROUND.get_size())
	_breeze.set_shader_parameter(&"dark", Lighting.SUNLESS)


func _physics_process(_delta: float) -> void:
	var tick := float(Clock.tick)
	for look: ShaderMaterial in [material, _surface, _wind, _breeze, _brush, _wheat]:
		look.set_shader_parameter(&"ticks", tick)
	var player := Player.find(get_tree())
	if player:
		_breeze.set_shader_parameter(&"walker", player.global_position)
		_brush.set_shader_parameter(&"cut", player.global_position.y - Bush.COVERS)


## O chão passa um pouco das bordas do mundo, com a cor delas, para quando a tela
## treme.
func _draw() -> void:
	var place := Rect2(Vector2.ZERO, GROUND.get_size()).grow(OVERHANG)
	draw_texture_rect_region(GROUND, place, place)


func _soil_at(point: Vector2) -> StringName:
	var part := point / GROUND.get_size() * Vector2(_soil.get_size())
	return SOILS[roundi(_soil.get_pixelv(part).a * (SOILS.size() - 1))]


## Põe os objetos, as plantas e os bichos de WorldLayout na camada dos personagens.
func plant(layer: Node2D) -> void:
	var field := Wheat.new(_wheat)
	add_child(field)
	for entry: Array in WorldLayout.OBJECTS:
		var clip := StringName(entry[0] as String)
		var sprite := _add(layer, clip, Vector2(entry[1], entry[2]))
		if not STIFF.any(func(kind: String) -> bool: return clip.begins_with(kind)):
			sprite.material = _wind
		if sprite is Bush:
			(sprite as Bush).split(_wind, _brush)
		elif clip.begins_with(Wheat.CLIPS):
			field.take(sprite)
		if clip == &"campfire":
			_light_fire(sprite)
		elif clip == &"lantern_post":
			Lighting.add(sprite, 80.0, Lighting.FIRE, 0.10, Vector2(10.0, -20.0))
	for entry: Array in WorldLayout.PLANTS:
		for at: Vector2 in _points(entry):
			_add(layer, StringName(entry[0] as String), at).material = _breeze
	for flock: Array in WorldLayout.FLOCKS:
		Flock.settle(layer, flock[0], flock[1], flock[2])
	for entry: Array in WorldLayout.CRITTERS:
		_settle(layer, entry[0], _points(entry))


## As casas de moita e de trigo, que não barram ninguém. O trigo atrás do moinho fica de fora,
## porque ali está o prédio.
static func soft_cells(map: ChapterMap) -> Dictionary[Vector2i, bool]:
	var cells: Dictionary[Vector2i, bool] = {}
	for entry: Array in WorldLayout.OBJECTS:
		var clip := entry[0] as String
		var foot := Vector2(entry[1], entry[2])
		if clip.begins_with(Bush.CLIPS):
			cells[ChapterMap.cell_of(foot)] = true
		elif clip.begins_with(Wheat.CLIPS) and not _is_building(map, Wheat.cell_of(foot)):
			cells[Wheat.cell_of(foot)] = true
	return cells


## Verdadeiro na casa logo atrás da porta de uma dungeon.
static func _is_building(map: ChapterMap, cell: Vector2i) -> bool:
	for i: int in range(1, BUILDING_DEPTH + 1):
		if map.tile(cell + Vector2i.DOWN * i).is_valid_int():
			return true
	return false


## Põe um bicho do chão, que mora no primeiro dos pontos, e a toca do coelho.
func _settle(layer: Node2D, kind: String, haunts: Array[Vector2]) -> void:
	var door: Vector2 = haunts.pop_front()
	layer.add_child(Critter.of(kind, door, haunts))
	if kind.begins_with("rabbit"):
		var burrow := Sprite2D.new()
		burrow.texture = BURROW
		burrow.centered = false
		burrow.position = door - BURROW_DOOR
		add_child(burrow)


func _add(layer: Node2D, clip: StringName, at: Vector2) -> Sprite2D:
	var sheet: SpriteSheet = TREES if TREES.clips.has(clip) else PROPS
	var sprite := Bush.new() if clip.begins_with(Bush.CLIPS) else Sprite2D.new()
	sheet.apply(sprite, sheet.frame(clip, 0))
	sprite.position = at
	layer.add_child(sprite)
	return sprite


## Os pontos de uma linha de WorldLayout: o nome e, depois, x e y alternados.
static func _points(entry: Array) -> Array[Vector2]:
	var points: Array[Vector2] = []
	for i: int in range(1, entry.size(), 2):
		points.append(Vector2(entry[i], entry[i + 1]))
	return points


static func _sway(strength: float) -> ShaderMaterial:
	var result := ShaderMaterial.new()
	result.shader = preload("res://world/overworld/sway.gdshader")
	result.set_shader_parameter(&"strength", strength)
	return result


static func _loop(parent: Node2D, sheet: SpriteSheet, clip: StringName, at: Vector2) -> void:
	var loops := Loops.of(sheet, [at])
	loops.clip = clip
	parent.add_child(loops)


func _light_fire(fire: Sprite2D) -> void:
	_loop(fire, FLAME, &"burn", Vector2(0.0, -2.0))
	Lighting.add(fire, 120.0, Lighting.FIRE, 0.2, Vector2(0.0, -12.0))
