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
	var source := Image.load_from_file(
		ProjectSettings.globalize_path(SOURCE + folder + name + ".png")
	)
	source.convert(Image.FORMAT_RGBA8)
	var size := Vector2i(Vector2(source.get_size()) / density)
	if Vector2(size) * density != Vector2(source.get_size()):
		push_error("%s.png tem lado que não é múltiplo de 3" % name)
		_problems += 1
		return
	var output := OUTPUT.path_join(name + ".res")
	if ResourceLoader.exists(output):
		var current := load(output) as ArtTexture
		if current and current.logical_size == size and _same(current.get_image(), source):
			return
	if checking:
		_complain("%s.res está diferente do PNG" % name)
		return
	ResourceSaver.save(ArtTexture.from_image(source, size), output, ResourceSaver.FLAG_COMPRESS)


func _same(first: Image, second: Image) -> bool:
	return first.get_size() == second.get_size() and first.get_data() == second.get_data()


func _complain(text: String) -> void:
	_problems += 1
	print("ARTE: ", text)
