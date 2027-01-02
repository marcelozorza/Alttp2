class_name PawPrints
extends Node2D
## As pegadas do Giorgino. No chão fofo, a terra, a neve, a areia e a cinza, elas
## ficam marcadas por alguns segundos. No duro só aparecem as da pata molhada, logo
## depois de uma poça. É só desenho.
##
## Um nó só, logo acima do chão. Quem o põe no lugar diz em soil_at de que é o chão
## de cada ponto: uma sequência de paw_print ou um destes três.

## Onde nada marca, o piso duro e a água de uma poça.
const NONE := &""
const HARD := &"hard"
const WATER := &"water"

const SHEET := preload("res://art/paw_print.res")
## Do meio do corpo à pata de cada lado, menos de lado, em que uma está atrás da outra, e do
## meio da pegada à beirada dela, em pixels.
const STANCE := Vector2(3.0, 2.0)
const EDGE := Vector2(4.0, 4.0)
## A sola, a partir da origem do Giorgino.
const SOLE := Vector2(0.0, 6.5)
## Ticks que uma pegada dura e os do fim em que ela some, em tantos degraus.
const LIFE := 270
const FADING := 120
const STEPS := 4
## Passos que a pata segue molhada, cada um mais fraco.
const SOAKED := 7

## De que é o chão num ponto: func(point: Vector2) -> StringName.
var soil_at: Callable

var _prints: Array[Print] = []
## Se ele está no ar, e o último passo que marcou o chão (PlayerArt.footfall).
var _aloft := true
var _step := -1
## Quantos passos a pata ainda tem de água.
var _wet := 0


## Uma pegada: o quadro, o lugar, a força e quando foi feita.
class Print:
	var index: int
	var at: Vector2
	var force: float
	var tick := Clock.tick


func _physics_process(_delta: float) -> void:
	var player := Player.find(get_tree())
	if player:
		_follow(player)
	while _prints and _left(_prints[0]) <= 0:
		_prints.pop_front()
		queue_redraw()
	if _prints and _left(_prints[0]) <= FADING and Clock.tick % (FADING / STEPS) == 0:
		queue_redraw()


## Marca o chão debaixo de cada pé que o Giorgino apoia. Quem chega do ar pousa com os dois.
func _follow(player: Player) -> void:
	var was_aloft := _aloft
	_aloft = player.is_floating() or player.state == Player.State.FALL
	if _aloft:
		return
	var at := player.global_position + SOLE
	if was_aloft:
		_press(at, player.facing, -1.0)
		_press(at, player.facing, 1.0)
	var step := player.art.footfall()
	if step > _step:
		# Para a esquerda o desenho é espelhado, e os pés trocam de lado com ele.
		var is_sword_side := (step % 2 == 0) != (player.facing.x < 0.0)
		_press(at, player.velocity, -1.0 if is_sword_side else 1.0)
	_step = step


## Uma pata no chão, para que lado ela aponta e de que lado do corpo está, 1 ou -1.
func _press(at: Vector2, way: Vector2, side: float) -> void:
	var paw := at + way.normalized().orthogonal() * STANCE * side
	var soil: StringName = soil_at.call(paw - EDGE)
	if soil == WATER:
		_wet = SOAKED
	# Na beirada, metade da pegada cairia no chão do lado.
	if soil in [NONE, WATER] or soil != soil_at.call(paw + EDGE):
		return
	var force := 1.0
	if soil == HARD:
		soil = &"wet"
		force = float(_wet) / SOAKED
	_wet = maxi(_wet - 1, 0)
	if force == 0.0:
		return
	var made := Print.new()
	made.index = SHEET.frame(soil, posmod(roundi(way.angle() / (PI / 4.0)), 8))
	made.at = ArtTexture.pixel(paw)
	made.force = force
	_prints.append(made)
	queue_redraw()


## Ticks que faltam para uma pegada sumir.
func _left(one: Print) -> int:
	return LIFE - (Clock.tick - one.tick)


func _draw() -> void:
	for one: Print in _prints:
		var step := ceilf(minf(float(_left(one)) / FADING, 1.0) * STEPS)
		SHEET.draw(self, one.index, one.at, false, Color(Color.WHITE, one.force * step / STEPS))
