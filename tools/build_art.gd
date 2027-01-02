extends SceneTree
## Monta art/*.res a partir de art/source/*.png, ou confere se estão iguais.
## Roda numa cópia do projeto já importada:
##
##     godot --headless --path . -s res://tools/build_art.gd
##     godot --headless --path . -s res://tools/build_art.gd -- conferir
##
## Os PNGs têm uma vez e meia o tamanho lógico (ArtTexture.DENSITY), então os
## lados são múltiplos de 3.

const SOURCE := "res://art/source"
const OUTPUT := "res://art"
## Pixels vazios entre um quadro e outro na textura, para o desenho ampliado
## não puxar a beirada do vizinho.
const GAP := 2
## A parte de baixo do corpo que diz onde ele pisa.
const STANCE := 0.25

var _problems := 0


func _init() -> void:
	var checking := "conferir" in OS.get_cmdline_user_args()
	var wanted := {}
	for file: String in DirAccess.get_files_at(SOURCE):
		if file.get_extension() == "png":
			wanted[file.get_basename()] = true
			_handle(file.get_basename(), checking)
	for file: String in DirAccess.get_files_at(OUTPUT):
		if file.get_extension() == "res" and not wanted.has(file.get_basename()):
			_complain("%s não tem fonte em art/source" % file)
			if not checking:
				DirAccess.remove_absolute(OUTPUT.path_join(file))
	if checking and _problems > 0:
		print("ARTE: %d diferenças. Rode tools/build_art.gd." % _problems)
		quit(1)
		return
	print("ARTE: %d desenhos em ordem" % wanted.size())
	quit()


func _handle(name: String, checking: bool) -> void:
	var path := ProjectSettings.globalize_path(SOURCE.path_join(name))
	var image := Image.load_from_file(path + ".png")
	image.convert(Image.FORMAT_RGBA8)
	if image.get_width() % 3 or image.get_height() % 3:
		push_error("%s.png tem lado que não é múltiplo de 3" % name)
		_problems += 1
		return
	var made: Resource
	if FileAccess.file_exists(path + ".json"):
		made = _sheet(image, JSON.parse_string(FileAccess.get_file_as_string(path + ".json")))
	else:
		made = ArtTexture.from_image(image, image.get_size() * 2 / 3)
	var output := OUTPUT.path_join(name + ".res")
	if ResourceLoader.exists(output) and _same(load(output), made):
		return
	if checking:
		_complain("%s.res está diferente do PNG" % name)
		return
	ResourceSaver.save(made, output, ResourceSaver.FLAG_COMPRESS)


## Folha de quadros a partir da tabela escrita por tools/pixel/sheet.py, com as
## medidas passadas para pixels do mundo. A textura leva só a parte pintada de
## cada quadro, e os quadros iguais dividem o mesmo pedaço.
func _sheet(source: Image, table: Dictionary) -> SpriteSheet:
	var cell := Vector2i(table["cell"][0], table["cell"][1])
	var foot := Vector2(table["foot"][0], table["foot"][1])
	var columns := int(table["columns"])
	var sheet := SpriteSheet.new()
	sheet.cell = Vector2(cell) / ArtTexture.DENSITY
	for name: String in table["clips"]:
		sheet.clips[StringName(name)] = PackedInt32Array(table["clips"][name] as Array)
	if table["clips"].keys().any(func(name: String) -> bool: return name.ends_with("_down")):
		for name: StringName in sheet.clips:
			sheet.stances[name] = _stance(source, table, sheet.clips[name] as PackedInt32Array)
	for name: String in table.get("sizes", {}):
		var steps: Array = table["sizes"][name]
		sheet.sizes[StringName(name)] = PackedVector2Array(
			steps.map(func(step: Array) -> Vector2: return Vector2(step[0], step[1]))
		)
	# Pedaços diferentes e, por quadro, qual deles é o seu.
	var pieces: Array[Image] = []
	var piece_of: Array[int] = []
	var known := {}
	for box: Array in table["painted"]:
		var index := piece_of.size()
		var rect := Rect2i(box[0], box[1], box[2], box[3])
		var corner := (Vector2(rect.position) - foot) / ArtTexture.DENSITY
		sheet.painted.append(Rect2(corner, Vector2(rect.size) / ArtTexture.DENSITY))
		if not rect.has_area():
			piece_of.append(-1)
			continue
		rect.position += Vector2i(index % columns, index / columns) * cell
		var piece := source.get_region(rect)
		var key := [piece.get_size(), piece.get_data()]
		if not known.has(key):
			known[key] = pieces.size()
			pieces.append(piece)
		piece_of.append(known[key])
	var places := _pack(pieces)
	var size := Vector2i.ZERO
	for i: int in pieces.size():
		size = size.max(places[i] + pieces[i].get_size() + Vector2i(GAP, GAP))
	size = Vector2i(ceili(size.x / 3.0), ceili(size.y / 3.0)) * 3
	var packed := Image.create_empty(size.x, size.y, false, Image.FORMAT_RGBA8)
	for i: int in pieces.size():
		packed.blit_rect(pieces[i], Rect2i(Vector2i.ZERO, pieces[i].get_size()), places[i])
	for piece: int in piece_of:
		if piece < 0:
			sheet.regions.append(Rect2())
			continue
		var rect := Rect2(places[piece], pieces[piece].get_size())
		sheet.regions.append(
			Rect2(rect.position / ArtTexture.DENSITY, rect.size / ArtTexture.DENSITY)
		)
	sheet.texture = ArtTexture.from_image(packed, size * 2 / 3)
	return sheet


## Da beira da esquerda à da direita da parte de baixo de uma sequência.
func _stance(source: Image, table: Dictionary, clip: PackedInt32Array) -> Vector2:
	var cell := Vector2i(table["cell"][0], table["cell"][1])
	var columns := int(table["columns"])
	var frames := range(clip[0], clip[0] + clip[1])
	var body := Rect2i()
	for index: int in frames:
		var box: Array = table["painted"][index]
		var rect := Rect2i(box[0], box[1], box[2], box[3])
		body = body.merge(rect) if body.has_area() else rect
	var band := Rect2i(0, body.end.y, cell.x, 0).grow_side(SIDE_TOP, roundi(body.size.y * STANCE))
	var feet := Rect2i()
	for index: int in frames:
		var at := Vector2i(index % columns, index / columns) * cell
		var rect := source.get_region(Rect2i(at + band.position, band.size)).get_used_rect()
		if rect.has_area():
			feet = feet.merge(rect) if feet.has_area() else rect
	return (
		(Vector2(feet.position.x, feet.end.x) - Vector2.ONE * table["foot"][0]) / ArtTexture.DENSITY
	)


## Lugar de cada pedaço na textura: em prateleiras, do mais alto para o mais
## baixo, numa placa perto do quadrado.
func _pack(pieces: Array[Image]) -> Array[Vector2i]:
	var order := range(pieces.size())
	order.sort_custom(
		func(a: int, b: int) -> bool:
			var first := pieces[a].get_size()
			var second := pieces[b].get_size()
			if first.y != second.y:
				return first.y > second.y
			return first.x > second.x if first.x != second.x else a < b
	)
	var area := 0
	var widest := 0
	for piece: Image in pieces:
		area += (piece.get_width() + GAP) * (piece.get_height() + GAP)
		widest = maxi(widest, piece.get_width() + GAP * 2)
	var limit := maxi(widest, ceili(sqrt(area * 1.06)) + GAP)
	var places: Array[Vector2i] = []
	places.resize(pieces.size())
	var at := Vector2i(GAP, GAP)
	var shelf := 0
	for i: int in order:
		var size := pieces[i].get_size()
		if at.x + size.x + GAP > limit:
			at = Vector2i(GAP, at.y + shelf)
			shelf = 0
		places[i] = at
		at.x += size.x + GAP
		shelf = maxi(shelf, size.y + GAP)
	return places


func _same(current: Resource, made: Resource) -> bool:
	if current is SpriteSheet and made is SpriteSheet:
		var old := current as SpriteSheet
		var new := made as SpriteSheet
		return (
			old.cell == new.cell
			and old.clips == new.clips
			and old.painted == new.painted
			and old.regions == new.regions
			and old.stances == new.stances
			and old.sizes == new.sizes
			and _same(old.texture, new.texture)
		)
	if not (current is ArtTexture and made is ArtTexture):
		return false
	var first := current as ArtTexture
	var second := made as ArtTexture
	return (
		first.logical_size == second.logical_size
		and first.get_image().get_data() == second.get_image().get_data()
	)


func _complain(text: String) -> void:
	_problems += 1
	print("ARTE: ", text)
