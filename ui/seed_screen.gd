extends Control
## Tela do modo randomizado: a cartela das sementes escolhidas a dedo (progression/seed_deck.gd),
## numeradas de 1 em diante, da mais tranquila à mais difícil. Cada cartão mostra o número,
## um bicho de ícone, o check de vencida e o melhor tempo (ui/seed_card.gd). Surpresa sorteia
## uma que ainda não foi vencida. Escolher uma começa um jogo novo no mundo, com todas as
## entradas abertas e os itens da semente.
##
## Pedido de Marcelo em 2027-01-01, no lugar do número de seis dígitos: "20 para começar" e "cada
## uma um íconezinho", com o tempo guardado "para as pessoas compararem".

## Escurece o cenário do título, que fica de fundo.
const SHADE := Color(0.06, 0.04, 0.14, 0.55)
const COLUMNS := 5
const GAP := 4

var _cards: Array[SeedCard] = []


func _ready() -> void:
	Progress.active = false
	Music.play(&"title")
	add_child(TitleArt.new(true))
	var fill := ColorRect.new()
	fill.color = SHADE
	fill.set_anchors_preset(Control.PRESET_FULL_RECT)
	fill.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(fill)
	var center := CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(center)
	var block := VBoxContainer.new()
	block.add_theme_constant_override("separation", 6)
	center.add_child(block)
	block.add_child(MenuKit.title("Randomizado"))
	block.add_child(
		MenuKit.label(
			(
				(
					"Os mesmos desafios, com os itens embaralhados. Da 1, a mais tranquila, à %d.\n"
					+ "Vencidas: %d de %d. O tempo de cada uma fica aqui, para comparar."
				)
				% [SeedDeck.count(), SeedDeck.beaten_count(), SeedDeck.count()]
			)
		)
	)
	var grid := GridContainer.new()
	grid.columns = COLUMNS
	grid.add_theme_constant_override("h_separation", GAP)
	grid.add_theme_constant_override("v_separation", GAP)
	grid.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	block.add_child(grid)
	for number: int in range(1, SeedDeck.count() + 1):
		var card := SeedCard.new(number)
		card.pressed.connect(_play.bind(number))
		card.gui_input.connect(_on_mouse.bind(card))
		grid.add_child(card)
		_cards.append(card)
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 12)
	block.add_child(row)
	row.add_child(MenuKit.button("Surpresa", _on_surprise, true))
	row.add_child(MenuKit.button("Voltar", _on_back, true))
	_first_open().grab_focus.call_deferred()


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_cancel"):
		Sfx.play(&"menu_close")
		_on_back()


## O cursor começa na primeira semente que ainda não foi vencida.
func _first_open() -> SeedCard:
	for card: SeedCard in _cards:
		if not SeedDeck.is_beaten(card.number):
			return card
	return _cards[0]


func _play(number: int) -> void:
	Progress.start_seed(number)
	Flow.open(get_tree(), Flow.OVERWORLD_SCENE)


func _on_surprise() -> void:
	_play(SeedDeck.surprise())


func _on_back() -> void:
	Flow.open(get_tree(), Flow.TITLE_SCENE)


static func _on_mouse(event: InputEvent, under: Button) -> void:
	if event is InputEventMouseMotion and not under.has_focus():
		under.grab_focus()
