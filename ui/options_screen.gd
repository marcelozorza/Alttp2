class_name OptionsScreen
extends CanvasLayer
## As opções do título, por cima dele: os volumes e o teclado, as mesmas linhas da pausa
## (ui/options_rows.gd). Antes de 2027-01-01 o título só tinha o Teclado, e para baixar a música
## dele era preciso começar um jogo. Aqui ela toca enquanto se acerta.
##
## Ao fechar, o cursor volta ao botão que a abriu.

const SHADE := Color(0.03, 0.03, 0.05, 0.72)
## Abaixo da tela do teclado (ui/keys_screen.gd), que abre por cima desta.
const LAYER := 20

var _back_to: Control


## Abre a tela por cima de parent. Ao fechar, o cursor volta a back_to.
static func open(parent: Node, back_to: Control) -> OptionsScreen:
	var screen := OptionsScreen.new()
	screen._back_to = back_to
	parent.add_child(screen)
	return screen


func _ready() -> void:
	layer = LAYER
	var column := MenuKit.centered_column(self, SHADE, OptionsRows.TEXT, true)
	var rows := OptionsRows.make(close, MenuKit.MIN_WIDTH)
	for row: Button in rows:
		column.add_child(row)
	rows[0].grab_focus.call_deferred()


## Antes dos botões, porque o Start do controle também confirma nos menus.
func _input(event: InputEvent) -> void:
	if event.is_action_pressed(&"ui_cancel") or event.is_action_pressed(&"pause"):
		get_viewport().set_input_as_handled()
		Sfx.play(&"menu_close")
		close()


func close() -> void:
	queue_free()
	if is_instance_valid(_back_to):
		_back_to.grab_focus()
