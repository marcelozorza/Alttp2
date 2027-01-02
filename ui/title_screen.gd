extends Control
## Tela de título: continuar a partida salva, jogo novo, modo randomizado com uma
## semente e a saída, porque o jogo abre em tela cheia.
##
## "Continuar" só aparece quando há uma partida salva (progression/save_game.gd), e então
## o cursor abre nele. Embaixo dele, em letra pequena, o resumo dela: o lugar e o tempo
## jogado (SaveGame.summary, pedido de Marcelo em 2027-01-01). Um jogo novo não apaga a
## partida salva: só salvar por cima apaga, e o botão pergunta antes.
##
## O tutorial, a galeria (o Playtest) e as dungeons de teste saíram do menu em 2026-12-26, a
## pedido de Marcelo. Eles e a tela de treino continuam no projeto só para os testes, que os
## abrem pelo código.
##
## Opções abre os volumes e o teclado (ui/options_screen.gd), como na pausa.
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
var _new_game: Button
var _with_hints: Button
var _randomized: Button
var _options: Button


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
		_add_summary(_menu, SaveGame.summary())
	_new_game = _add_option(_menu, "Novo jogo", _ask.bind(true))
	if _first == null:
		_first = _new_game
	_randomized = _add_option(_menu, "Randomizado", _on_randomized)
	_options = _add_option(_menu, OptionsRows.TEXT, _on_options)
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
	# Quem foi ver as sementes e voltou acha o cursor onde o deixou.
	_ask(false, _randomized if Flow.came_from == Flow.SEED_SCENE else null)


func _unhandled_input(event: InputEvent) -> void:
	if _question.visible and event.is_action_pressed("ui_cancel"):
		Sfx.play(&"menu_close")
		_leave_question()


func _add_version() -> void:
	var number: String = ProjectSettings.get_setting("application/config/version")
	var version := MenuKit.label("v" + number, Fonts.SMALL, VERSION_COLOR)
	add_child(version)
	version.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_RIGHT)
	version.position -= VERSION_GAP


## Troca entre o menu e a pergunta do jogo novo. O cursor vai para a primeira opção, ou para
## focus, quando dado.
func _ask(asking: bool, focus: Button = null) -> void:
	_menu.visible = not asking
	_question.visible = asking
	if focus == null:
		focus = _with_hints if asking else _first
	_focus_first.call_deferred(focus)


## Quem desiste da pergunta volta a Novo jogo, e não à primeira opção, que com uma partida
## salva é Continuar.
func _leave_question() -> void:
	_ask(false, _new_game)


## Põe o cursor na opção depois de a coluna se arrumar. Quem escolhe no mesmo quadro já saiu
## desta tela.
func _focus_first(focus: Button) -> void:
	if is_inside_tree():
		focus.grab_focus()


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
	var option := MenuKit.bare_button("Voltar", _leave_question, Fonts.SMALL)
	option.custom_minimum_size.y = BACK_HEIGHT
	option.focus_entered.connect(_paw.point_at.bind(option))
	MenuKit.outline(option)
	column.add_child(option)


## Uma linha pequena, contornada para se ler sobre a pintura.
func _add_summary(column: Control, text: String) -> void:
	if text.is_empty():
		return
	var line := MenuKit.label(text, Fonts.SMALL, NOTE_COLOR)
	MenuKit.outline(line)
	column.add_child(line)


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


func _on_options() -> void:
	OptionsScreen.open(self, _options)


func _on_quit() -> void:
	get_tree().quit()
