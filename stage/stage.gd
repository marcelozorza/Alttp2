class_name Stage
extends Control
## O palco: a cena principal do jogo, que hospeda a tela em andamento.
##
## O mundo é medido em 640x360 pixels lógicos e desenhado em 960x540, então
## cada casa de 32 tem 48 pixels de arte. Esse quadro é ampliado para a
## janela: exatamente 2 vezes em Full HD e 4 em 4K. Nos outros tamanhos, o
## shader present.gdshader mantém os pixels com a mesma largura.
##
## Flow troca as telas por aqui, com uma cortina entre elas. Os testes rodam
## as cenas direto na raiz, sem palco, e Flow cobre os dois casos.
##
## Fechar a janela, no X ou com Alt+F4, pergunta antes a quem tem algo por salvar (pedido de
## Marcelo em 2027-01-02). A pergunta (ui/quit_screen.gd) tem um quadro só dela, por cima do
## jogo, que enquanto isso não recebe tecla nenhuma: ela cabe sobre qualquer tela, e o cursor da
## que estava aberta volta para onde estava.

## A janela pode fechar.
signal closed

## A tela em pixels do mundo, e o quadro em que ela é desenhada.
const SCREEN := Vector2(640.0, 360.0)
const RENDER := Vector2i(960, 540)
## Um quarto de pixel da tela. Sem ele, um desenho em coordenada ímpar cai
## exatamente no meio de dois pixels e a escolha entre eles varia.
const PIXEL_BIAS := 1.0 / 6.0
## Prioridade, no passo fixo, de quem precisa saber o que está na tela. A câmera
## anda uma vez por tick, e quem roda antes dela fica um tick para trás.
const AFTER_CAMERA := 1
const FIRST_SCENE := "res://ui/title_screen.tscn"
## A cortina entre duas telas: a cor, os segundos para fechar e para abrir, e o
## meio do corpo do Giorgino, a partir dos pés.
const CURTAIN_COLOR := Color("#120d18")
const CLOSE_TIME := 0.3
const OPEN_TIME := 0.45
const HERO_MIDDLE := Vector2(0.0, -20.0)
const FIRST_FRAMES := 4

static var current: Stage

## Primeira tela a abrir. A captura de tools/shot.gd troca por outra.
var first_scene := FIRST_SCENE
var _path := ""
var _switching := false
var _curtain := Spotlight.new(CURTAIN_COLOR, Spotlight.SHUT)
var _pointer: Pointer
## O movimento da cortina. Um novo encerra o anterior.
var _sweep: Tween
## A pergunta de quem fecha a janela sem salvar, enquanto está aberta.
var _question: QuitScreen
## O botão com o cursor na tela embaixo dela. A janela inteira só tem um cursor, e a pergunta o
## toma.
var _below: Control

@onready var _frame: SubViewportContainer = $Frame
@onready var _viewport: SubViewport = $Frame/View
@onready var _curtain_layer: CanvasLayer = $Frame/View/CurtainLayer
@onready var _over: SubViewportContainer = $Over
@onready var _over_view: SubViewport = $Over/View


func _ready() -> void:
	current = self
	KeyBindings.load_saved()
	Levels.load_saved()
	process_mode = Node.PROCESS_MODE_ALWAYS
	_viewport.process_mode = Node.PROCESS_MODE_PAUSABLE
	for view: SubViewport in [_viewport, _over_view]:
		view.global_canvas_transform = Transform2D(0.0, Vector2.ONE * PIXEL_BIAS)
		(view.get_parent() as Control).size = RENDER
	get_tree().auto_accept_quit = false
	closed.connect(get_tree().quit)
	_curtain.process_mode = Node.PROCESS_MODE_ALWAYS
	var looks := FirstLooks.new()
	_curtain_layer.add_child(looks)
	_curtain_layer.add_child(_curtain)
	_pointer = Pointer.new(_viewport)
	add_child(_pointer)
	resized.connect(_fit)
	_fit()
	_replace(first_scene)
	await _raise_curtain()
	looks.queue_free()


func _exit_tree() -> void:
	if current == self:
		current = null


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_CLOSE_REQUEST and is_node_ready():
		_close()


func _input(event: InputEvent) -> void:
	if event.is_action_pressed(&"fullscreen"):
		toggle_fullscreen()
		get_viewport().set_input_as_handled()


## Tela cheia ou janela.
static func toggle_fullscreen() -> void:
	var full := DisplayServer.window_get_mode() >= DisplayServer.WINDOW_MODE_FULLSCREEN
	DisplayServer.window_set_mode(
		DisplayServer.WINDOW_MODE_WINDOWED if full else DisplayServer.WINDOW_MODE_FULLSCREEN
	)


## A parte do mundo que a câmera mostra.
static func view_of(canvas: CanvasItem) -> Rect2:
	return canvas.get_canvas_transform().affine_inverse() * canvas.get_viewport_rect()


## A tela em andamento.
func scene() -> Node:
	return _viewport.get_child(_viewport.get_child_count() - 1)


## Fecha a cortina, troca a tela e abre a cortina.
func open(path: String) -> void:
	if _switching:
		return
	_switching = true
	get_tree().paused = true
	_drop_curtain()
	await _sweep.finished
	_replace(path)
	get_tree().paused = false
	_switching = false
	_raise_curtain()


func reload() -> void:
	open(_path)


## A tela velha sai da memória antes de a nova entrar. Juntas, mesmo por um quadro só, elas não
## cabem nos lugares da placa (Lighting.BODY), e a nova ficava sem corpo nenhum.
func _replace(path: String) -> void:
	_path = path
	for child: Node in _viewport.get_children():
		if child != _curtain_layer:
			_viewport.remove_child(child)
			child.free()
	_viewport.add_child((load(path) as PackedScene).instantiate())


## Fecha a janela ou, com algo por salvar, pergunta. No meio de uma troca de tela, ou entre a
## queda do Giorgino e a tela de derrota, que não aparece com o jogo parado, espera.
func _close() -> void:
	while _switching or _is_falling():
		await get_tree().process_frame
	if _question:
		return
	if not SaveGame.unsaved():
		closed.emit()
		return
	_question = QuitScreen.new()
	_question.confirmed.connect(closed.emit)
	_question.gave_up.connect(_drop_question)
	_below = _viewport.gui_get_focus_owner()
	_viewport.gui_focus_changed.connect(_on_focus_below)
	_viewport.gui_disable_input = true
	_over.show()
	_over_view.add_child(_question)
	_pointer.watch(_over_view)


func _drop_question() -> void:
	_question.queue_free()
	_question = null
	_over.hide()
	_viewport.gui_disable_input = false
	_viewport.gui_focus_changed.disconnect(_on_focus_below)
	if is_instance_valid(_below) and _below.is_visible_in_tree():
		_below.grab_focus()
	_pointer.watch(_viewport)


## Uma tela que chega com a pergunta aberta, como a de derrota, acorda os botões e puxa o cursor.
## A pergunta o pega de volta, e a tela o recebe no fim.
func _on_focus_below(control: Control) -> void:
	_below = control
	_question.take_focus.call_deferred()


func _is_falling() -> bool:
	var hero := Player.find(get_tree())
	return hero != null and hero.is_dead() and not get_tree().paused


## O primeiro quadro de uma tela nova demora mais que os outros. A cortina
## espera por ele, para não abrir aos saltos.
func _raise_curtain() -> void:
	for _i: int in FIRST_FRAMES:
		await get_tree().process_frame
	if _switching:
		return
	_sweep = _curtain.open_from(_curtain_middle(), OPEN_TIME)
	_sweep.tween_callback(_curtain.hide)


func _drop_curtain() -> void:
	if _sweep:
		_sweep.kill()
	_curtain.show()
	_sweep = _curtain.close_on(_curtain_middle(), Spotlight.SHUT, CLOSE_TIME)


## O círculo da cortina fica em volta do Giorgino, ou no meio da tela quando
## ele não aparece.
func _curtain_middle() -> Vector2:
	var hero := Player.find(get_tree())
	if hero and hero.visible:
		return hero.get_global_transform_with_canvas().origin + HERO_MIDDLE
	return SCREEN / 2.0


## Amplia o quadro ao máximo que cabe na janela, centralizado.
func _fit() -> void:
	var ratio := minf(size.x / RENDER.x, size.y / RENDER.y)
	for frame: Control in [_frame, _over]:
		frame.scale = Vector2.ONE * ratio
		frame.position = ((size - Vector2(RENDER) * ratio) / 2.0).round()
	_pointer.fit(ratio)
