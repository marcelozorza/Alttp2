class_name PauseMenu
extends CanvasLayer
## Menu de pausa. O botão de pausa (Start ou Esc) para o jogo e mostra o tempo
## jogado e os botões: continuar, salvar, sair e opções, que troca os botões pelos volumes e
## o teclado (ui/options_rows.gd). No capítulo, sair leva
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
##
## Abre sozinha se o controle cai, pelo cabo ou pela pilha, ou se a janela perde o foco
## (2027-01-01): o jogo seguia, e o Giorgino apanhava sem ninguém para o tirar dali.

const PAUSE := "Pausa"
## O A do SNES cancela nos menus e é botão de item no jogo. A pausa espera passar o tick em que
## esse aperto vale, senão fechá-la com ele usava o item.
const CANCEL_TICKS := 2

## Ligado, sair leva sempre ao menu de título.
@export var exit_to_title := false

var _resume: Button
var _save: Button
var _leave: Button
var _options: Button
## Os botões de sempre e os das opções, que nunca aparecem juntos.
var _main: Array[Button] = []
var _extra: Array[Button] = []
var _heading: Label
var _played := MenuKit.label("")


func _ready() -> void:
	layer = 10
	process_mode = Node.PROCESS_MODE_ALWAYS
	visible = false
	var column := MenuKit.centered_column(self, Color(0.05, 0.05, 0.08, 0.75), PAUSE, true)
	_heading = column.get_child(0)
	if Progress.is_randomized():
		column.add_child(MenuKit.label("Semente %06d" % Progress.seed))
	column.add_child(_played)
	_resume = MenuKit.button("Continuar", resume)
	_main.append(_resume)
	if Progress.active:
		_save = SaveButton.make()
		_main.append(_save)
	_leave = LeaveButton.make(Flow.leave_text(exit_to_title), leave)
	_main.append(_leave)
	_options = MenuKit.button(OptionsRows.TEXT, _show_options.bind(true))
	_main.append(_options)
	_extra = OptionsRows.make(_show_options.bind(false), MenuKit.MIN_WIDTH)
	for button: Button in _main + _extra:
		column.add_child(button)
	Input.joy_connection_changed.connect(_on_pad_changed)


func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT and is_node_ready():
		_pause_game()


## Aberto, antes dos botões: o Start do controle também confirma nos menus, e com o cursor em
## "Menu principal" ele saía do jogo em vez de fechar a pausa. Nas opções, volta delas.
func _input(event: InputEvent) -> void:
	if not visible:
		return
	var in_options := _extra[0].visible
	if in_options and (event.is_action_pressed("ui_cancel") or event.is_action_pressed("pause")):
		Sfx.play(&"menu_close")
		_show_options(false)
	elif event.is_action_pressed("pause"):
		Sfx.play(&"menu_close")
		resume()
	else:
		return
	get_viewport().set_input_as_handled()


## Depois dos botões: o que pergunta usa o cancelar para desistir, e a pausa segue aberta.
func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("pause") and _pause_game():
		get_viewport().set_input_as_handled()
	elif event.is_action_pressed("ui_cancel") and (visible or _is_map_open()):
		get_viewport().set_input_as_handled()
		_cancel()


func _on_pad_changed(_device: int, connected: bool) -> void:
	if not connected:
		_pause_game()


## Abre a pausa, com o mapa ao lado onde há um, se ela puder abrir agora.
func _pause_game() -> bool:
	if visible or not MenuKit.can_open(get_tree()):
		return false
	var map_screen := _map_screen()
	if map_screen:
		get_tree().paused = true
		Music.set_paused(true)
		Sfx.set_paused(true)
		map_screen.open(self)
	else:
		open()
	return true


## Fecha esta tela ou a do mapa, a que estiver aberta.
func _cancel() -> void:
	Sfx.play(&"menu_close")
	for _i: int in CANCEL_TICKS:
		await get_tree().physics_frame
	if visible:
		resume()
	elif _is_map_open():
		_map_screen().close()


func open() -> void:
	get_tree().paused = true
	Music.set_paused(true)
	Sfx.set_paused(true)
	visible = true
	_played.text = played_text(get_tree())
	Sfx.play(&"menu_confirm")
	if _save:
		SaveButton.reset(_save)
	LeaveButton.reset(_leave)
	_show_options(false)
	_resume.grab_focus()


## Troca os botões de sempre pelos das opções, ou volta deles, com o cursor em Opções.
func _show_options(shown: bool) -> void:
	for button: Button in _main:
		button.visible = not shown
	for button: Button in _extra:
		button.visible = shown
	_heading.text = OptionsRows.TEXT if shown else PAUSE
	(_extra[0] if shown else _options).grab_focus()


## O tempo da partida, que não corre na pausa nem nos menus. Fora do jogo contínuo, no
## tutorial e no treino, o do capítulo.
static func played_text(tree: SceneTree) -> String:
	var chapter := Chapter.find(tree)
	var ticks := chapter.elapsed_ticks if chapter and not Progress.active else Progress.run_ticks
	return "Tempo jogado  %s" % GameMath.played_text(ticks)


func _map_screen() -> MapScreen:
	return get_tree().get_first_node_in_group("map_screen") as MapScreen


func _is_map_open() -> bool:
	var map_screen := _map_screen()
	return map_screen != null and map_screen.visible


func resume() -> void:
	visible = false
	Music.set_paused(false)
	Sfx.set_paused(false)
	get_tree().paused = false


## Volta ao mundo ou ao menu de título. Também usado pelo botão de sair do mapa.
func leave() -> void:
	Music.set_paused(false)
	if exit_to_title:
		Flow.go_to_title(get_tree())
	else:
		Flow.leave_chapter(get_tree())
