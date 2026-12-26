class_name Bush
extends Sprite2D
## Moita do mundo de fora. Não barra ninguém: o Giorgino passa por dentro, com as folhas até o
## peito, e ela balança e faz barulho (pedido de Marcelo em 2026-12-26: "Ele passa por dentro e
## tem um som de folhas"). Vale para toda moita, e o que fecha um caminho no mundo é pedra,
## tronco ou cerca. A casa em que ela fica não barra (world/overworld/overworld.gd).
##
## São dois desenhos iguais, um atrás e outro na frente de quem está dentro dela. O da frente
## só mostra as folhas que ficam abaixo do peito dele (cut, em world/overworld/sway.gdshader).

const GROUP := &"bushes"
## O nome das sequências dela em world_props.
const CLIPS := "bush"
## Até onde as folhas alcançam o pé do Giorgino, a partir da base do desenho: para a frente,
## para trás e para os lados, em pixels.
const DEPTH := 6.0
const BACK := 14.0
const HALF_WIDTH := 18.0
## Altura do Giorgino que as folhas da frente cobrem, em pixels.
const COVERS := 8.0
## Passos, em pixels, entre um barulho e outro.
const STRIDE := 26.0
## Quanto ela se inclina, em radianos, por quantos ticks e quanto a onda anda em cada um.
const LEAN := 0.16
const SHAKE_TICKS := 32
const SHAKE_SPEED := 0.55

## Quantas vezes já fez barulho.
var rustles := 0

var _back := Sprite2D.new()
var _is_inside := false
var _last_spot := Vector2.ZERO
var _walked := 0.0
var _shake_tick := -SHAKE_TICKS
var _shake_side := 1.0


## Parte a moita em duas, com o desenho no mesmo lugar: behind é o material da de trás, e front,
## o da outra.
func split(behind: Material, front: Material) -> void:
	_back.texture = texture
	_back.region_enabled = true
	_back.region_rect = region_rect
	_back.centered = false
	_back.offset = offset + Vector2(0.0, BACK)
	_back.position = position - Vector2(0.0, BACK)
	_back.material = behind
	add_sibling(_back)
	material = front
	position.y += DEPTH
	offset.y -= DEPTH


func _ready() -> void:
	add_to_group(GROUP)


func _physics_process(_delta: float) -> void:
	var player := Player.find(get_tree())
	if player:
		_feel(player)
	var age := Clock.tick - _shake_tick
	var left := maxf(1.0 - float(age) / SHAKE_TICKS, 0.0)
	skew = sin(age * SHAKE_SPEED) * LEAN * left * left * _shake_side
	# As duas se inclinam em volta do mesmo pé.
	_back.skew = skew
	_back.position.x = position.x + sin(skew) * (BACK + DEPTH)


## O Giorgino mexe as folhas ao entrar e a cada passada lá dentro. Parado ou no ar, não.
func _feel(player: Player) -> void:
	var spot := player.global_position
	var was_inside := _is_inside
	_is_inside = _reaches(spot) and not player.is_airborne()
	if _is_inside and was_inside:
		_walked += spot.distance_to(_last_spot)
	if _is_inside and (not was_inside or _walked >= STRIDE):
		_walked = 0.0
		rustles += 1
		_shake_tick = Clock.tick
		_shake_side = 1.0 if spot.x >= _last_spot.x else -1.0
		Sfx.play(&"bush_rustle", self)
	_last_spot = spot


func _reaches(spot: Vector2) -> bool:
	var gap := spot - (global_position - Vector2(0.0, DEPTH))
	return absf(gap.x) <= HALF_WIDTH and gap.y >= -BACK and gap.y <= DEPTH
