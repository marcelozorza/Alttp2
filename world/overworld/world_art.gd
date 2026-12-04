class_name WorldArt
extends Node2D
## Desenho do mundo de chegada (redesenho de 2026-12-04, pela referência de
## Marcelo): o chão inteiro numa imagem só e, por cima, os objetos de
## WorldLayout (árvores, pedras, ruínas, a caverna), desenhados uma vez em
## ordem do pé. Fica abaixo dos personagens. Os objetos que passam na frente
## de alguém são redesenhados por cima dele pelo WorldFront.
##
## Um nó só para o mundo inteiro, em vez de um nó por árvore, porque são
## centenas de objetos e o desenho deles não muda.

const GROUND := preload("res://world/overworld/ground.png")

## Desenho de cada objeto, na ordem de WorldLayout.SPRITES.
static var textures: Array[Texture2D] = []


static func load_textures() -> void:
	if not textures.is_empty():
		return
	for sprite: String in WorldLayout.SPRITES:
		textures.append(load("res://art/%s.svg" % sprite) as Texture2D)


## Retângulo de um objeto de WorldLayout.OBJECTS, em pixels.
static func object_rect(entry: Array) -> Rect2:
	var texture := textures[entry[0]]
	return Rect2(Vector2(entry[1], entry[2]), texture.get_size())


func _ready() -> void:
	load_textures()
	queue_redraw()


func _draw() -> void:
	draw_texture(GROUND, Vector2.ZERO)
	for entry: Array in WorldLayout.OBJECTS:
		draw_texture(textures[entry[0]], Vector2(entry[1], entry[2]))
