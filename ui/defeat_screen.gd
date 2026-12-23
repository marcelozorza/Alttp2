class_name DefeatScreen
extends CanvasLayer
## Tela de derrota. Quando o personagem perde toda a vida, ele cai, e depois
## de um instante o jogo para e a escuridão se fecha em volta dele. O painel
## chega do lado que sobra: tentar de novo, que recomeça a dungeon do início,
## com o que o personagem tinha ao entrar (decisão de Marcelo em 2026-11-06),
## ou sair.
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
## Raio da luz que sobra, o meio dela acima do chão e quanto ela demora para
## fechar.
const LIGHT_RADIUS := 34.0
const LIGHT_MIDDLE := Vector2(0.0, -10.0)
const LIGHT_TIME := 0.7
const PANEL_MARGIN := 24.0

## Texto do botão de sair.
@export var exit_text := "Sair do capítulo"
## Ligado, sair leva sempre ao menu de título.
@export var exit_to_title := false

var _player: Player
var _buttons: Array[Button] = []
var _veil := Spotlight.new(SHADE)
var _panel: Control


func _ready() -> void:
	layer = 11
	process_mode = Node.PROCESS_MODE_ALWAYS
	visible = false
	add_child(_veil)
	var column := MenuKit.panel_column(self)
	_panel = column.get_parent()
	column.add_child(MenuKit.label("Derrota", 32))
	if _seed_mode():
		var from_stone := not Progress.checkpoint.is_empty()
		var note := "Você volta da última pedra tocada." if from_stone else "Você volta ao começo."
		column.add_child(MenuKit.label(note, 16))
		var retry := "Voltar da pedra" if from_stone else "Recomeçar a semente"
		_buttons.append(MenuKit.button(retry, _on_retry))
		_buttons.append(MenuKit.button("Menu", _on_exit))
	else:
		_buttons.append(MenuKit.button("Tentar de novo", _on_retry))
		_buttons.append(MenuKit.button(exit_text, _on_exit))
	for button: Button in _buttons:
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


## A luz se fecha no Giorgino caído, e o painel entra pelo lado mais longe.
func _close_in() -> void:
	var feet := _player.get_global_transform_with_canvas().origin
	_veil.close_on(feet + LIGHT_MIDDLE, LIGHT_RADIUS, LIGHT_TIME)
	var size := _panel.get_combined_minimum_size()
	var place := ((Stage.SCREEN - size) / 4.0).floor() * 2.0
	var shift := size.x + PANEL_MARGIN
	if feet.x < Stage.SCREEN.x / 2.0:
		place.x = Stage.SCREEN.x - shift
	else:
		place.x = PANEL_MARGIN
		shift = -shift
	MenuKit.slide_in(_panel, place, Vector2(shift, 0.0))


func _on_retry() -> void:
	visible = false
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
