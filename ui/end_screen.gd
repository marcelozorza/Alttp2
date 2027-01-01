class_name EndScreen
extends CanvasLayer
## Tela de fim do capítulo. Funciona com o jogo pausado e tem dois tempos: a
## luz se fecha no Giorgino, que comemora com a relíquia sobre a cabeça, e
## depois ele aparece grande, rindo, ao lado do painel com o tempo e os baús
## abertos. No jogo contínuo são dois botões (pedido de Marcelo em 2026-12-26):
## Salvar, que grava e deixa o jogador na tela, e Continuar a aventura, que volta ao
## mundo, na entrada da dungeon. No tutorial e no treino, que não gravam nada, um
## só, que volta ao menu de título.
##
## Na comemoração só se ouve o toque da relíquia. A fanfarra entra com o
## retrato, e a música do fim do jogo, com a manhã da vitória.
##
## Ao vencer a última dungeon que faltava no jogo contínuo (todas as de
## ChapterData.SOURCES, em qualquer ordem), vira a tela de vitória
## (ui/victory_art.gd): mostra o tempo do jogo inteiro e convida ao modo
## randomizado, o jogo de verdade (pedido de Marcelo em 2026-11-07). Numa
## semente vencida, mostra o número dela e convida a outra. Como não há próximo
## desafio, o botão que volta ao mundo diz isso.
##
## Os botões só respondem depois de um instante, para que o botão de ataque,
## que no teclado e no controle também confirma, não saia da tela por acidente.

const SHADE := Color(0.05, 0.04, 0.10, 0.90)
## Segundos da comemoração, os que a luz leva para se apagar depois dela e a manhã
## da vitória para se abrir, e os que os botões esperam depois que o painel chega.
const CHEER_TIME := 1.3
const DARK_TIME := 0.2
const DAWN_TIME := 0.9
const INPUT_DELAY := 0.5
## Raio da luz em volta dele, e a altura da relíquia sobre os pés.
const LIGHT_RADIUS := 52.0
const HERO_MIDDLE := Vector2(0.0, -34.0)
const RELIC_OVER := Vector2(0.0, -58.0)
## O retrato, com os ombros fora da tela, e a relíquia em cima dele. Ao subir ele passa
## um pouco do lugar, só até onde o corte do peito não aparece.
const PORTRAIT_AT := Vector2(128.0, 254.0)
const PORTRAIT_RISE := 240.0
const PORTRAIT_OVER := 6.0
const PRIZE_AT := Vector2(118.0, 112.0)
const RAYS_AT := Vector2(128.0, 190.0)
const RAYS_REACH := 330.0
const RAYS_COLOR := Color(0.98, 0.74, 0.30, 0.34)
const PANEL_MARGIN := 12.0
## A folga do painel. Com a nota, ele aperta para caber na tela com o botão de salvar.
const PADDING := Vector2(24.0, 16.0)
const TIGHT_PADDING := Vector2(24.0, 8.0)
const TIGHT_GAP := 4
## O que o jogador precisa saber ao sair do tutorial (pedido de
## Marcelo em 2026-11-10): o jogo original ensina as dungeons, e o jogo de
## verdade é o Randomizado.
const TUTORIAL_PITCH := (
	"Agora, os desafios do mundo. Neles, cada item"
	+ "\nfica sempre no mesmo baú. Depois vem o"
	+ "\nRandomizado: cada semente da cartela"
	+ "\nembaralha os itens e dá um jogo novo, o"
	+ "\nmesmo para todo mundo. Disputem o tempo."
)
const VICTORY_PITCH := (
	"O jogo de verdade começa agora: os"
	+ "\nmesmos desafios com os itens"
	+ "\nembaralhados por uma semente."
)
## Numa semente vencida, o melhor tempo dela, que fica na cartela.
const RECORD_PITCH := "Recorde novo nesta semente!\nCompare o tempo com quem jogou a %d."
const BEST_PITCH := "O seu melhor nesta semente: %s.\nCompare com quem jogou a %d."
## O que vem depois do nome de cada capítulo no título, que concorda com ele.
const BEATEN: Array[String] = [
	" vencido", " vencida", " vencidas", " vencido", " vencido", " vencida", " vencida", " vencido"
]

var _title: Label
## O título e o painel dos resultados, que chegam juntos.
var _block: Control
var _veil := Spotlight.new(SHADE)
var _buttons: Array[Button] = []
## O que recebe o cursor quando os botões acordam.
var _main: Button


func _ready() -> void:
	layer = 10
	process_mode = Node.PROCESS_MODE_ALWAYS
	visible = false
	add_child(_veil)


func show_results(time_text: String, chests_text: String) -> void:
	var title := ChapterData.name_of(RunSettings.chapter)
	if RunSettings.chapter > 0:
		title += BEATEN[RunSettings.chapter - 1]
	var note := TUTORIAL_PITCH if RunSettings.chapter == ChapterData.TUTORIAL else ""
	_build_panel(title, [[&"clock", "Tempo", time_text], [&"chest", "Baús", chests_text]], note)
	await _celebrate()
	Music.play(&"victory")
	_show_portrait()
	await _open_panel()


## Vitória: o tempo do jogo inteiro desde o Novo jogo, o do último desafio e o
## convite ao modo randomizado. Numa semente, o número dela para compartilhar.
func show_victory(
	run_time_text: String, time_text: String, chests_text: String, seed_value: int, record := false
) -> void:
	var results := [
		[&"hourglass", "Tempo total", run_time_text],
		[&"clock", "Último desafio", time_text],
		[&"chest", "Baús nele", chests_text],
	]
	var again := Flow.open.bind(get_tree(), Flow.SEED_SCENE)
	if seed_value == 0:
		var title := "Você venceu os %d desafios" % ChapterData.count()
		_build_panel(title, results, VICTORY_PITCH, MenuKit.button("Jogar randomizado", again))
	else:
		var title := "Semente %d vencida" % seed_value
		var note := RECORD_PITCH % seed_value
		if not SeedDeck.has(seed_value):
			note = ""
		elif not record:
			var best := GameMath.time_text(SeedDeck.best_ticks(seed_value))
			note = BEST_PITCH % [best, seed_value]
		_build_panel(title, results, note, MenuKit.button("Jogar outra semente", again))
	await _celebrate()
	await _show_dawn()
	await _open_panel()


## Monta o painel, ainda fora da vista: o título, os resultados, a nota, o
## convite da vitória e os botões de sempre, com o cursor no primeiro deles.
func _build_panel(title: String, results: Array, note: String, invite: Button = null) -> void:
	_title = MenuKit.title(title)
	_block = MenuKit.titled_block(self, _title)
	_block.visible = false
	var column := MenuKit.panel_column(_block, TIGHT_PADDING if note else PADDING)
	if note:
		column.add_theme_constant_override("separation", TIGHT_GAP)
	for result: Array in results:
		column.add_child(_result_line(result[0], result[1], result[2]))
	if note:
		column.add_child(MenuKit.label(note))
	var leave := Flow.leave_chapter.bind(get_tree())
	if Progress.active:
		var back := MenuKit.button("Voltar ao mundo" if invite else "Continuar a aventura", leave)
		_buttons = [_save_button(back), back]
	else:
		_buttons = [MenuKit.button("Menu principal", leave)]
	_main = _buttons[0]
	if invite:
		_buttons.push_front(invite)
	var widest := 0.0
	for button: Button in _buttons:
		button.disabled = true
		column.add_child(button)
		widest = maxf(widest, button.get_combined_minimum_size().x)
	for button: Button in _buttons:
		button.custom_minimum_size.x = widest


## Depois de salvar, o cursor já desce para o botão seguinte.
func _save_button(next: Button) -> Button:
	var save := SaveButton.make()
	save.pressed.connect(
		func() -> void:
			if save.text == SaveButton.DONE:
				next.grab_focus()
	)
	return save


## Um resultado: o sinal, o nome dele à esquerda e o valor à direita.
func _result_line(clip: StringName, name_text: String, value: String) -> Control:
	var line := HBoxContainer.new()
	line.add_theme_constant_override("separation", 6)
	line.custom_minimum_size.x = MenuKit.MIN_WIDTH
	line.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	var icon := Control.new()
	icon.custom_minimum_size = Vector2(24.0, 22.0)
	icon.draw.connect(func() -> void: ToolIcons.draw_result(icon, clip, icon.size / 2.0))
	line.add_child(icon)
	var title := MenuKit.label(name_text)
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	line.add_child(title)
	line.add_child(MenuKit.label(value))
	return line


## A luz se fecha no Giorgino, que pula com a relíquia sobre a cabeça. O dele e
## o dela na sala dão lugar aos da tela, que se mexem com o jogo parado.
func _celebrate() -> void:
	visible = true
	var player := Player.find(get_tree())
	if player == null:
		return
	var feet := player.get_global_transform_with_canvas().origin
	player.visible = false
	var hero := SheetPlayer.new(PlayerArt.SHEET, &"cheer", ArtTexture.pixel(feet))
	hero.draw.connect(GroundShadow.draw.bind(hero, Vector2.ZERO, 26.0))
	add_child(hero)
	_add_prize(hero, RELIC_OVER)
	_veil.close_on(feet + HERO_MIDDLE, LIGHT_RADIUS, 0.5)
	await get_tree().create_timer(CHEER_TIME).timeout
	hero.queue_free()
	_veil.close_on(feet + HERO_MIDDLE, Spotlight.SHUT, DARK_TIME)


## A relíquia girando na luz dela.
func _add_prize(parent: Node, at: Vector2) -> void:
	var prize := SheetPlayer.new(Relic.SHEET, &"turn", at)
	var shine := Shine.new()
	shine.on_screen = true
	shine.position = Relic.CENTER + Vector2(0.0, Relic.REST_HEIGHT)
	prize.add_child(shine)
	parent.add_child(prize)


## O Giorgino grande sobe do pé da tela, com os raios acendendo atrás dele. O HUD some,
## porque o relógio dele aparecia atrás do título.
func _show_portrait() -> void:
	var hud := get_parent().get_node_or_null(^"HudLayer") as CanvasLayer
	if hud:
		hud.visible = false
	var rays := Rays.new(RAYS_AT, 40.0, RAYS_REACH, RAYS_COLOR)
	add_child(rays)
	rays.create_tween().tween_property(rays, "color:a", RAYS_COLOR.a, 0.45).from(0.0)
	var sheet := load("res://art/happy_hero.res") as SpriteSheet
	var portrait := SheetPlayer.new(sheet, &"idle", PORTRAIT_AT + Vector2(0.0, PORTRAIT_RISE))
	add_child(portrait)
	var tween := portrait.create_tween().set_trans(Tween.TRANS_QUAD)
	var peak := PORTRAIT_AT - Vector2(0.0, PORTRAIT_OVER)
	tween.tween_property(portrait, "position", peak, 0.32).set_ease(Tween.EASE_OUT)
	tween.tween_property(portrait, "position", PORTRAIT_AT, 0.16).set_ease(Tween.EASE_IN_OUT)
	tween.tween_callback(_add_prize.bind(self, PRIZE_AT))


## A luz se apaga de vez, e a manhã se abre num círculo a partir do sol, junto com a
## música.
func _show_dawn() -> void:
	await _veil.create_tween().tween_property(_veil, "color:a", 1.0, DARK_TIME).finished
	var art := VictoryArt.new()
	add_child(art)
	move_child(art, 0)
	Music.play(&"ending")
	await _veil.open_from(VictoryArt.SUN, DAWN_TIME).finished


## O painel chega pela direita, no meio da altura, e os botões acordam.
func _open_panel() -> void:
	move_child(_block, -1)
	var place := Stage.SCREEN - _block.get_combined_minimum_size() - Vector2(PANEL_MARGIN, 0.0)
	place.y = floorf(place.y / 4.0) * 2.0
	MenuKit.slide_in(_block, place, Vector2(_block.size.x + PANEL_MARGIN, 0.0))
	await get_tree().create_timer(INPUT_DELAY).timeout
	for button: Button in _buttons:
		button.disabled = false
	_main.grab_focus()
