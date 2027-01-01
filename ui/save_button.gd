class_name SaveButton
## O botão Salvar da pausa e das telas de fim (progression/save_game.gd). Ele mesmo diz, no
## próprio texto, o que aconteceu: "Salvo", ou que não deu. Se o arquivo guarda outra
## partida, a primeira vez só pergunta, e sair do botão desiste. A pergunta diz qual partida
## some, "Apagar IV Canil?" ou "Apagar Semente 4?", se couber no botão (pedido de Marcelo em
## 2027-01-01). Uma do mundo ou da casa é o "jogo salvo".

const TEXT := "Salvar"
const ASKING := "Salvar por cima?"
const ERASE := "Apagar %s?"
const ERASE_ANY := "Apagar jogo salvo?"
const ERASE_OTHER := "Apagar a outra?"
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
	button.remove_meta(&"asking")


static func _press(button: Button) -> void:
	if not button.has_meta(&"asking") and SaveGame.would_replace():
		button.text = question(button)
		button.set_meta(&"asking", true)
		return
	button.remove_meta(&"asking")
	if SaveGame.save(button.get_tree()):
		button.text = DONE
		Sfx.play(&"save")
	else:
		button.text = FAILED


## A pergunta mais clara que cabe no botão, na largura que ele já tem: o nome todo da partida
## que some, só o número romano da dungeon, ou, sem nome, que há uma partida salva.
static func question(button: Button) -> String:
	var place := SaveGame.summary(false)
	var numeral := place.get_slice(" ", 0)
	var asks: Array[String] = [ERASE_ANY, ERASE_OTHER, ASKING]
	if place not in ["Mundo", "Casa", ""]:
		asks.push_front(ERASE % place)
		if numeral.lstrip("IVX").is_empty():
			asks.insert(1, ERASE % numeral)
	var font := button.get_theme_font(&"font")
	var room := button.size.x - button.get_theme_stylebox(&"normal").get_minimum_size().x
	for text: String in asks:
		if Fonts.width_of(font, text) <= room:
			return text
	return ASKING


static func _give_up(button: Button) -> void:
	if button.has_meta(&"asking"):
		reset(button)
