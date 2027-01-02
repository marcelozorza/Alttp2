extends Node
## Carrega todos os scripts do projeto, um por um, e encerra. Com o depurador ligado,
## o Godot escreve os avisos de cada script que lê, como o nome que esconde outro ou a
## variável sem uso. O gdlint não vê esses casos. tools/run_smoke_test.sh roda esta
## cena e falha se houver algum:
##
##     godot --headless -d --path . res://tools/warnings.tscn


func _ready() -> void:
	_load_folder("res://")
	get_tree().quit()


func _load_folder(folder: String) -> void:
	for file: String in DirAccess.get_files_at(folder):
		if file.ends_with(".gd"):
			load(folder.path_join(file))
	for child: String in DirAccess.get_directories_at(folder):
		if not child.begins_with("."):
			_load_folder(folder.path_join(child))
