class_name LeaveButton
## O botão que sai da partida: "Menu principal", na pausa do mundo e da casa, e o convite ao
## randomizado, na vitória. Se houve jogo desde o último salvamento ou desde que a partida foi
## retomada (SaveGame.unsaved), o primeiro toque só pergunta, e sair do botão ou cancelar desiste,
## como o Salvar faz ao salvar por cima (ui/save_button.gd). Logo depois de salvar, sai direto
## (Marcelo mandou fazer os pontos da lista em 2027-01-01).
##
## "Voltar ao mundo", na pausa da dungeon, não pergunta: a dungeon fica como ele a deixou, os
## itens vão com ele, e nada se perde.

const ASKING := "Sair sem salvar?"


static func make(text: String, action: Callable) -> Button:
	var button := MenuKit.button(text, func() -> void: pass)
	button.set_meta(&"text", text)
	button.pressed.connect(_press.bind(button, action))
	MenuKit.let_give_up(button, _is_asking.bind(button), reset.bind(button))
	return button


## Volta ao texto de sair, ao abrir de novo a tela em que ele está.
static func reset(button: Button) -> void:
	button.text = button.get_meta(&"text")


static func _is_asking(button: Button) -> bool:
	return button.text == ASKING


static func _press(button: Button, action: Callable) -> void:
	if not _is_asking(button) and SaveGame.unsaved():
		button.text = ASKING
	else:
		action.call()
