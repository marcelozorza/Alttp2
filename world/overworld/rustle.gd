class_name Rustle
extends RefCounted
## As folhas que o Giorgino mexe ao andar no meio delas, na moita (world/overworld/bush.gd) e
## no trigo (world/overworld/wheat.gd): ao entrar e a cada passada lá dentro. Parado ou no ar,
## silêncio.

## Passos, em pixels, entre um barulho e outro.
const STRIDE := 26.0
## Por quantos ticks as folhas balançam depois de cada um, e quanto a onda anda em cada tick.
const TICKS := 32
const SPEED := 0.55

## Quantas vezes já fez barulho.
var count := 0

var _is_inside := false
var _last_spot := Vector2.ZERO
var _walked := 0.0
var _tick := -TICKS
var _side := 1.0


## Acompanha o passo do Giorgino. is_among diz se ele está no meio das folhas. O som sai de
## source.
func feel(player: Player, is_among: bool, source: Node2D) -> void:
	var spot := player.global_position
	var was_inside := _is_inside
	_is_inside = is_among and not player.is_airborne()
	if _is_inside and was_inside:
		_walked += spot.distance_to(_last_spot)
	if _is_inside and (not was_inside or _walked >= STRIDE):
		_walked = 0.0
		count += 1
		_tick = Clock.tick
		_side = 1.0 if spot.x >= _last_spot.x else -1.0
		Sfx.play(&"bush_rustle", source)
	_last_spot = spot


## Quanto as folhas estão fora do lugar agora, de -1 a 1.
func swing() -> float:
	var age := Clock.tick - _tick
	var left := maxf(1.0 - float(age) / TICKS, 0.0)
	return sin(age * SPEED) * left * left * _side
