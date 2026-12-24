class_name BlockArt
## Desenho comum dos bloqueios de parede: a folha tem uma sequência por tamanho em casas
## ("2x1"), com a origem no meio da base da área fechada. Também guarda o que todo bloqueio
## usa: a sombra no chão, a poeira e o tremor do golpe errado.

## Ticks em que um bloqueio treme ao receber um golpe que não o afeta.
const SHAKE_TICKS := 8
## Faixas da sombra no chão ao sul: altura e força de cada uma.
const SHADOW_BANDS: Array[Vector2] = [Vector2(4.0, 0.34), Vector2(2.0, 0.2), Vector2(2.0, 0.1)]


## Deslocamento do tremor, contado do tick do golpe. Zero depois do tremor.
static func shake_offset(shake_tick: int) -> Vector2:
	var elapsed := Clock.tick - shake_tick
	if elapsed < 0 or elapsed >= SHAKE_TICKS:
		return Vector2.ZERO
	return Vector2(2.0 if posmod(elapsed, 4) < 2 else -2.0, 0.0)


## Desenha o bloqueio de size pixels com o canto em offset. height, de 0 a 1,
## é quanto dele está para fora do chão: o resto afundou. prefix escolhe outra
## série de tamanhos da mesma folha, e step, o quadro da sequência.
static func draw(
	canvas: CanvasItem,
	sheet: SpriteSheet,
	size: Vector2,
	offset := Vector2.ZERO,
	height := 1.0,
	prefix := "",
	step := 0
) -> void:
	if height <= 0.0:
		return
	var tiles := Vector2i(size / ChapterMap.TILE)
	var piece := _piece(sheet, tiles, prefix)
	var part := Vector2(piece * ChapterMap.TILE)
	for y: int in range(0, tiles.y, piece.y):
		for x: int in range(0, tiles.x, piece.x):
			var foot := offset + Vector2(x, y) * ChapterMap.TILE + Vector2(part.x / 2.0, part.y)
			_draw_piece(canvas, sheet, _clip(piece, prefix), foot, minf(height, 1.0), step)


## Poeira rasteira, da cor do piso, que a base levanta quando o bloqueio afunda
## ou bate no chão, uma por casa de largura. corner é o canto do bloqueio a
## partir da origem.
static func raise_dust(block: Node2D, size: Vector2, corner := Vector2.ZERO) -> void:
	var tile := float(ChapterMap.TILE)
	for column: int in int(size.x / tile):
		var foot := block.global_position + corner + Vector2((column + 0.5) * tile, size.y)
		OneShot.spawn(block, Chapter.theme_under(block, foot).rubble, &"low", foot)


## Sombra curta no chão logo ao sul, a mesma para todo bloqueio de pé.
static func draw_shadow(canvas: CanvasItem, size: Vector2, stretch := 1.0) -> void:
	var y := size.y
	for band: Vector2 in SHADOW_BANDS:
		var tall := band.x * stretch
		canvas.draw_rect(Rect2(0.0, y, size.x, tall), Color(0.03, 0.02, 0.07, band.y))
		y += tall


static func _clip(tiles: Vector2i, prefix: String) -> StringName:
	return StringName("%s%dx%d" % [prefix, tiles.x, tiles.y])


## O maior desenho da folha que cabe na área em pedaços iguais. As dungeons só
## usam tamanhos que têm desenho próprio. O resto é para o editor.
static func _piece(sheet: SpriteSheet, tiles: Vector2i, prefix: String) -> Vector2i:
	for option: Vector2i in [tiles, Vector2i(2, tiles.y), Vector2i(1, tiles.y), Vector2i(2, 1)]:
		var fits := tiles.x % option.x == 0 and tiles.y % option.y == 0
		if fits and sheet.clips.has(_clip(option, prefix)):
			return option
	return Vector2i.ONE


static func _draw_piece(
	canvas: CanvasItem,
	sheet: SpriteSheet,
	clip: StringName,
	foot: Vector2,
	height: float,
	step: int
) -> void:
	var index := sheet.frame(clip, 0) + step
	if height >= 1.0:
		sheet.draw(canvas, index, foot)
	else:
		sheet.draw_sunk(canvas, index, foot, height)
