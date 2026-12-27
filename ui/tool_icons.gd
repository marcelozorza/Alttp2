class_name ToolIcons
## Ícones dos itens e da espada, os botões do controle e a etiqueta da letra de um
## botão. O L e o R têm a forma dos botões de ombro (pedido de Marcelo em 2026-12-26).
##
## Há três tamanhos de ícone: o pequeno, dos botões redondos e do contador de chaves, o
## miúdo, que cabe no L e no R, e o grande, do menu de itens e do que sai do baú. A chave
## grande é a caveira dourada de haste vermelha, a cor da porta do chefe, e a espada travada
## é a espada com a lâmina magenta.
##
## As melhorias levam o selo x2 ou x3 no canto, pedido de Marcelo em 2026-11-08. O ícone é o da
## ferramenta comum, menos onde o desenho explica o que mudou: a bomba forte é vermelha, como a
## que cai no chão, as Orelhas x2 têm o dobro do tamanho, o Fogo x3 tem três línguas, e a Bomba
## x3 é a própria bazuca (2026-12-27).

const SMALL := preload("res://art/icons_small.res")
const TINY := preload("res://art/icons_tiny.res")
const LARGE := preload("res://art/icons.res")
const PADS := preload("res://art/pads.res")
const SHOULDERS := preload("res://art/shoulders.res")
const TAG := preload("res://art/ui_tag.res")
const SHOULDER_TAGS := {
	"L": preload("res://art/ui_tag_l.res"),
	"R": preload("res://art/ui_tag_r.res"),
}
## Do meio de cada botão de ombro ao do rebaixo em que fica o ícone.
const WELLS := {
	"L": Vector2(8.0, 0.0) * ArtTexture.PIXEL,
	"R": Vector2(-8.0, 0.0) * ArtTexture.PIXEL,
}
## Do meio da etiqueta à base da letra.
const LETTER_BASE := 4.0
const CLIPS := {
	Item.Id.BOMB: &"bomb",
	Item.Id.STRONG_BOMB: &"strong_bomb",
	Item.Id.FIRE: &"fire",
	Item.Id.STRONG_FIRE: &"fire",
	Item.Id.SPRING: &"spring",
	Item.Id.STRONG_SPRING: &"spring",
	Item.Id.STRONG_SWORD: &"strong_sword",
	Item.Id.FIERCE_SWORD: &"fierce_sword",
	Item.Id.FAN: &"fan",
	Item.Id.HEART: &"heart",
	Item.Id.KEY: &"key",
	Item.Id.BOSS_KEY: &"boss_key",
	Item.Id.BOOMERANG: &"frisbee",
	Item.Id.EARS: &"ears",
	Item.Id.LEASH: &"leash",
	Item.Id.STRONG_EARS: &"strong_ears",
	Item.Id.FIERCE_FIRE: &"fierce_fire",
	Item.Id.HEAVY_BOMB: &"bazooka",
}
## O selo de cada melhoria.
const SEALS := {
	Item.Id.STRONG_FIRE: &"x2",
	Item.Id.STRONG_SPRING: &"x2",
	Item.Id.STRONG_BOMB: &"x2",
	Item.Id.STRONG_SWORD: &"x2",
	Item.Id.STRONG_EARS: &"x2",
	Item.Id.FIERCE_FIRE: &"x3",
	Item.Id.HEAVY_BOMB: &"x3",
	Item.Id.FIERCE_SWORD: &"x3",
}


## Desenha o ícone do item centrado em center, com o selo x2 ou x3 nas melhorias. Só
## pode ser chamado dentro do _draw de um canvas.
static func draw(
	canvas: CanvasItem, id: int, center: Vector2, tint := Color.WHITE, sheet := SMALL
) -> void:
	if CLIPS.has(id):
		_draw_clip(canvas, sheet, CLIPS[id], center, tint)
	if SEALS.has(id):
		_draw_clip(canvas, sheet, SEALS[id], center, tint)


## Desenha a espada centrada em center, travada ou não.
static func draw_sword(canvas: CanvasItem, center: Vector2, locked := false) -> void:
	_draw_clip(canvas, SMALL, &"sword_locked" if locked else &"sword", center)


## Desenha o sinal de um resultado, o cronômetro, a ampulheta ou o baú, centrado em center.
static func draw_result(canvas: CanvasItem, clip: StringName, center: Vector2) -> void:
	_draw_clip(canvas, SMALL, clip, center)


## Botão do controle: ready com item, held apertado, empty sem nada, e spent, o véu de quando
## as cargas acabam. O L e o R levam a letra deles gravada, e os outros são redondos e lisos.
static func draw_button(
	canvas: CanvasItem, letter: String, kind: StringName, center: Vector2
) -> void:
	if WELLS.has(letter):
		_draw_clip(canvas, SHOULDERS, StringName("%s_%s" % [letter.to_lower(), kind]), center)
	else:
		_draw_clip(canvas, PADS, kind, center)


## O ícone do item no botão centrado em center, do tamanho que cabe nele.
static func draw_on_button(canvas: CanvasItem, letter: String, id: int, center: Vector2) -> void:
	if WELLS.has(letter):
		draw(canvas, id, center + WELLS[letter], Color.WHITE, TINY)
	else:
		draw(canvas, id, center)


## Etiqueta com a letra de um botão, na forma dele, centrada em center.
static func draw_letter(canvas: CanvasItem, letter: String, center: Vector2) -> void:
	var tag: Texture2D = SHOULDER_TAGS.get(letter, TAG)
	var size := tag.get_size()
	var corner := ArtTexture.snap(center - size / 2.0)
	canvas.draw_texture(tag, corner)
	canvas.draw_string(
		Fonts.SMALL,
		corner + Vector2(0.0, size.y / 2.0 + LETTER_BASE),
		letter,
		HORIZONTAL_ALIGNMENT_CENTER,
		size.x,
		Fonts.SMALL_SIZE,
		MenuKit.FOCUS
	)


static func _draw_clip(
	canvas: CanvasItem, sheet: SpriteSheet, clip: StringName, center: Vector2, tint := Color.WHITE
) -> void:
	sheet.draw(canvas, sheet.frame(clip, 0), ArtTexture.pixel(center), false, tint)
