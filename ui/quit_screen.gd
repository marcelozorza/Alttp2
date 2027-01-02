class_name QuitScreen
extends CanvasLayer
## A pergunta de quem fecha a janela, no X ou com Alt+F4, com algo por salvar: voltar ao jogo,
## salvar e sair, ou sair assim mesmo (pedido de Marcelo em 2027-01-02). Abre em voltar, e
## cancelar ou o botão da pausa também voltam. O palco a põe por cima da tela em andamento
## (stage/stage.gd).
##
## O jogo para enquanto ela está aberta e volta como estava: correndo, ou no menu que já o
## parava. A câmera que mostra uma porta e a escada param o jogo só por um instante e o soltam
## com ela aberta, e então é ela que o segura.

signal confirmed
signal gave_up

const HEADING := "Sair sem salvar?"
const BACK := "Voltar ao jogo"
const SAVE := "Salvar e sair"
const LEAVE := "Sair sem salvar"
const SHADE := Color(0.03, 0.03, 0.05, 0.72)

## Se o jogo já estava parado por outra tela.
var _was_paused := false
var _closing := false
## O botão com o cursor.
var _current: Button


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_was_paused = get_tree().paused
	if not _was_paused:
		_hold()
	var column := MenuKit.centered_column(self, SHADE, HEADING, true)
	var back := MenuKit.button(BACK, _give_up)
	var save := SaveButton.make(false, SAVE)
	save.pressed.connect(_on_save.bind(save))
	for button: Button in [back, save, MenuKit.button(LEAVE, confirmed.emit)]:
		button.focus_entered.connect(func() -> void: _current = button)
		column.add_child(button)
	Sfx.play(&"menu_confirm")
	back.grab_focus()


func _process(_delta: float) -> void:
	if not get_tree().paused:
		_was_paused = false
		_hold()


## Antes dos botões, porque o Start do controle também confirma nos menus.
func _input(event: InputEvent) -> void:
	if event.is_action_pressed(&"pause"):
		_cancel()


## Depois dos botões: o de salvar por cima usa o cancelar para desistir.
func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed(&"ui_cancel"):
		_cancel()


## Pega de volta o cursor que outra tela levou.
func take_focus() -> void:
	if not is_queued_for_deletion():
		_current.grab_focus()


func _cancel() -> void:
	get_viewport().set_input_as_handled()
	Sfx.play(&"menu_close")
	_give_up()


func _hold() -> void:
	get_tree().paused = true
	Music.set_paused(true)
	Sfx.set_paused(true)


## Volta ao que estava, depois do tick em que o aperto que a fechou vale também no jogo.
func _give_up() -> void:
	if _closing:
		return
	_closing = true
	for _i: int in PauseMenu.CANCEL_TICKS:
		await get_tree().physics_frame
	set_process(false)
	if not _was_paused:
		Music.set_paused(false)
		Sfx.set_paused(false)
		get_tree().paused = false
	gave_up.emit()


func _on_save(button: Button) -> void:
	if button.text == SaveButton.DONE:
		confirmed.emit()
