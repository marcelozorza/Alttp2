class_name SpriteSheet
extends Resource
## Folha de quadros de um personagem ou efeito: uma textura só e as sequências
## pelo nome. A textura traz só a parte pintada de cada quadro, encostada nas
## outras, e quadros iguais dividem o mesmo pedaço.
##
## Quem tem direção usa nomes terminados em _down, _up e _side. O de lado olha
## para a direita, e o jogo espelha para a esquerda. Todo tempo é contado em
## ticks do jogo (Clock.tick).
##
## Os arquivos saem de art/source por tools/build_art.gd. As medidas ficam em
## pixels do mundo.

const SIDES: Array[String] = ["_down", "_side", "_up"]
## O que falta de uma sequência que só acaba por algo de fora.
const ENDLESS := 1 << 30
## Quanto o tamanho pesa na escolha do quadro, em relação ao momento. Quem sobe um degrau no
## meio do pulo volta ao tamanho do chão com o pulo pela metade.
const SIZE_WEIGHT := 1.25

@export var texture: Texture2D
## Tamanho do quadro inteiro, com a folga em volta.
@export var cell := Vector2.ZERO
## Por sequência: primeiro quadro, quantos quadros, ticks de cada um e se
## repete (1) ou para no último (0). Quem tem passagens traz ainda o primeiro
## quadro, quantos são e os ticks de cada um, da entrada e depois da saída.
@export var clips := {}
## Parte pintada de cada quadro, a partir da origem do nó.
@export var painted: Array[Rect2] = []
## Onde essa parte está na textura.
@export var regions: Array[Rect2] = []
## Só de quem tem direção, por sequência: a beira da esquerda e a da direita da quarta
## parte de baixo do corpo, que é onde ele pisa, a partir da origem.
@export var stances := {}
## Só de quem é desenhado em vários tamanhos, por sequência: o momento em que cada quadro
## aparece (x), de 0 a 1, e o tamanho dele (y).
@export var sizes := {}

## De cada sequência, medidos na primeira vez: o nome dela em cada um dos SIDES,
## a parte pintada dela inteira e a linha do chão.
var _sided := {}
var _clip_bounds := {}
var _footings := {}


## Nome da sequência para onde o personagem olha. Quem não tem aquela direção
## usa a de frente, e quem não tem direção nenhuma, o nome puro.
func clip_for(name: StringName, look: Vector2) -> StringName:
	if not _sided.has(name):
		_sided[name] = SIDES.map(_clip_on_side.bind(name))
	var side := 0
	if absf(look.x) > absf(look.y):
		side = 1
	elif look.y < 0.0:
		side = 2
	return _sided[name][side]


func _clip_on_side(side: String, name: StringName) -> StringName:
	for option: StringName in [StringName(name + side), StringName(name + SIDES[0])]:
		if clips.has(option):
			return option
	return name


## Quadro de uma sequência depois de tantos ticks do começo dela. left são os
## ticks que faltam para outra tomar o lugar, contando este.
##
## Quem tem passagens começa pela entrada, que vem da pose de antes, e nos
## últimos ticks passa a saída, que leva à pose de depois.
func frame(clip: StringName, elapsed: int, left := ENDLESS) -> int:
	var data: PackedInt32Array = clips[clip]
	var late := maxi(elapsed, 0)
	if data.size() > 4:
		var leaving := data[8] * data[9] - maxi(left, 1)
		if leaving >= 0:
			return data[7] + leaving / data[9]
		var entering := data[5] * data[6]
		if late < entering:
			return data[4] + late / data[6]
		late -= entering
	var step := late / data[2]
	var count := data[1]
	return data[0] + (step % count if data[3] else mini(step, count - 1))


## Quadro de uma sequência com vários tamanhos: o mais parecido em momento e tamanho.
func sized_frame(clip: StringName, moment: float, size: float) -> int:
	var chosen := 0
	var least := INF
	var steps: PackedVector2Array = sizes[clip]
	for index: int in steps.size():
		var apart := absf(steps[index].x - moment) + absf(steps[index].y - size) * SIZE_WEIGHT
		if apart < least:
			least = apart
			chosen = index
	return (clips[clip] as PackedInt32Array)[0] + chosen


## Quantos quadros a sequência tem.
func length(clip: StringName) -> int:
	return (clips[clip] as PackedInt32Array)[1]


## Ticks que cada quadro da sequência fica à vista.
func pace(clip: StringName) -> int:
	return (clips[clip] as PackedInt32Array)[2]


## Ticks que a sequência leva do começo ao fim.
func duration(clip: StringName) -> int:
	var data: PackedInt32Array = clips[clip]
	return data[1] * data[2]


## Ticks da sequência com a entrada e a saída.
func span(clip: StringName) -> int:
	return duration(clip) + entrance_ticks(clip) + exit_ticks(clip)


## Ticks da entrada da sequência, que passa antes dela.
func entrance_ticks(clip: StringName) -> int:
	var data: PackedInt32Array = clips.get(clip, PackedInt32Array())
	return data[5] * data[6] if data.size() > 4 else 0


## Ticks da saída da sequência, que passa no fim dela.
func exit_ticks(clip: StringName) -> int:
	var data: PackedInt32Array = clips.get(clip, PackedInt32Array())
	return data[8] * data[9] if data.size() > 4 else 0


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


## Onde o corpo pisa na sequência, da esquerda (x) à direita (y), já espelhado se for o
## caso. Quem não tem direção, como o monte de terra da toupeira, pisa na largura toda.
func stance(clip: StringName, flipped := false) -> Vector2:
	var body := clip_bounds(clip)
	var edges: Vector2 = stances.get(clip, Vector2(body.position.x, body.end.x))
	return Vector2(-edges.y, -edges.x) if flipped else edges


## A linha do chão da sequência, a partir da origem: a base do quadro que menos
## desce. No passo, o pé que vai à frente passa dela.
func footing(clip: StringName) -> float:
	if not _footings.has(clip):
		var data: PackedInt32Array = clips[clip]
		var line := INF
		for index: int in range(data[0], data[0] + data[1]):
			line = minf(line, painted[index].end.y)
		_footings[clip] = line
	return _footings[clip]


## Desenha um quadro com a origem dele em at. Só vale dentro do _draw.
func draw(
	canvas: CanvasItem, index: int, at := Vector2.ZERO, flipped := false, tint := Color.WHITE
) -> void:
	var target := bounds(index, flipped)
	if not target.has_area():
		return
	target.position += at
	if flipped:
		# Largura negativa espelha, e o canto segue sendo o da esquerda.
		target.size.x = -target.size.x
	canvas.draw_texture_rect_region(texture, target, regions[index], tint)


## Desenha só o pedaço do quadro que cai em part, medido a partir da origem.
func draw_part(canvas: CanvasItem, index: int, part: Rect2, tint := Color.WHITE) -> void:
	var target := painted[index].intersection(part)
	if not target.has_area():
		return
	var source := Rect2(target.position - painted[index].position, target.size)
	source.position += regions[index].position
	canvas.draw_texture_rect_region(texture, target, source, tint)


## Desenha um quadro afundando no chão: ele desce, e só aparece o alto dele,
## na fração height da altura.
func draw_sunk(canvas: CanvasItem, index: int, at: Vector2, height: float) -> void:
	var target := painted[index]
	var source := regions[index]
	source.size.y = ArtTexture.snap(Vector2(0.0, target.size.y * height)).y
	if not source.has_area():
		return
	target.position += at + Vector2(0.0, target.size.y - source.size.y)
	target.size = source.size
	canvas.draw_texture_rect_region(texture, target, source)


## Põe o quadro num Sprite2D, com a origem dele sobre a do nó.
func apply(sprite: Sprite2D, index: int, flipped := false) -> void:
	sprite.texture = texture
	sprite.region_enabled = true
	sprite.region_rect = regions[index]
	sprite.centered = false
	sprite.flip_h = flipped
	sprite.offset = bounds(index, flipped).position
