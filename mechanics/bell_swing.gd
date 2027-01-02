class_name BellSwing
extends RefCounted
## O guizo que pende do gancho de ferro (tools/pixel/models/jingle.py): o clarão e o balanço
## do golpe, os arcos do toque e a sacudida miúda de quem ainda espera um. É só desenho.

const SHEET := preload("res://art/jingle_bell.res")
const PEAL := preload("res://art/jingle_peal.res")
## O meio do guizo parado, a partir da base do gancho, e a largura da sombra dos dois.
const HEART := Vector2(5.0, -15.0)
const SHADOW := 28.0
## A base que barra, a mesma nos dois guizos.
const SIZE := Vector2(22.0, 14.0)
## Os graus do guizo em cada quadro da folha, do lado do poste ao lado livre (SWING).
const TILTS: Array[int] = [-17, -13, -9, -6, -3, 0, 3, 6, 9, 13, 18, 23, 28]
## Os ticks em que ele chega a cada ponta do balanço, até parar, e quanto alcança nela, com o
## sinal do lado. O som do guizo bate nos mesmos ticks (tools/sfx.py).
const BEATS: Array[int] = [0, 6, 13, 21, 30, 45]
const REACH: Array[float] = [1.0, -0.62, 0.38, -0.22, 0.1, 0.0]
const REST := 45
## Graus do golpe que o toca, do que só o empurra e da sacudida miúda, que vem de tantos em
## tantos ticks. Do lado do poste há menos espaço.
const STRUCK := 28.0
const NUDGED := 11.0
const STIRRED := 6.0
const STIR_EVERY := 150
const POST_SIDE := 0.6
## Em quantas pontas do balanço ele solta os arcos, e por quantos ticks fica claro.
const PEALS := 3
const FLASH_TICKS := 6

var _struck_tick := -1000
var _force := 0.0
## O lado da primeira ponta, 1 ou -1, e a cor dos arcos.
var _side := 1.0
var _peal := &""
## Se o clarão estava aceso no último tick. Um empurrão no meio dele o apagava sem
## zerar o shader, e o guizo ficava claro para sempre.
var _lit := false


## Monta o guizo em node: a base que barra, a luz do corpo e a lâmpada de alcance reach, na
## cor color. Devolve a lâmpada.
static func mount(node: CollisionObject2D, reach: float, color: Color) -> Lighting.Source:
	node.collision_layer = Layers.SCENERY
	node.add_child(BoxShape.standing(SIZE))
	node.material = Lighting.BODY
	return Lighting.add(node, reach, color, 0.1, HEART)


## Um golpe na direção dada toca o guizo, e os arcos saem na cor em que ele ficou.
func ring(direction: Vector2, color: StringName, force := STRUCK) -> void:
	_struck_tick = Clock.tick
	_side = -1.0 if direction.x < 0.0 else 1.0
	_peal = color
	_force = force


## O golpe que não o aciona só o empurra.
func nudge(direction: Vector2) -> void:
	ring(direction, &"", NUDGED)


## A cada tick de node: o clarão do toque e o desenho novo, se ele se mexe. eager é o que
## ainda espera um golpe.
func step(node: Node2D, eager: bool) -> void:
	var since := _since()
	var flashing := _peal and since <= FLASH_TICKS
	if flashing:
		var flash := 0.8 * (1.0 - float(since) / FLASH_TICKS)
		node.set_instance_shader_parameter(&"flash", Color(1.0, 1.0, 1.0, flash))
	elif _lit:
		node.set_instance_shader_parameter(&"flash", Color(1.0, 1.0, 1.0, 0.0))
	_lit = flashing
	if since <= REST + 1 or (eager and _stir(node) <= REST + 1):
		node.queue_redraw()


## Desenha o guizo no _draw de node, no quadro do balanço.
func draw(node: Node2D, clip: StringName, eager: bool) -> void:
	var tilt := _tilt(_since()) * _force * _side
	if eager and _since() >= REST:
		tilt = _tilt(_stir(node)) * STIRRED
	if tilt < 0.0:
		tilt *= POST_SIDE
	Footing.stand(node, SHEET, SHEET.frame(clip, _nearest(tilt)), SHADOW)
	if not _peal:
		return
	for beat: int in PEALS:
		var age := _since() - BEATS[beat]
		if age >= 0 and age < PEAL.duration(_peal):
			PEAL.draw(node, PEAL.frame(_peal, age), HEART, REACH[beat] * _side < 0.0)


func _since() -> int:
	return Clock.tick - _struck_tick


## Ticks desde que o guizo parado se mexeu sozinho.
func _stir(node: Node2D) -> int:
	return CellLot.since_turn(ChapterMap.cell_of(node.global_position), STIR_EVERY)


## Onde ele está entre uma ponta do balanço e a outra, de 1 a -1.
static func _tilt(since: int) -> float:
	if since >= REST:
		return 0.0
	var beat := BEATS.bsearch(since, false) - 1
	var share := float(since - BEATS[beat]) / (BEATS[beat + 1] - BEATS[beat])
	return lerpf(REACH[beat], REACH[beat + 1], smoothstep(0.0, 1.0, share))


## O quadro da folha mais perto do ângulo.
static func _nearest(tilt: float) -> int:
	var best := 0
	for index: int in TILTS.size():
		if absf(TILTS[index] - tilt) < absf(TILTS[best] - tilt):
			best = index
	return best
