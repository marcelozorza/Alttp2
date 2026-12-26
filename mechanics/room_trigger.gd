class_name RoomTrigger
extends StaticBody2D
## O que abre de vez as portas de mecanismo de um tipo: a tocha com tempo, o
## guizo de uma vez só e o cata-vento. Com todos os do tipo ligados ao mesmo tempo
## na sala, as portas abrem e nenhum desliga mais (mechanics/room_mechanisms.gd). O guizo e o
## cata-vento já não desligam desde que são acionados.
##
## A origem fica no centro da base, para a ordenação por profundidade.

## Emitido por quem herda, quando liga ou desliga.
@warning_ignore("unused_signal")
signal changed

## Ligado de vez. A tocha com tempo apaga sozinha até a porta abrir.
var held := false


## Ligado agora, de vez ou não.
func is_on() -> bool:
	return held


## O ponto que se acende nele, no mundo, de onde sai o fio de centelhas.
func heart() -> Vector2:
	return global_position


## Liga de vez, sem som nem animação.
func hold() -> void:
	held = true
	queue_redraw()
