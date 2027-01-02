class_name Flow
## As telas do jogo e para onde cada uma volta.
##
## No jogo contínuo, sair de um capítulo leva ao mundo, na entrada da dungeon.
## No treino, leva ao menu de título.

const TITLE_SCENE := "res://ui/title_screen.tscn"
const SEED_SCENE := "res://ui/seed_screen.tscn"
const TRAINING_SCENE := "res://ui/training_screen.tscn"
const OVERWORLD_SCENE := "res://world/overworld/overworld.tscn"
const HOME_SCENE := "res://world/home/home.tscn"
const CHAPTER_SCENE := "res://world/chapter/chapter.tscn"
const TEST_ROOM_SCENE := "res://world/test_room.tscn"

## A tela de onde se veio.
static var came_from := ""


## Abre uma tela. Com o palco no ar, a troca é dele, com a cortina. Sem
## palco, nos testes, a cena entra direto na raiz.
static func open(tree: SceneTree, path: String) -> void:
	tree.paused = false
	Sfx.drop_paused()
	var leaving := current_scene(tree)
	came_from = leaving.scene_file_path if leaving else ""
	if Stage.current:
		Stage.current.open(path)
	else:
		tree.change_scene_to_file(path)


## Recomeça a tela em andamento: no capítulo, a dungeon volta ao início.
static func restart_scene(tree: SceneTree) -> void:
	tree.paused = false
	Sfx.drop_paused()
	if Stage.current:
		Stage.current.reload()
	else:
		tree.reload_current_scene()


## A tela em andamento.
static func current_scene(tree: SceneTree) -> Node:
	return Stage.current.scene() if Stage.current else tree.current_scene


## O texto do botão que sai da tela em andamento, conforme para onde ele leva.
static func leave_text(to_title := false) -> String:
	return "Voltar ao mundo" if Progress.active and not to_title else "Menu principal"


## Sai do capítulo em andamento.
static func leave_chapter(tree: SceneTree) -> void:
	if Progress.active:
		Progress.return_entrance = RunSettings.chapter
		open(tree, OVERWORLD_SCENE)
	else:
		open(tree, TITLE_SCENE)


## Encerra a partida e volta ao menu.
static func go_to_title(tree: SceneTree) -> void:
	open(tree, TITLE_SCENE)


## Sai da casa do Giorgino para o mundo, diante da porta dela.
static func leave_home(tree: SceneTree) -> void:
	Progress.return_entrance = Progress.HOME
	open(tree, OVERWORLD_SCENE)


## Volta ao mundo.
static func go_to_overworld(tree: SceneTree) -> void:
	open(tree, OVERWORLD_SCENE)
