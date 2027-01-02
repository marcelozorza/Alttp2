extends PlayTest
## A cartela do Randomizado (progression/seed_deck.gd), rodado pelo Godot sem tela junto com o
## teste de fumaça (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/seed_deck_test.tscn
##
## Cada semente congelada cobre todos os baús dos mapas de hoje, com as chaves no lugar do
## jogo original e os mesmos itens dele, e vence na pior ordem de portas. Um mapa que ganhe
## ou perca um baú, ou uma regra nova da lógica que tranque uma delas, aparece aqui. E a
## cartela guarda o check e o melhor tempo, e a tela começa a semente escolhida.

const COUNT := 20


func _run() -> void:
	# A troca de tela apaga a cena atual, e o teste não pode ser ela.
	var placeholder := Node.new()
	get_tree().root.add_child(placeholder)
	get_tree().current_scene = placeholder
	_check_tables()
	_check_records()
	await _check_screen()
	await _finish_checks("CARTELA")


func _check_tables() -> void:
	_expect("a cartela tem %d sementes" % COUNT, SeedDeck.count() == COUNT)
	_expect("cada uma com a semente de origem", SeedDeck.SOURCES.size() == SeedDeck.count())
	var logics := {}
	var linear := {}
	for chapter: int in range(1, ChapterData.count() + 1):
		var data := ChapterData.load_number(chapter)
		logics[chapter] = ChapterLogic.new(data)
		linear[chapter] = data.items
	var seen := {}
	for number: int in range(1, SeedDeck.count() + 1):
		var table := SeedDeck.table(number)
		seen[Randomizer.describe(table)] = true
		_expect("a %d cobre os baús de hoje" % number, _covers(table, linear))
		_expect("a %d tem os itens do jogo original" % number, _same_items(table, linear))
		_expect("a %d vence na pior ordem de portas" % number, Randomizer.verify(logics, table))
	_expect("nenhuma repete outra", seen.size() == SeedDeck.count())


## Os mesmos baús, em cada dungeon, e as chaves onde estão no jogo original.
func _covers(table: Dictionary, linear: Dictionary) -> bool:
	if table.keys().size() != linear.keys().size():
		return false
	for chapter: int in linear:
		var chests: Dictionary = table.get(chapter, {})
		var letters: Array = chests.keys()
		var original: Array = linear[chapter].keys()
		letters.sort()
		original.sort()
		if letters != original:
			return false
		for letter: String in original:
			var item: int = linear[chapter][letter]
			var fixed := item == Item.Id.KEY or item == Item.Id.BOSS_KEY
			if fixed and chests[letter] != item:
				return false
	return true


func _same_items(table: Dictionary, linear: Dictionary) -> bool:
	return _items_of(table) == _items_of(linear)


func _items_of(table: Dictionary) -> Array:
	var items := []
	for chapter: int in table:
		items.append_array(table[chapter].values())
	items.sort()
	return items


## O check e o melhor tempo, que valem fora da partida e sobrevivem a fechar o jogo.
func _check_records() -> void:
	_expect("a cartela começa em branco", SeedDeck.beaten_count() == 0)
	_expect("a primeira vitória é recorde", SeedDeck.record(3, 5000))
	_expect("um tempo pior não é", not SeedDeck.record(3, 6000))
	_expect("um melhor é", SeedDeck.record(3, 4000))
	_expect("semente de fora da cartela não conta", not SeedDeck.record(123456, 100))
	SeedDeck.forget()
	_expect("o tempo volta do arquivo", SeedDeck.best_ticks(3) == 4000)
	_expect("com o check", SeedDeck.is_beaten(3) and not SeedDeck.is_beaten(4))
	_expect("e a conta das vencidas", SeedDeck.beaten_count() == 1)
	var drawn := {}
	for _i: int in 200:
		drawn[SeedDeck.surprise()] = true
	_expect("a surpresa não sorteia a vencida", not drawn.has(3) and drawn.size() > 10)
	_expect(
		"partida salva antes da cartela tem a semente dela",
		(
			Randomizer.describe(SeedDeck.table(123456))
			== Randomizer.describe(Randomizer.generate(123456))
		)
	)


## A tela abre no primeiro cartão não vencido, e escolher um começa a semente dele.
func _check_screen() -> void:
	SeedDeck.record(1, 3600)
	get_tree().change_scene_to_file(Flow.SEED_SCENE)
	await _frames(10)
	var cards := _scene().find_children("*", "SeedCard", true, false)
	_expect("a tela mostra os %d cartões" % COUNT, cards.size() == COUNT)
	var focused := get_viewport().gui_get_focus_owner()
	_expect(
		"o cursor abre na 2, a primeira não vencida", focused is SeedCard and focused.text == "2"
	)
	var card := _button("5")
	card.pressed.emit()
	await _frames(20)
	_expect("escolher a 5 abre o mundo", _scene().scene_file_path == Flow.OVERWORLD_SCENE)
	_expect("numa partida da semente 5", Progress.is_randomized() and Progress.seed == 5)
	_expect(
		"com a distribuição congelada",
		Randomizer.describe(Progress.seed_items) == Randomizer.describe(SeedDeck.table(5))
	)
