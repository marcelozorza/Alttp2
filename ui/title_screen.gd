extends Control
## Tela de título: continuar a partida salva, jogo novo, modo randomizado com uma
## semente, o tutorial, o Playtest (a galeria de testes), as dungeons de teste e a saída,
## porque o jogo abre em tela cheia.
##
## "Continuar" só aparece quando há uma partida salva (progression/save_game.gd), e então
## o cursor abre nele. Um jogo novo não apaga a partida salva: só salvar por cima apaga, e
## o botão pergunta antes. O tutorial saiu do mundo em 2026-12-26, a pedido de Marcelo, e só
## se abre daqui, avulso, sem mexer na partida salva. A tela de treino continua no projeto,
## para os testes.
##
## Novo jogo pergunta se é com ou sem as dicas do chão (pedido de Marcelo em 2026-12-25). A
## pergunta toma o lugar do menu, e cancelar volta a ele.

## O menu fica à direita do Giorgino. As opções de sempre vão direto sobre a
## pintura, em letra grande, para não a tapar. As dungeons de teste ficam num painel só,
## em duas colunas iguais, com letra pequena e tom mais baixo, e embaixo dele, uma em cada
## coluna, vêm a galeria e a saída: um quinto nome em letra grande não cabe na tela.
const MENU_AREA := Rect2(420.0, 108.0, 212.0, 240.0)
const PANEL_GAP := 12
const TEST_COLUMNS := 2
const TEST_HEIGHT := 21.0
const TEST_COLOR := Color("97abc9")
const NOTE := "As dicas são as placas do\nchão que ensinam os botões."

var _paw := TitlePaw.new()
## O menu e a pergunta do jogo novo, que nunca aparecem juntos, e onde o cursor abre em cada um.
var _menu: VBoxContainer
var _question: VBoxContainer
var _first: Button
var _with_hints: Button


func _ready() -> void:
	Progress.active = false
	Music.play(&"title")
	add_child(TitleArt.new())
	# Só o jogo novo tira as dicas: a semente e as dungeons de teste abrem com elas.
	RunSettings.hints = true
	_menu = _add_column()
	var options := VBoxContainer.new()
	options.add_theme_constant_override("separation", 0)
	_menu.add_child(options)
	if SaveGame.exists():
		_first = _add_option(options, "Continuar", SaveGame.resume.bind(get_tree()))
	var new_game := _add_option(options, "Novo jogo", _ask.bind(true))
	if _first == null:
		_first = new_game
	_add_option(options, "Randomizado", _on_randomized)
	_add_option(options, "Tutorial", _on_test.bind(ChapterData.TUTORIAL))
	_add_tests(_menu)
	var last := HBoxContainer.new()
	last.add_theme_constant_override("separation", 0)
	_menu.add_child(last)
	_add_small(last, "Playtest", _on_gallery)
	_add_small(last, "Sair", _on_quit)
	_question = _add_column()
	var answers := VBoxContainer.new()
	answers.add_theme_constant_override("separation", 0)
	_question.add_child(answers)
	_with_hints = _add_option(answers, "Com dicas", _on_new_game.bind(true))
	_add_option(answers, "Sem dicas", _on_new_game.bind(false))
	_question.add_child(_make_note())
	_add_small(_question, "Voltar", _ask.bind(false))
	add_child(_paw)
	_ask(false)


func _unhandled_input(event: InputEvent) -> void:
	if _question.visible and event.is_action_pressed("ui_cancel"):
		Sfx.play(&"menu_close")
		_ask(false)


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


func _add_column() -> VBoxContainer:
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", PANEL_GAP)
	column.position = MENU_AREA.position
	column.size = MENU_AREA.size
	add_child(column)
	return column


## O que são as dicas, num painel do mesmo feitio do das dungeons de teste.
func _make_note() -> PanelContainer:
	var panel := PanelContainer.new()
	panel.add_theme_stylebox_override("panel", Frames.make(&"panel", Vector2(8.0, 7.0)))
	panel.add_child(MenuKit.label(NOTE, Fonts.SMALL, TEST_COLOR))
	return panel


func _add_small(column: Control, text: String, action: Callable) -> void:
	var option := MenuKit.bare_button(text, action, Fonts.SMALL)
	option.custom_minimum_size.y = TEST_HEIGHT
	option.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	option.focus_entered.connect(_paw.point_at.bind(option))
	MenuKit.outline(option)
	column.add_child(option)


func _add_option(column: Control, text: String, action: Callable) -> Button:
	var option := MenuKit.bare_button(text, action, Fonts.TITLE)
	option.focus_entered.connect(_paw.point_at.bind(option))
	column.add_child(option)
	return option


## Dungeons de teste, só para Marcelo experimentar (2026-11-21).
func _add_tests(column: Control) -> void:
	var panel := PanelContainer.new()
	panel.add_theme_stylebox_override("panel", Frames.make(&"panel", Vector2(8.0, 7.0)))
	column.add_child(panel)
	var grid := GridContainer.new()
	grid.columns = TEST_COLUMNS
	grid.add_theme_constant_override("h_separation", 0)
	grid.add_theme_constant_override("v_separation", 0)
	panel.add_child(grid)
	for number: int in ChapterData.TEST_NAMES:
		var text: String = ChapterData.TEST_NAMES[number]
		var test := MenuKit.bare_button(text, _on_test.bind(number), Fonts.SMALL, TEST_COLOR)
		# A mesma largura para todas: a coluna não segue o nome mais comprido.
		test.custom_minimum_size = Vector2((MENU_AREA.size.x - 16.0) / TEST_COLUMNS, TEST_HEIGHT)
		test.focus_entered.connect(_paw.point_at.bind(test))
		grid.add_child(test)


func _on_new_game(hints: bool) -> void:
	RunSettings.hints = hints
	Progress.start_new()
	Flow.open(get_tree(), Flow.OVERWORLD_SCENE)


func _on_randomized() -> void:
	Flow.open(get_tree(), Flow.SEED_SCENE)


## A galeria: as quatro salas de teste com todos os elementos do jogo, uma
## por tema, sem perder vida (pedido de Marcelo em 2026-11-08).
func _on_gallery() -> void:
	RunSettings.chapter = ChapterData.GALLERY
	Flow.open(get_tree(), Flow.CHAPTER_SCENE)


## Abre o tutorial ou uma dungeon de teste avulsa, como a galeria: nada é gravado.
func _on_test(number: int) -> void:
	RunSettings.chapter = number
	Flow.open(get_tree(), Flow.CHAPTER_SCENE)


func _on_quit() -> void:
	get_tree().quit()
