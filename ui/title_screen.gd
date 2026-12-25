extends Control
## Tela de título: jogo novo, modo randomizado com uma semente, o Playtest (a
## galeria de testes), as dungeons de teste e a saída, porque o jogo abre em
## tela cheia.
##
## Não há "Continuar": o jogo não tem salvamento entre sessões, vai-se até o
## fim toda vez (decisão de Marcelo em 2026-11-13). Dentro de uma sessão, a
## pedra de salvamento do mundo marca de onde se volta depois de uma derrota.
## "Dungeon de teste" e "Treino" saíram do menu no mesmo dia. A tela de treino
## continua no projeto, para os testes.

## O menu fica à direita do Giorgino. As três opções de sempre vão direto sobre a
## pintura, em letra grande, para não a tapar. As dungeons de teste ficam num painel só,
## em duas colunas iguais, com letra pequena e tom mais baixo, e embaixo dele vem a saída.
const MENU_AREA := Rect2(420.0, 108.0, 212.0, 240.0)
## De uma opção à seguinte, menos que a altura da letra com os acentos.
const OPTION_STEP := 28.0
const PANEL_GAP := 8.0
const TEST_COLUMNS := 2
const TEST_HEIGHT := 21.0
const TEST_COLOR := Color("97abc9")

var _paw := TitlePaw.new()


func _ready() -> void:
	Progress.active = false
	Music.play(&"title")
	add_child(TitleArt.new())
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", int(PANEL_GAP))
	column.position = MENU_AREA.position
	column.size = MENU_AREA.size
	add_child(column)
	var options := VBoxContainer.new()
	options.add_theme_constant_override("separation", int(OPTION_STEP) - Fonts.TITLE_SIZE)
	column.add_child(options)
	var first := _add_option(options, "Novo jogo", _on_new_game)
	_add_option(options, "Randomizado", _on_randomized)
	_add_option(options, "Playtest", _on_gallery)
	_add_tests(column)
	var quit := MenuKit.bare_button("Sair", _on_quit, Fonts.SMALL)
	quit.custom_minimum_size.y = TEST_HEIGHT
	quit.focus_entered.connect(_paw.point_at.bind(quit))
	MenuKit.outline(quit)
	column.add_child(quit)
	add_child(_paw)
	first.grab_focus.call_deferred()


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


func _on_new_game() -> void:
	Progress.start_new()
	Flow.open(get_tree(), Flow.OVERWORLD_SCENE)


func _on_randomized() -> void:
	Flow.open(get_tree(), Flow.SEED_SCENE)


## A galeria: as quatro salas de teste com todos os elementos do jogo, uma
## por tema, sem perder vida (pedido de Marcelo em 2026-11-08).
func _on_gallery() -> void:
	RunSettings.chapter = ChapterData.GALLERY
	Flow.open(get_tree(), Flow.CHAPTER_SCENE)


## Abre uma dungeon de teste avulsa, como a galeria: nada é gravado.
func _on_test(number: int) -> void:
	RunSettings.chapter = number
	Flow.open(get_tree(), Flow.CHAPTER_SCENE)


func _on_quit() -> void:
	get_tree().quit()
