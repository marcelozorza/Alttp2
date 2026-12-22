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

var _problems := 0


func _init() -> void:
	var checking := "conferir" in OS.get_cmdline_user_args()
	var wanted := {}
	for file: String in DirAccess.get_files_at(SOURCE):
		if file.get_extension() == "png":
			wanted[file.get_basename()] = true
			_handle(file.get_basename(), checking)
	for file: String in DirAccess.get_files_at(SOURCE + "/1x"):
		if not wanted.has(file.get_basename()):
			wanted[file.get_basename()] = true
			_handle(file.get_basename(), checking, "/1x/", 1.0)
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


func _handle(name: String, checking: bool, folder := "/", density := ArtTexture.DENSITY) -> void:
	var path := ProjectSettings.globalize_path(SOURCE + folder + name)
	var source := Image.load_from_file(path + ".png")
	source.convert(Image.FORMAT_RGBA8)
	var size := Vector2i(Vector2(source.get_size()) / density)
	if Vector2(size) * density != Vector2(source.get_size()):
		push_error("%s.png tem lado que não é múltiplo de 3" % name)
		_problems += 1
		return
	var table := {}
	if FileAccess.file_exists(path + ".json"):
		table = JSON.parse_string(FileAccess.get_file_as_string(path + ".json"))
	var output := OUTPUT.path_join(name + ".res")
	if ResourceLoader.exists(output):
		var current := load(output)
		var texture := current as ArtTexture
		var fits := table.is_empty()
		if current is SpriteSheet:
			texture = (current as SpriteSheet).texture as ArtTexture
			fits = current.get_meta("tabela", 0) == table.hash()
		if fits and texture and texture.logical_size == size and _same(texture.get_image(), source):
			return
	if checking:
		_complain("%s.res está diferente do PNG" % name)
		return
	var made: Resource = ArtTexture.from_image(source, size)
	if not table.is_empty():
		made = _sheet(made as ArtTexture, table)
	ResourceSaver.save(made, output, ResourceSaver.FLAG_COMPRESS)


## Folha de quadros a partir da tabela escrita por tools/pixel/sheet.py, com as
## medidas passadas para pixels do mundo.
func _sheet(texture: ArtTexture, table: Dictionary) -> SpriteSheet:
	var sheet := SpriteSheet.new()
	sheet.texture = texture
	sheet.cell = Vector2(table["cell"][0], table["cell"][1]) / ArtTexture.DENSITY
	sheet.foot = Vector2(table["foot"][0], table["foot"][1]) / ArtTexture.DENSITY
	sheet.columns = int(table["columns"])
	for name: String in table["clips"]:
		var data: Array = table["clips"][name]
		sheet.clips[StringName(name)] = PackedInt32Array(data)
	for box: Array in table["painted"]:
		var corner := Vector2(box[0], box[1]) / ArtTexture.DENSITY - sheet.foot
		sheet.painted.append(Rect2(corner, Vector2(box[2], box[3]) / ArtTexture.DENSITY))
	sheet.set_meta("tabela", table.hash())
	return sheet


func _same(first: Image, second: Image) -> bool:
	return first.get_size() == second.get_size() and first.get_data() == second.get_data()


func _complain(text: String) -> void:
	_problems += 1
	print("ARTE: ", text)
