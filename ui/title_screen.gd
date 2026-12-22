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

## Área do menu, à direita do Giorgino: os três botões de sempre e, embaixo,
## as dungeons de teste em duas colunas, com a letra pequena.
const MENU_AREA := Rect2(428.0, 106.0, 204.0, 248.0)
const TEST_COLUMNS := 2


func _ready() -> void:
	Progress.active = false
	Music.play(&"title")
	var art := TitleArt.new()
	art.set_anchors_preset(Control.PRESET_FULL_RECT)
	art.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(art)
	var column := VBoxContainer.new()
	column.alignment = BoxContainer.ALIGNMENT_CENTER
	column.add_theme_constant_override("separation", 6)
	column.position = MENU_AREA.position
	column.size = MENU_AREA.size
	add_child(column)
	var first := MenuKit.button("Novo jogo", _on_new_game)
	for entry: Button in [
		first,
		MenuKit.button("Randomizado", _on_randomized),
		MenuKit.button("Playtest", _on_gallery),
	]:
		entry.custom_minimum_size.x = MENU_AREA.size.x
		column.add_child(entry)
	# Dungeons de teste, só para Marcelo experimentar (2026-11-21).
	var grid := GridContainer.new()
	grid.columns = TEST_COLUMNS
	grid.add_theme_constant_override("h_separation", 4)
	grid.add_theme_constant_override("v_separation", 4)
	column.add_child(grid)
	for number: int in ChapterData.TEST_NAMES:
		var test := MenuKit.button(ChapterData.TEST_NAMES[number], _on_test.bind(number), true)
		test.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		grid.add_child(test)
	column.add_child(MenuKit.button("Sair", _on_quit, true))
	first.grab_focus.call_deferred()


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
