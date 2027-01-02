class_name SaveButton
## O botão Salvar da pausa e das telas de fim (progression/save_game.gd). Ele mesmo diz, no
## próprio texto, o que aconteceu: "Salvo", ou que não deu.
##
## Se o arquivo guarda outra partida, a primeira vez só pergunta, e sair do botão ou cancelar
## desiste. A pergunta traz, na linha de baixo, a partida que some, com as palavras do título sob o
## Continuar: "IV Canil  2:13:05" (Marcelo mandou fazer os pontos da lista em 2027-01-01).

const TEXT := "Salvar"
const ASKING := "Salvar por cima?"
const DONE := "Salvo"
const FAILED := "Não salvou"
## As duas linhas da pergunta, mais juntas que as de um texto corrido.
const LINE_GAP := -4


static func make(small := false, text := TEXT) -> Button:
	var button := MenuKit.button(text, func() -> void: pass, small)
	button.set_meta(&"text", text)
	button.add_theme_constant_override("line_spacing", LINE_GAP)
	button.set_meta(&"font", button.get_theme_font(&"font"))
	button.pressed.connect(_press.bind(button))
	MenuKit.let_give_up(button, is_asking.bind(button), _give_up.bind(button))
	return button


## Volta a oferecer, ao abrir de novo a tela em que ele está.
static func reset(button: Button) -> void:
	_say(button, button.get_meta(&"text"))


static func is_asking(button: Button) -> bool:
	return button.text.begins_with(ASKING)


static func _press(button: Button) -> void:
	if not is_asking(button) and SaveGame.would_replace():
		_say(button, question(button), Fonts.SMALL)
	elif SaveGame.save(button.get_tree()):
		_say(button, DONE)
		Sfx.play(&"save")
	else:
		_say(button, FAILED)


## A pergunta, com a partida que some: o lugar e o tempo dela, ou só o lugar, num painel estreito.
static func question(button: Button) -> String:
	var lost := SaveGame.summary()
	var room := button.size.x - button.get_theme_stylebox(&"normal").get_minimum_size().x
	if Fonts.width_of(Fonts.SMALL, lost) > room:
		lost = SaveGame.summary(false)
	return ASKING + "\n" + lost


## As duas linhas da pergunta vão na letra pequena, e o resto, na do botão.
static func _say(button: Button, text: String, font: Font = button.get_meta(&"font")) -> void:
	button.text = text
	button.add_theme_font_override("font", font)
	button.add_theme_font_size_override("font_size", Fonts.size_of(font))


static func _give_up(button: Button) -> void:
	if is_asking(button):
		reset(button)
