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

@onready var _frame: SubViewportContainer = $Frame
@onready var _viewport: SubViewport = $Frame/View
@onready var _curtain_layer: CanvasLayer = $Frame/View/CurtainLayer


func _ready() -> void:
	current = self
	KeyBindings.load_saved()
	Levels.load_saved()
	process_mode = Node.PROCESS_MODE_ALWAYS
	_viewport.process_mode = Node.PROCESS_MODE_PAUSABLE
	_viewport.global_canvas_transform = Transform2D(0.0, Vector2.ONE * PIXEL_BIAS)
	_frame.size = RENDER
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
	_frame.scale = Vector2.ONE * ratio
	_frame.position = ((size - Vector2(RENDER) * ratio) / 2.0).round()
	_pointer.fit(ratio)
