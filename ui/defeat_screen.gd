class_name DefeatScreen
extends CanvasLayer
## Tela de derrota. Quando o personagem perde toda a vida, ele cai, e depois
## de um instante o jogo para e a escuridão se fecha em volta dele. O título, em
## brasa, e o painel dos botões chegam do lado que sobra, sem encostar na luz:
## tentar de novo ou sair.
##
## Tentar de novo começa na entrada da dungeon. Quem já chegou ao chefe a acha como a
## deixou, com os itens, as portas e os baús, e o resto a recomeça com o que tinha ao
## entrar (pedidos de Marcelo em 2026-12-26 e em 2026-11-06, ver DungeonState).
##
## No modo randomizado, antes do chefe, a morte volta ao último salvamento da partida, ou ao
## começo da semente se não houve nenhum (o salvamento tomou em 2026-12-26 o
## lugar da pedra do mundo, que marcava o ponto de volta desde 2026-11-13). O
## estado volta assim que a tela aparece, e os botões são seguir dali ou ir ao
## menu.
##
## Os botões só respondem depois de um instante, para que o botão de ataque,
## que também confirma, não escolha nada por acidente.

## Segundos entre a queda e a tela.
const SHOW_DELAY := 0.9
## Segundos com os botões desligados depois que a tela aparece.
const INPUT_DELAY := 0.8
const SHADE := Color(0.13, 0.02, 0.05, 0.93)
## Raio da luz que sobra, até onde a borda dela ainda clareia, o meio dela acima do
## chão e quanto ela demora para fechar.
const LIGHT_RADIUS := 34.0
const LIGHT_REACH := 82.0
const LIGHT_MIDDLE := Vector2(0.0, -10.0)
const LIGHT_TIME := 0.7
const TITLE_COLOR := Color("f27057")
## Folga do bloco até a borda da tela, a do painel em volta dos botões e a largura
## deles. Com o Giorgino no meio da tela, o painel ainda cabe ao lado da luz.
const MARGIN := 8.0
const PADDING := Vector2(8.0, 12.0)
const BUTTON_WIDTH := 192.0
const RETRY := "Tentar de novo"

## Texto do botão de sair.
@export var exit_text := "Sair do capítulo"
## Ligado, sair leva sempre ao menu de título.
@export var exit_to_title := false

var _player: Player
var _buttons: Array[Button] = []
## O que a derrota mantém, quando há o que dizer.
var _note: Label
## O Giorgino já chegou ao chefe, e a dungeon fica como está.
var _keeps_dungeon := false
var _veil := Spotlight.new(SHADE)
## O título e o painel, que chegam juntos.
var _block: Control
var _panel: Control


func _ready() -> void:
	layer = 11
	process_mode = Node.PROCESS_MODE_ALWAYS
	visible = false
	add_child(_veil)
	_block = MenuKit.titled_block(self, MenuKit.label("Derrota", Fonts.TITLE, TITLE_COLOR))
	_note = MenuKit.label("")
	_note.visible = false
	_block.add_child(_note)
	_buttons.append(MenuKit.button(RETRY, _on_retry))
	_buttons.append(MenuKit.button("Menu" if _seed_mode() else exit_text, _on_exit))
	var column := MenuKit.panel_column(_block, PADDING)
	_panel = column.get_parent()
	for button: Button in _buttons:
		button.custom_minimum_size.x = BUTTON_WIDTH
		button.size_flags_horizontal = Control.SIZE_FILL
		column.add_child(button)
	_connect_player.call_deferred()


## O personagem é criado pela cena depois desta tela, então a ligação espera
## a cena ficar pronta.
func _connect_player() -> void:
	_player = Player.find(get_tree())
	if _player:
		_player.died.connect(_on_player_died)


## A música some com a queda, e a da derrota entra com a tela.
func _on_player_died() -> void:
	Music.stop()
	await get_tree().create_timer(SHOW_DELAY).timeout
	if not is_instance_valid(_player) or get_tree().paused:
		return
	get_tree().paused = true
	Music.play(&"defeat")
	visible = true
	_settle()
	_close_in()
	for button: Button in _buttons:
		button.disabled = true
	await get_tree().create_timer(INPUT_DELAY).timeout
	for button: Button in _buttons:
		button.disabled = false
	_buttons[0].grab_focus()


## Decide o que a derrota mantém e diz.
func _settle() -> void:
	var chapter := Chapter.find(get_tree())
	_keeps_dungeon = chapter != null and DungeonState.survives_defeat(chapter)
	if _keeps_dungeon:
		_tell("Itens, portas e baús ficam.")
	elif _seed_mode():
		_tell("Você volta de onde salvou." if SaveGame.has_rewind() else "Você volta ao começo.")
		_buttons[0].text = "Continuar"
		SaveGame.rewind()


func _tell(note: String) -> void:
	_note.text = note
	_note.visible = true


## A luz se fecha no Giorgino caído, e o painel entra pelo lado mais longe, no meio da
## altura. Se ali ele encostar na luz, vai para o alto ou para o pé da tela, o que
## deixar mais folga.
func _close_in() -> void:
	var light := _player.get_global_transform_with_canvas().origin + LIGHT_MIDDLE
	_veil.close_on(light, LIGHT_RADIUS, LIGHT_TIME)
	var size := _block.get_combined_minimum_size()
	var shift := size.x + MARGIN
	var place := Vector2(Stage.SCREEN.x - shift, 0.0)
	if light.x >= Stage.SCREEN.x / 2.0:
		place.x = MARGIN
		shift = -shift
	var spare := Stage.SCREEN.y - size.y
	var widest := 0.0
	for y: float in [floorf(spare / 4.0) * 2.0, MARGIN, spare - MARGIN]:
		var gap := _gap_to(light, Vector2(place.x, y), size)
		if gap > widest:
			widest = gap
			place.y = y
		if gap > LIGHT_REACH:
			break
	MenuKit.slide_in(_block, place, Vector2(shift, 0.0))


## Do meio da luz ao painel, com o bloco neste lugar. O painel é o fim do bloco e fica no
## meio da largura dele.
func _gap_to(light: Vector2, place: Vector2, size: Vector2) -> float:
	var panel := Rect2(Vector2.ZERO, _panel.get_combined_minimum_size())
	panel.position = place + Vector2((size.x - panel.size.x) / 2.0, size.y - panel.size.y)
	return light.distance_to(light.clamp(panel.position, panel.end))


func _on_retry() -> void:
	if _keeps_dungeon:
		DungeonState.keep(Chapter.find(get_tree()))
		Flow.restart_scene(get_tree())
	elif _seed_mode():
		SaveGame.reopen(get_tree())
	else:
		Flow.restart_scene(get_tree())


func _on_exit() -> void:
	if exit_to_title or _seed_mode():
		Flow.go_to_title(get_tree())
	else:
		Flow.leave_chapter(get_tree())


static func _seed_mode() -> bool:
	return Progress.active and Progress.seed != 0 and not Progress.practice
