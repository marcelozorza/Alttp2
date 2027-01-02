class_name Pointer
extends Node
## O ponteiro do mouse: a pata do Giorgino vista pela sola, em pixels do tamanho dos do
## jogo. Só aparece enquanto o mouse se mexe. Some depois de um tempo parado, ou
## na hora em que se aperta uma tecla ou o controle, para não ficar no meio da tela
## durante o jogo.
##
## Um clique fora dos botões tiraria o foco de todos, e o teclado e o controle ficariam
## sem de onde partir. Quem tinha o foco o recebe de volta. E a direção que já vinha
## apertada do jogo não anda no menu que abre: quem caía ou saía da dungeon segurando
## para baixo achava o foco no último botão, que é o de sair.

const ART := preload("res://art/ui_pointer.res")
## A ponta do dedo mais comprido, em pixels de arte.
const TIP := Vector2(7.0, 1.0)
## Segundos parado até sumir.
const REST := 2.0

## Onde as telas aparecem.
var _view: Viewport
var _focused: Control
## A tecla que se repete foi apertada antes de a tela abrir.
var _stale := false
var _left := 0.0


func _init(view: Viewport) -> void:
	watch(view)


## Passa a cuidar do foco de outra tela, a que fica por cima ou a de baixo quando ela fecha. A
## direção que já vinha apertada não anda nela.
func watch(view: Viewport) -> void:
	if _view:
		_view.gui_focus_changed.disconnect(_on_focus_changed)
	_view = view
	_view.gui_focus_changed.connect(_on_focus_changed)
	_focused = _view.gui_get_focus_owner()
	_stale = true


func _ready() -> void:
	_reveal(false)


func _input(event: InputEvent) -> void:
	if event is InputEventMouse:
		_left = REST
		_reveal(true)
		if event is InputEventMouseButton:
			_return_focus.call_deferred()
	elif event.is_echo():
		if _stale:
			get_viewport().set_input_as_handled()
	elif event.is_pressed():
		_stale = false
		_reveal(false)


func _process(delta: float) -> void:
	_left -= delta
	if _left <= 0.0:
		_reveal(false)


## Refaz o ponteiro na ampliação da tela.
func fit(zoom: float) -> void:
	if not DisplayServer.has_feature(DisplayServer.FEATURE_CUSTOM_CURSOR_SHAPE):
		return
	var scale := maxi(roundi(zoom), 1)
	var image := ART.get_image()
	image.resize(image.get_width() * scale, image.get_height() * scale, Image.INTERPOLATE_NEAREST)
	Input.set_custom_mouse_cursor(
		ImageTexture.create_from_image(image), Input.CURSOR_ARROW, TIP * scale
	)


func _reveal(shown: bool) -> void:
	set_process(shown)
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE if shown else Input.MOUSE_MODE_HIDDEN


## O foco só vem de um botão que não está mais ali quando a tela é outra.
func _on_focus_changed(control: Control) -> void:
	if not _is_focused_shown():
		_stale = true
	_focused = control


func _return_focus() -> void:
	if _view.gui_get_focus_owner() == null and _is_focused_shown():
		_focused.grab_focus()


func _is_focused_shown() -> bool:
	return is_instance_valid(_focused) and _focused.is_visible_in_tree()
