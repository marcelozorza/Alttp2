extends Control
## Treino: o tutorial, um botão por capítulo, jogado avulso e sem gravar
## nada, e a sala de teste da física e do combate. Cada capítulo começa com
## as ferramentas dos dados dele.


func _ready() -> void:
	Progress.active = false
	Music.play(&"title")
	var column := MenuKit.centered_column(self, Color("1b1926"))
	column.add_child(MenuKit.label("Treino", 32))
	var first := MenuKit.button("Dungeon de teste", _start.bind(ChapterData.TUTORIAL))
	column.add_child(first)
	for chapter: int in range(1, ChapterData.count() + 1):
		column.add_child(MenuKit.button("Capítulo %d" % chapter, _start.bind(chapter)))
	column.add_child(MenuKit.button("Sala de teste", _on_test_room))
	column.add_child(MenuKit.button("Voltar", _on_back))
	first.grab_focus.call_deferred()


func _start(chapter: int) -> void:
	RunSettings.chapter = chapter
	Flow.open(get_tree(), Flow.CHAPTER_SCENE)


func _on_test_room() -> void:
	Flow.open(get_tree(), Flow.TEST_ROOM_SCENE)


func _on_back() -> void:
	Flow.open(get_tree(), Flow.TITLE_SCENE)
