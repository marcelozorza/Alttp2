class_name ResetButton
## O botão da pausa que zera a dungeon em que o Giorgino está, "Resetar V Moinho". Marcelo o
## pediu em 2026-12-26 para testar de novo uma dungeon mudada sem recomeçar a partida:
## "resetar como se não tivesse acontecido nada ainda, não tivesse nem pegado o item de dentro
## dela". O que se perde e o que fica está em Progress.forget_dungeon.
##
## Só para os testes dele, porque quem joga estragaria a própria partida: ANTES DO LANÇAMENTO,
## desligar ON.
##
## A primeira vez só pergunta, e sair do botão ou cancelar desiste.

const ON := true
const ASKING := "Resetar mesmo?"
## O texto que cabe numa linha do painel da pausa. Do nome mais comprido fica só o algarismo, e o
## nome inteiro está no alto do painel.
const LINE := 124.0


## O botão, para quem monta a pausa de uma dungeon.
static func make() -> Button:
	var button := MenuKit.button(_text(), func() -> void: pass, true)
	button.pressed.connect(_press.bind(button))
	MenuKit.let_give_up(button, _is_asking.bind(button), _give_up.bind(button))
	return button


static func _text() -> String:
	var place := ChapterData.name_of(RunSettings.chapter)
	var text := "Resetar %s"
	if Fonts.width_of(Fonts.SMALL, text % place) > LINE:
		place = place.get_slice(" ", 0)
	return text % place


static func _is_asking(button: Button) -> bool:
	return button.text == ASKING


static func _press(button: Button) -> void:
	if not _is_asking(button):
		button.text = ASKING
		return
	var tree := button.get_tree()
	Chapter.find(tree).forget()
	Music.set_paused(false)
	Flow.restart_scene(tree)


static func _give_up(button: Button) -> void:
	button.text = _text()
