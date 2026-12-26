class_name SaveButton
## O botão Salvar da pausa e das telas de fim (progression/save_game.gd). Ele mesmo diz, no
## próprio texto, o que aconteceu: "Salvo", ou que não deu. Se o arquivo guarda outra
## partida, a primeira vez só pergunta, e sair do botão desiste.

const TEXT := "Salvar"
const ASKING := "Salvar por cima?"
const DONE := "Salvo"
const FAILED := "Não salvou"


static func make(small := false) -> Button:
	var button := MenuKit.button(TEXT, func() -> void: pass, small)
	button.pressed.connect(_press.bind(button))
	button.focus_exited.connect(_give_up.bind(button))
	return button


## Volta a oferecer, ao abrir de novo a tela em que ele está.
static func reset(button: Button) -> void:
	button.text = TEXT


static func _press(button: Button) -> void:
	if button.text != ASKING and SaveGame.would_replace():
		button.text = ASKING
	elif SaveGame.save(button.get_tree()):
		button.text = DONE
		Sfx.play(&"save")
	else:
		button.text = FAILED


static func _give_up(button: Button) -> void:
	if button.text == ASKING:
		button.text = TEXT
