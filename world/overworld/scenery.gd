class_name Scenery
extends Node2D
## Chão do mundo de chegada e os objetos em cima dele. O chão é uma imagem só,
## com a mata fechada e as sombras já pintadas e a água viva por shader. As
## árvores, moitas e pedras que podem ficar na frente de um personagem são
## nós na camada dos personagens, ordenados pelo pé. Todas saem de duas
## folhas, então o mundo inteiro cabe em poucos pedidos de desenho.

const GROUND := preload("res://art/world_ground.res")
const RAMP := preload("res://art/water_ramp.res")
const TREES := preload("res://art/world_trees.res")
const PROPS := preload("res://art/world_props.res")
const FLAME := preload("res://art/brazier_flame.res")
const FLAME_LIGHT := Color("#ff942a")
## Objetos duros, que o vento não balança.
const STIFF: Array[String] = ["rock", "column", "sign", "fence", "lantern", "ore", "campfire"]

## Material do vento, igual para todas as plantas.
var _wind := ShaderMaterial.new()


func _ready() -> void:
	var water := ShaderMaterial.new()
	water.shader = preload("res://world/overworld/ground.gdshader")
	water.set_shader_parameter(&"ramp", RAMP)
	material = water
	_wind.shader = preload("res://world/overworld/sway.gdshader")


func _physics_process(_delta: float) -> void:
	var tick := float(Clock.tick)
	(material as ShaderMaterial).set_shader_parameter(&"ticks", tick)
	_wind.set_shader_parameter(&"ticks", tick)


func _draw() -> void:
	draw_texture(GROUND, Vector2.ZERO)


## Põe os objetos de WorldLayout na camada dos personagens.
func plant(layer: Node2D) -> void:
	for entry: Array in WorldLayout.OBJECTS:
		var clip := StringName(entry[0] as String)
		var sheet: SpriteSheet = TREES if TREES.clips.has(clip) else PROPS
		var sprite := Sprite2D.new()
		sheet.apply(sprite, sheet.frame(clip, 0))
		sprite.position = Vector2(entry[1], entry[2])
		if not STIFF.any(func(kind: String) -> bool: return clip.begins_with(kind)):
			sprite.material = _wind
		layer.add_child(sprite)
		if clip == &"campfire":
			_light_fire(sprite)
		elif clip == &"lantern_post":
			Lighting.add(sprite, 80.0, FLAME_LIGHT, 0.10, Vector2(10.0, -20.0))


func _light_fire(fire: Sprite2D) -> void:
	var flames := Flames.new()
	flames.sheet = FLAME
	flames.clip = &"big"
	flames.positions = [Vector2(0.0, -2.0)]
	fire.add_child(flames)
	Lighting.add(fire, 120.0, FLAME_LIGHT, 0.2, Vector2(0.0, -12.0))
