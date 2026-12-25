class_name DefeatScreen
extends CanvasLayer
## Tela de derrota. Quando o personagem perde toda a vida, ele cai, e depois
## de um instante o jogo para e a escuridão se fecha em volta dele. O título, em
## brasa, e o painel dos botões chegam do lado que sobra, sem encostar na luz:
## tentar de novo, que recomeça a dungeon do início, com o que o personagem tinha
## ao entrar (decisão de Marcelo em 2026-11-06), ou sair.
##
## No modo randomizado a morte volta ao estado da última pedra de salvamento
## tocada na sessão, ou ao começo da semente se nenhuma foi tocada (decisão
## dele em 2026-11-13. Antes, desde 2026-11-07, a morte perdia tudo). O estado
## volta assim que a tela aparece, e os botões são voltar ao mundo ou ao menu.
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

## Texto do botão de sair.
@export var exit_text := "Sair do capítulo"
## Ligado, sair leva sempre ao menu de título.
@export var exit_to_title := false

var _player: Player
var _buttons: Array[Button] = []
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
	if _seed_mode():
		var from_stone := not Progress.checkpoint.is_empty()
		var note := "Você volta da última pedra tocada." if from_stone else "Você volta ao começo."
		_block.add_child(MenuKit.label(note))
		var retry := "Voltar da pedra" if from_stone else "Recomeçar a semente"
		_buttons.append(MenuKit.button(retry, _on_retry))
		_buttons.append(MenuKit.button("Menu", _on_exit))
	else:
		_buttons.append(MenuKit.button("Tentar de novo", _on_retry))
		_buttons.append(MenuKit.button(exit_text, _on_exit))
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
	_close_in()
	if _seed_mode():
		Progress.restore_checkpoint()
	for button: Button in _buttons:
		button.disabled = true
	await get_tree().create_timer(INPUT_DELAY).timeout
	for button: Button in _buttons:
		button.disabled = false
	_buttons[0].grab_focus()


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
	if _seed_mode():
		Flow.go_to_overworld(get_tree())
	else:
		Flow.restart_scene(get_tree())


func _on_exit() -> void:
	if exit_to_title or _seed_mode():
		Flow.go_to_title(get_tree())
	else:
		Flow.leave_chapter(get_tree())


static func _seed_mode() -> bool:
	return Progress.active and Progress.seed != 0 and not Progress.practice
