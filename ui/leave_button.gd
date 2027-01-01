class_name LeaveButton
## O botão de sair da pausa: "Menu principal", no mundo e na casa, e "Voltar ao mundo", na
## dungeon. No jogo contínuo e no randomizado, se houve jogo desde o último salvamento ou desde
## que a partida foi retomada (SaveGame.unsaved), o primeiro toque só pergunta, e sair do botão
## desiste, como o Salvar faz ao salvar por cima (ui/save_button.gd). Logo depois de salvar, sai
## direto. Pedido de Marcelo em 2027-01-01.

const ASKING := "Sair sem salvar?"


static func make(text: String, action: Callable, small := false) -> Button:
	var button := MenuKit.button(text, func() -> void: pass, small)
	button.set_meta(&"text", text)
	button.pressed.connect(_press.bind(button, action))
	button.focus_exited.connect(reset.bind(button))
	return button


## Volta ao texto de sair, ao abrir de novo a tela em que ele está.
static func reset(button: Button) -> void:
	button.text = button.get_meta(&"text")


static func _press(button: Button, action: Callable) -> void:
	if button.text != ASKING and SaveGame.unsaved():
		button.text = ASKING
	else:
		action.call()
