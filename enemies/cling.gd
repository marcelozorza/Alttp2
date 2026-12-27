class_name Cling
extends RefCounted
## O relógio de quem cola num chefe para repetir a espada (pedido de Marcelo em 2026-12-27).
##
## Conta enquanto o Giorgino está na região de onde a espada dele alcança o corpo do chefe, em
## qualquer lado e também no ar. Passado PATIENCE, o chefe deve avisar por WARNING e golpear essa
## mesma região: não há ponto de onde se bate sem risco, e quem reage ao aviso sai dela andando.
##
## A regra é igual para todos os chefes, e o golpe de cada um está em enemies/boss.gd. A conta só
## corre com o chefe em descanso (um golpe de cada vez), e o aviso que começou sempre acaba em
## golpe: o que mais ele fosse fazer na hora espera.

## Segundos que ele deixa o Giorgino bater antes de armar o golpe.
const PATIENCE := 1.0
## Segundos de aviso.
const WARNING := 0.5
## Quantas vezes mais depressa o relógio volta do que anda. Quem sai de verdade o zera, e quem
## só pisa fora por um instante, não.
const FORGETS := 5

var _ticks := 0


## Passa um tick. Diz se a paciência acabou.
func watch(player: Player, base: CollisionShape2D) -> bool:
	if reaches(player, base):
		_ticks += 1
	else:
		_ticks = maxi(_ticks - FORGETS, 0)
	return _ticks > GameMath.ticks(PATIENCE)


func reset() -> void:
	_ticks = 0


## Se a espada do Giorgino, de onde ele está, alcança a base do chefe.
static func reaches(player: Player, base: CollisionShape2D) -> bool:
	if not player:
		return false
	var half := (base.shape as RectangleShape2D).size / 2.0
	var pivot := player.global_position + Sword.BODY_CENTER - base.global_position
	return pivot.distance_to(pivot.clamp(-half, half)) <= Sword.BODY_RADIUS + player.sword.reach
