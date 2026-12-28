extends Control
## Tela de título: continuar a partida salva, jogo novo, modo randomizado com uma
## semente e a saída, porque o jogo abre em tela cheia.
##
## "Continuar" só aparece quando há uma partida salva (progression/save_game.gd), e então
## o cursor abre nele. Um jogo novo não apaga a partida salva: só salvar por cima apaga, e
## o botão pergunta antes.
##
## O tutorial, a galeria (o Playtest) e as dungeons de teste saíram do menu em 2026-12-26, a
## pedido de Marcelo. Eles e a tela de treino continuam no projeto só para os testes, que os
## abrem pelo código.
##
## Teclado abre a tela que troca as teclas (ui/keys_screen.gd, pedido de Marcelo em
## 2026-12-28).
##
## Novo jogo pergunta se é com ou sem as dicas do chão (pedido de Marcelo em 2026-12-25). A
## pergunta toma o lugar do menu, e cancelar volta a ele.
##
## No canto de baixo, a versão (pedido de Marcelo em 2026-12-27). O número está só em
## project.godot (application/config/version), de onde saem também o nome e as propriedades do
## exe.

## O menu fica à direita do Giorgino, direto sobre a pintura, em letra grande, para não a
## tapar.
const MENU_AREA := Rect2(420.0, 108.0, 212.0, 240.0)
const NOTE_GAP := 12
const BACK_HEIGHT := 21.0
const NOTE_COLOR := Color("97abc9")
## Folga da versão até as bordas da tela, e a cor dela.
const VERSION_GAP := Vector2(8.0, 3.0)
const VERSION_COLOR := Color("c7ccd8")
const NOTE := "As dicas são as placas do\nchão que ensinam os botões."

var _paw := TitlePaw.new()
## O menu e a pergunta do jogo novo, que nunca aparecem juntos, e onde o cursor abre em cada um.
var _menu: VBoxContainer
var _question: VBoxContainer
var _first: Button
var _with_hints: Button
var _keys: Button


func _ready() -> void:
	Progress.active = false
	Music.play(&"title")
	add_child(TitleArt.new())
	_add_version()
	# Só o jogo novo tira as dicas: a semente abre com elas.
	RunSettings.hints = true
	_menu = _add_column(self)
	_menu.position = MENU_AREA.position
	_menu.size = MENU_AREA.size
	if SaveGame.exists():
		_first = _add_option(_menu, "Continuar", SaveGame.resume.bind(get_tree()))
	var new_game := _add_option(_menu, "Novo jogo", _ask.bind(true))
	if _first == null:
		_first = new_game
	_add_option(_menu, "Randomizado", _on_randomized)
	_keys = _add_option(_menu, "Teclado", _on_keys)
	_add_option(_menu, "Sair", _on_quit)
	_question = _add_column(self, NOTE_GAP)
	_question.position = MENU_AREA.position
	_question.size = MENU_AREA.size
	var answers := _add_column(_question)
	_with_hints = _add_option(answers, "Com dicas", _on_new_game.bind(true))
	_add_option(answers, "Sem dicas", _on_new_game.bind(false))
	_question.add_child(_make_note())
	_add_back(_question)
	add_child(_paw)
	_ask(false)


func _unhandled_input(event: InputEvent) -> void:
	if _question.visible and event.is_action_pressed("ui_cancel"):
		Sfx.play(&"menu_close")
		_ask(false)


func _add_version() -> void:
	var number: String = ProjectSettings.get_setting("application/config/version")
	var version := MenuKit.label("v" + number, Fonts.SMALL, VERSION_COLOR)
	add_child(version)
	version.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_RIGHT)
	version.position -= VERSION_GAP


## Troca entre o menu e a pergunta do jogo novo.
func _ask(asking: bool) -> void:
	_menu.visible = not asking
	_question.visible = asking
	_focus_first.call_deferred()


## Põe o cursor na primeira opção depois de a coluna se arrumar. Quem escolhe no mesmo quadro
## já saiu desta tela.
func _focus_first() -> void:
	if is_inside_tree():
		(_with_hints if _question.visible else _first).grab_focus()


func _add_column(parent: Control, gap := 0) -> VBoxContainer:
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", gap)
	parent.add_child(column)
	return column


## O que são as dicas, num painel em tom mais baixo que o das opções.
func _make_note() -> PanelContainer:
	var panel := PanelContainer.new()
	panel.add_theme_stylebox_override("panel", Frames.make(&"panel", Vector2(8.0, 7.0)))
	panel.add_child(MenuKit.label(NOTE, Fonts.SMALL, NOTE_COLOR))
	return panel


func _add_back(column: Control) -> void:
	var option := MenuKit.bare_button("Voltar", _ask.bind(false), Fonts.SMALL)
	option.custom_minimum_size.y = BACK_HEIGHT
	option.focus_entered.connect(_paw.point_at.bind(option))
	MenuKit.outline(option)
	column.add_child(option)


func _add_option(column: Control, text: String, action: Callable) -> Button:
	var option := MenuKit.bare_button(text, action, Fonts.TITLE)
	option.focus_entered.connect(_paw.point_at.bind(option))
	column.add_child(option)
	return option


func _on_new_game(hints: bool) -> void:
	RunSettings.hints = hints
	Progress.start_new()
	Flow.open(get_tree(), Flow.OVERWORLD_SCENE)


func _on_randomized() -> void:
	Flow.open(get_tree(), Flow.SEED_SCENE)


func _on_keys() -> void:
	KeysScreen.open(self, _keys)


func _on_quit() -> void:
	get_tree().quit()
