class_name PauseMenu
extends CanvasLayer
## Menu de pausa. O botão de pausa (Start ou Esc) para o jogo e mostra o tempo
## jogado e as opções: continuar, salvar, sair e os volumes. No capítulo, sair leva
## ao mundo no jogo contínuo, e a dungeon fica como ele a deixou, e ao menu de título
## no treino. No mundo e na sala de teste, sair leva ao menu de título. Salvar só
## aparece no jogo contínuo (pedidos de Marcelo em 2026-12-26).
##
## Onde há uma tela de mapa na cena (grupo "map_screen"), o botão de pausa
## abre o mapa com o menu ao lado, numa tela só (ui/map_screen.gd, pedido de
## Marcelo em 2026-11-08), e este menu não aparece: o mapa usa as opções e a
## saída daqui. Sem tela de mapa, como no mundo, a pausa abre este menu.
##
## Não abre enquanto outra tela, como a de fim, a de derrota ou a de mapa,
## estiver com o jogo parado, nem com o personagem sem vida, para a tela de
## derrota poder aparecer.

## Ligado, sair leva sempre ao menu de título.
@export var exit_to_title := false

var _resume: Button
var _save: Button
var _leave: Button
var _played := MenuKit.label("")


func _ready() -> void:
	layer = 10
	process_mode = Node.PROCESS_MODE_ALWAYS
	visible = false
	var column := MenuKit.centered_column(self, Color(0.05, 0.05, 0.08, 0.75), "Pausa", true)
	if Progress.is_randomized():
		column.add_child(MenuKit.label("Semente %06d" % Progress.seed))
	column.add_child(_played)
	_resume = MenuKit.button("Continuar", resume)
	column.add_child(_resume)
	if Progress.active:
		_save = SaveButton.make()
		column.add_child(_save)
	_leave = LeaveButton.make(Flow.leave_text(exit_to_title), leave)
	column.add_child(_leave)
	for row: Button in VolumeRow.both():
		row.custom_minimum_size.x = MenuKit.MIN_WIDTH
		column.add_child(row)
	var keys := KeysButton.make()
	keys.custom_minimum_size.x = MenuKit.MIN_WIDTH
	column.add_child(keys)


func _unhandled_input(event: InputEvent) -> void:
	if not event.is_action_pressed("pause"):
		return
	if visible:
		Sfx.play(&"menu_close")
		resume()
	elif MenuKit.can_open(get_tree()):
		var map_screen := _map_screen()
		if map_screen:
			get_tree().paused = true
			Music.set_paused(true)
			map_screen.open(self)
		else:
			open()
		get_viewport().set_input_as_handled()


func open() -> void:
	get_tree().paused = true
	Music.set_paused(true)
	visible = true
	_played.text = played_text(get_tree())
	Sfx.play(&"menu_confirm")
	if _save:
		SaveButton.reset(_save)
	LeaveButton.reset(_leave)
	_resume.grab_focus()


## O tempo da partida, que não corre na pausa nem nos menus. Fora do jogo contínuo, no
## tutorial e no treino, o do capítulo.
static func played_text(tree: SceneTree) -> String:
	var chapter := Chapter.find(tree)
	var ticks := chapter.elapsed_ticks if chapter and not Progress.active else Progress.run_ticks
	return "Tempo jogado  %s" % GameMath.played_text(ticks)


func _map_screen() -> MapScreen:
	return get_tree().get_first_node_in_group("map_screen") as MapScreen


func resume() -> void:
	visible = false
	Music.set_paused(false)
	get_tree().paused = false


## Volta ao mundo ou ao menu de título. Também usado pelo botão de sair do mapa.
func leave() -> void:
	Music.set_paused(false)
	if exit_to_title:
		Flow.go_to_title(get_tree())
	else:
		Flow.leave_chapter(get_tree())
