class_name ToolIcons
## Ícones dos itens e da espada, os botões redondos do controle e a etiqueta da letra
## de um botão.
##
## Há dois tamanhos de ícone: o pequeno, dos botões e do contador de chaves, e
## o grande, do menu de itens e do que sai do baú. A chave grande é a caveira
## dourada de haste vermelha, a cor da porta do chefe, e a espada travada é a
## espada com a lâmina magenta.
##
## As melhorias (chama forte e mola forte) usam o ícone da ferramenta comum com
## o selo x2 no canto, pedido de Marcelo em 2026-11-08. A bomba forte é vermelha também no
## ícone, como a que cai no chão.

const SMALL := preload("res://art/icons_small.res")
const LARGE := preload("res://art/icons.res")
const PADS := preload("res://art/pads.res")
const TAG := preload("res://art/ui_tag.res")
## Do meio da etiqueta à base da letra.
const LETTER_BASE := 4.0
const CLIPS := {
	Item.Id.BOMB: &"bomb",
	Item.Id.STRONG_BOMB: &"strong_bomb",
	Item.Id.FIRE: &"fire",
	Item.Id.STRONG_FIRE: &"fire",
	Item.Id.SPRING: &"spring",
	Item.Id.STRONG_SPRING: &"spring",
	Item.Id.STRONG_SWORD: &"sword",
	Item.Id.FAN: &"fan",
	Item.Id.HEART: &"heart",
	Item.Id.KEY: &"key",
	Item.Id.BOSS_KEY: &"boss_key",
	Item.Id.BOOMERANG: &"boomerang",
	Item.Id.EARS: &"ears",
	Item.Id.LEASH: &"leash",
	Item.Id.FUSION: &"fusion",
}
const UPGRADES := [
	Item.Id.STRONG_FIRE, Item.Id.STRONG_SPRING, Item.Id.STRONG_BOMB, Item.Id.STRONG_SWORD
]


## Desenha o ícone do item centrado em center, com o selo x2 nas melhorias. Só
## pode ser chamado dentro do _draw de um canvas.
static func draw(
	canvas: CanvasItem, id: int, center: Vector2, tint := Color.WHITE, sheet := SMALL
) -> void:
	if CLIPS.has(id):
		_draw_clip(canvas, sheet, CLIPS[id], center, tint)
	if id in UPGRADES:
		_draw_clip(canvas, sheet, &"x2", center, tint)


## Desenha a espada centrada em center, travada ou não.
static func draw_sword(canvas: CanvasItem, center: Vector2, locked := false) -> void:
	_draw_clip(canvas, SMALL, &"sword_locked" if locked else &"sword", center)


## Desenha o sinal de um resultado, o cronômetro, a ampulheta ou o baú, centrado em center.
static func draw_result(canvas: CanvasItem, clip: StringName, center: Vector2) -> void:
	_draw_clip(canvas, SMALL, clip, center)


## Botão redondo do controle: ready com item, held apertado, empty sem nada, e
## spent, o véu de quando as cargas acabam.
static func draw_pad(canvas: CanvasItem, kind: StringName, center: Vector2) -> void:
	_draw_clip(canvas, PADS, kind, center)


## Etiqueta redonda com a letra de um botão, centrada em center.
static func draw_letter(canvas: CanvasItem, letter: String, center: Vector2) -> void:
	var size := TAG.get_size()
	var corner := ArtTexture.snap(center - size / 2.0)
	canvas.draw_texture(TAG, corner)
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
