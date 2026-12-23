class_name SteadyWind
extends RefCounted
## O sopro seguido da ventarola (items/hand_fan.gd) em quem o recebe: a parede de
## fogo, o anel do espantalho e o cata-vento. Um tick sem sopro recomeça a conta.

## Ticks de sopro que bastam, os que já vieram e o último deles.
var _needed: int
var _felt := 0
var _last := -1000


func _init(seconds: float) -> void:
	_needed = GameMath.ticks(seconds)


## Conta o sopro deste tick, uma vez só. Verdadeiro quando ele já durou o bastante.
func feel() -> bool:
	if _last != Clock.tick:
		if not is_blowing():
			forget()
		_last = Clock.tick
		_felt += 1
	return _felt >= _needed


func forget() -> void:
	_felt = 0


func is_blowing() -> bool:
	return Clock.tick - _last <= 1


## Quanto do sopro já veio, de 0 a 1. Sem vento, nada.
func share() -> float:
	return float(_felt) / _needed if is_blowing() else 0.0
