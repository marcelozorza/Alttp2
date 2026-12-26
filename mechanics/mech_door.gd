class_name MechDoor
extends SwitchDoor
## Porta de mecanismo: a grade com as estacas esmaltadas na cor do que a abre e a
## cabeça que diz o que é.
## Quem decide quando ela abre é mechanics/room_mechanisms.gd.
##
## - SHUTTER (vermelha, com a bola de espinhos): fecha quando o personagem entra numa arena e abre
##   quando o último inimigo da última leva morre.
## - BARRIER (guizo azul) e BARRIER_ALT (guizo laranja): trocam de estado a cada golpe no
##   guizo da sala. Uma abre quando a outra fecha.
## - TORCH_DOOR (dourada, com a chama): abre com todas as tochas da sala acesas.
## - TIMED_GATE (verde, com o mostrador): aberta por alguns segundos depois de a placa de
##   pressão da sala ser pisada, e avisa antes de fechar (warn).
## - EYE_DOOR (guizo roxo): abre de vez com os guizos roxos da sala tocados.
## - PINWHEEL_DOOR (verde-água, com o cata-vento): abre de vez quando todos os
##   cata-ventos da sala travam.
##
## As duas últimas, quando pedem mais de um, têm na soleira uma lâmpada para cada um, que se
## acende com ele e não se apaga mais. Marcelo girou três dos quatro cata-ventos do moinho sem
## saber o que faziam (2026-12-26).

## Começo do nome dos desenhos de cada tipo.
const STYLES := {
	ChapterMap.Block.SHUTTER: &"shutter",
	ChapterMap.Block.BARRIER: &"barrier",
	ChapterMap.Block.BARRIER_ALT: &"barrier_alt",
	ChapterMap.Block.TORCH_DOOR: &"torch",
	ChapterMap.Block.TIMED_GATE: &"timed",
	ChapterMap.Block.EYE_DOOR: &"eye",
	ChapterMap.Block.PINWHEEL_DOOR: &"pinwheel",
}

## A luz de cada tipo quando se move, na cor do esmalte, e a da peça que o abre.
const LIGHTS := {
	ChapterMap.Block.SHUTTER: Color("#d43d40"),
	ChapterMap.Block.BARRIER: Color("#3f84d8"),
	ChapterMap.Block.BARRIER_ALT: Color("#e5571d"),
	ChapterMap.Block.TORCH_DOOR: Lighting.GOLD,
	ChapterMap.Block.TIMED_GATE: Color("#62ab4a"),
	ChapterMap.Block.EYE_DOOR: Color("#aa83e2"),
	ChapterMap.Block.PINWHEEL_DOOR: Color("#3cb09a"),
}

const MARKS := preload("res://art/door_marks.res")
## As que contam o que as abre, uma lâmpada para cada um.
const COUNTED: Array[ChapterMap.Block] = [ChapterMap.Block.EYE_DOOR, ChapterMap.Block.PINWHEEL_DOOR]
## Pixels entre duas lâmpadas, e quanto a fila delas fica abaixo do meio da grade, ou ao lado
## dele na grade de lado, em que as estacas tapam mais.
const MARK_STEP := 16.0
const MARK_BELOW := 10.0
const MARK_ASIDE := 16.0
## Alcance da luz de cada lâmpada acesa. Sem ela, a sombra da sala a apaga.
const MARK_LIGHT := 22.0
## Ticks da câmera diante da lâmpada que se acende, para se contar quantas faltam.
const MARK_READ := 40

## Tipo do bloqueio, um ChapterMap.Block.
var kind := ChapterMap.Block.SHUTTER
## Quantos guizos roxos ou cata-ventos ela pede.
var asks := 0
## Na grade de lado, o lado das lâmpadas: o de onde se chega.
var _aside := MARK_ASIDE

## O tick em que cada lâmpada acendeu, na ordem delas.
var _lamps: Array[int] = []
## Quantas já têm luz.
var _shining := 0


## O que ela pede para abrir. As lâmpadas da grade de lado ficam do lado deles.
func ask_for(triggers: Array) -> void:
	asks = triggers.size()
	var side := 0.0
	for trigger: RoomTrigger in triggers:
		side += trigger.position.x - position.x
	_aside = MARK_ASIDE if side >= 0.0 else -MARK_ASIDE


## Acende as lâmpadas até esta conta. Em silêncio, as de quem volta à dungeon.
func light(count: int, silently := false) -> void:
	while asks > 1 and _lamps.size() < mini(count, asks):
		_lamps.append(-1000 if silently else Clock.tick)
	_pose_posts()


## Quantas lâmpadas já se acenderam.
func lit() -> int:
	return _lamps.size()


## O fio de centelhas do que acaba de ser acionado até a lâmpada dele. Ele para antes dela: com o
## jogo parado, a última centelha ficaria por cima do vidro que se acende.
func trace(cause: Vector2) -> void:
	if _lamps:
		var lamp := _lamp_at(_lamps.size() - 1)
		SparkThread.run(self, cause, lamp.move_toward(cause, MARK_STEP), _style())


func stand_by() -> void:
	for index: int in _lamps.size():
		if _lamps[index] == Clock.tick:
			_lamps[index] = LATER
	super()


func is_waiting() -> bool:
	return _lamps.has(LATER) or super()


## Acende agora as lâmpadas que esperavam.
func come_down() -> void:
	for index: int in _lamps.size():
		if _lamps[index] == LATER:
			_lamps[index] = Clock.tick
			# Com o jogo parado, o clarão não se apagaria, e as que faltam pareceriam acesas.
			if not get_tree().paused:
				Lighting.flash(_lamp_at(index), _light())
			if not open:
				Sfx.play(&"switch_press", self, size)
	_shine()
	super()


func advance() -> void:
	for index: int in _lamps.size():
		if _lamps[index] != LATER:
			_lamps[index] -= 1
	super()


func show_ticks() -> int:
	return super() if open else MARK_READ


func _style() -> StringName:
	return STYLES[kind]


func _light() -> Color:
	return LIGHTS[kind]


func _physics_process(delta: float) -> void:
	super(delta)
	_shine()


## Dá luz às lâmpadas que se acenderam e não esperam a câmera.
func _shine() -> void:
	while _shining < _lamps.size() and _lamps[_shining] != LATER:
		Lighting.add(self, MARK_LIGHT, _light(), 0.0, _lamp_at(_shining) - global_position)
		_shining += 1


## Uma lâmpada ainda se acende.
func _is_moving() -> bool:
	return super() or (_lamps and Clock.tick - _lamps[-1] <= MARKS.duration(_mark(true)))


func _draw() -> void:
	super()
	if asks <= 1:
		return
	# A mais nova por último, porque as faíscas dela passam por cima das vizinhas.
	var order: Array = range(asks)
	if _lamps:
		order.append(order.pop_at(_lamps.size() - 1))
	for index: int in order:
		var frame := MARKS.frame(_mark(false), 0)
		if index < _lamps.size() and _lamps[index] != LATER:
			frame = MARKS.frame(_mark(true), Clock.tick - _lamps[index])
		MARKS.draw(self, frame, _lamp_at(index) - global_position)


func _mark(on: bool) -> StringName:
	return StringName(("on_" if on else "off_") + _style())


## O lugar de uma lâmpada no mundo, na fila centrada na grade.
func _lamp_at(index: int) -> Vector2:
	var along := (index - (asks - 1) / 2.0) * MARK_STEP
	var spot := Vector2(_aside, along) if sideways else Vector2(along, MARK_BELOW)
	return ArtTexture.pixel(middle() + spot)
