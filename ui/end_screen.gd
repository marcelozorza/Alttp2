class_name EndScreen
extends CanvasLayer
## Tela de fim do capítulo, com o tempo, o capítulo e os baús abertos.
## Funciona com o jogo pausado. No jogo contínuo, o primeiro botão volta ao
## mundo, na entrada da dungeon. No treino, volta ao menu de título.
##
## Ao vencer a última dungeon que faltava no jogo contínuo (todas as de
## ChapterData.SOURCES, em qualquer ordem), vira a tela de vitória: mostra
## o tempo do jogo inteiro e convida ao modo randomizado, o jogo de verdade
## (pedido de Marcelo em 2026-11-07). Numa seed vencida, mostra o número dela
## e convida a outra.
##
## Os botões só respondem depois de um instante, para que o botão de ataque,
## que no teclado e no controle também confirma, não reinicie o capítulo por
## acidente.

## Segundos com os botões desligados depois que a tela aparece.
const INPUT_DELAY := 0.8
## Segundos até a música entrar, para o toque da relíquia acabar antes.
const MUSIC_DELAY := 1.2
## O que o jogador precisa saber ao sair da dungeon de teste (pedido de
## Marcelo em 2026-11-10): o jogo original ensina as dungeons, e o jogo de
## verdade é o Randomizado.
const TUTORIAL_PITCH := (
	"\n\nAgora, as dungeons do mundo. Nelas, cada item fica sempre no mesmo baú."
	+ "\nDepois vem o jogo de verdade, o Randomizado:"
	+ "\ncada semente embaralha os itens e dá um jogo novo."
	+ "\nQuem digitar a mesma semente joga o mesmo jogo. Disputem o tempo."
)

var _title: Label
var _summary: Label
var _random_button: Button
var _buttons: Array[Button] = []


func _ready() -> void:
	layer = 10
	process_mode = Node.PROCESS_MODE_ALWAYS
	visible = false
	var column := MenuKit.centered_column(self, Color(0.05, 0.05, 0.08, 0.85))
	var title := "Capítulo concluído"
	if RunSettings.chapter == ChapterData.TUTORIAL:
		title = "Dungeon de teste concluída"
	elif RunSettings.chapter == ChapterData.GALLERY:
		title = "Playtest"
	elif ChapterData.is_test(RunSettings.chapter):
		title = "%s concluída" % ChapterData.TEST_NAMES[RunSettings.chapter]
	_title = MenuKit.label(title, 32)
	column.add_child(_title)
	_summary = MenuKit.label("", 16)
	column.add_child(_summary)
	_random_button = MenuKit.button("Jogar randomizado", _on_random)
	_random_button.visible = false
	column.add_child(_random_button)
	if Progress.active:
		_buttons.append(MenuKit.button("Voltar ao mundo", _on_leave))
		_buttons.append(MenuKit.button("Jogar de novo", _on_replay))
	else:
		_buttons.append(MenuKit.button("Jogar de novo", _on_replay))
		_buttons.append(MenuKit.button("Menu", _on_leave))
	for button: Button in _buttons:
		column.add_child(button)


func show_results(time_text: String, chapter_text: String, chests_text: String) -> void:
	_summary.text = "Tempo %s\n%s\nBaús abertos %s" % [time_text, chapter_text, chests_text]
	if RunSettings.chapter == ChapterData.TUTORIAL:
		_summary.text += TUTORIAL_PITCH
	Music.play(&"victory", Music.FADE_TIME, MUSIC_DELAY)
	await _appear()


## Vitória: o tempo do jogo inteiro desde o Novo jogo, o da última dungeon e o
## convite ao modo randomizado. Numa seed, o número dela para compartilhar.
func show_victory(
	run_time_text: String, time_text: String, chests_text: String, seed_value: int
) -> void:
	var summary := (
		"Tempo total %s\nÚltima dungeon em %s, baús abertos %s\n\n"
		% [run_time_text, time_text, chests_text]
	)
	if seed_value == 0:
		_title.text = "Você venceu as %d dungeons" % ChapterData.count()
		summary += (
			"O jogo de verdade começa agora: as mesmas dungeons\n"
			+ "com os itens embaralhados por uma semente."
		)
		_random_button.text = "Jogar randomizado"
	else:
		_title.text = "Semente %06d vencida" % seed_value
		summary += "Compartilhe o número da semente: quem jogar\na mesma semente joga o mesmo jogo."
		_random_button.text = "Jogar outra semente"
	_summary.text = summary
	_random_button.visible = true
	Music.play(&"ending", Music.FADE_TIME, MUSIC_DELAY)
	await _appear()


func _appear() -> void:
	visible = true
	for button: Button in _buttons + [_random_button]:
		button.disabled = true
	await get_tree().create_timer(INPUT_DELAY).timeout
	for button: Button in _buttons + [_random_button]:
		button.disabled = false
	_buttons[0].grab_focus()


func _on_random() -> void:
	Flow.open(get_tree(), Flow.SEED_SCENE)


func _on_replay() -> void:
	Flow.restart_scene(get_tree())


func _on_leave() -> void:
	Flow.leave_chapter(get_tree())
