class_name SpriteSheet
extends Resource
## Folha de quadros de um personagem ou efeito: uma textura só, com todos os
## quadros do mesmo tamanho, e as sequências pelo nome.
##
## Quem tem direção usa nomes terminados em _down, _up e _side. O de lado olha
## para a direita, e o jogo espelha para a esquerda. Todo tempo é contado em
## ticks do jogo (Clock.tick).
##
## Os arquivos saem de art/source por tools/build_art.gd. As medidas ficam em
## pixels do mundo.

@export var texture: Texture2D
## Tamanho de um quadro.
@export var cell := Vector2.ZERO
## Onde fica a origem do nó dentro do quadro.
@export var foot := Vector2.ZERO
@export var columns := 1
## Por sequência: primeiro quadro, quantos quadros, ticks de cada um e se
## repete (1) ou para no último (0).
@export var clips := {}
## Parte pintada de cada quadro, a partir da origem do nó. Vem medida da
## montagem, para o jogo não ler a imagem de volta da placa de vídeo.
@export var painted: Array[Rect2] = []

## Parte pintada de cada sequência inteira, medida na primeira vez.
var _clip_bounds := {}


## Nome da sequência para onde o personagem olha. Quem não tem aquela direção
## usa a de frente, e quem não tem direção nenhuma, o nome puro.
func clip_for(name: StringName, look: Vector2) -> StringName:
	var side := &"_down"
	if absf(look.x) > absf(look.y):
		side = &"_side"
	elif look.y < 0.0:
		side = &"_up"
	for option: StringName in [StringName(name + side), StringName(name + &"_down")]:
		if clips.has(option):
			return option
	return name


## Quadro de uma sequência depois de tantos ticks do começo dela.
func frame(clip: StringName, elapsed: int) -> int:
	var data: PackedInt32Array = clips[clip]
	var step := maxi(elapsed, 0) / data[2]
	var count := data[1]
	return data[0] + (step % count if data[3] else mini(step, count - 1))


## Ticks que a sequência leva do começo ao fim.
func duration(clip: StringName) -> int:
	var data: PackedInt32Array = clips[clip]
	return data[1] * data[2]


func region(index: int) -> Rect2:
	return Rect2(Vector2(index % columns, index / columns) * cell, cell)


## Parte pintada do quadro, a partir da origem, já espelhada se for o caso.
func bounds(index: int, flipped := false) -> Rect2:
	var rect := painted[index]
	if flipped:
		rect.position.x = -rect.end.x
	return rect


## Parte pintada da sequência toda, a partir da origem. Não treme com os
## passos, como a de um quadro só.
func clip_bounds(clip: StringName, flipped := false) -> Rect2:
	if not _clip_bounds.has(clip):
		var data: PackedInt32Array = clips[clip]
		var all := painted[data[0]]
		for index: int in range(data[0] + 1, data[0] + data[1]):
			all = all.merge(painted[index])
		_clip_bounds[clip] = all
	var rect: Rect2 = _clip_bounds[clip]
	if flipped:
		rect.position.x = -rect.end.x
	return rect


## Desenha um quadro com a origem dele em at. Só vale dentro do _draw.
func draw(
	canvas: CanvasItem, index: int, at := Vector2.ZERO, flipped := false, tint := Color.WHITE
) -> void:
	var target := Rect2(at - foot, cell)
	if flipped:
		target = Rect2(at + Vector2(foot.x - cell.x, -foot.y), Vector2(-cell.x, cell.y))
	canvas.draw_texture_rect_region(texture, target, region(index), tint)


## Põe o quadro num Sprite2D, com a origem dele sobre a do nó.
func apply(sprite: Sprite2D, index: int, flipped := false) -> void:
	sprite.texture = texture
	sprite.region_enabled = true
	sprite.region_rect = region(index)
	sprite.centered = false
	sprite.flip_h = flipped
	sprite.offset = Vector2(foot.x - cell.x if flipped else -foot.x, -foot.y)
