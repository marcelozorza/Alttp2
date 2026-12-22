class_name MechDoor
extends SwitchDoor
## Porta de mecanismo: a grade de ferro com as travessas na cor do que a abre
## e um medalhão com o emblema.
## Quem decide quando ela abre é mechanics/room_mechanisms.gd.
##
## - SHUTTER (vermelha): fecha quando o personagem entra numa arena e abre
##   quando o último inimigo da última leva morre.
## - BARRIER (azul) e BARRIER_ALT (laranja): trocam de estado a cada golpe no
##   cristal da sala. Uma abre quando a outra fecha.
## - TORCH_DOOR (amarela): abre com todas as tochas da sala acesas.
## - TIMED_GATE (verde): aberta por alguns segundos depois de a placa de
##   pressão da sala ser pisada.
## - EYE_DOOR (lilás, com o olho): abre de vez com os olhos de pedra
##   da sala abertos pelo osso bumerangue.
## - PINWHEEL_DOOR (verde-água): abre de vez quando todos os
##   cata-ventos da sala giram.

const SHEETS := {
	ChapterMap.Block.SHUTTER: preload("res://art/gate_shutter.res"),
	ChapterMap.Block.BARRIER: preload("res://art/gate_barrier.res"),
	ChapterMap.Block.BARRIER_ALT: preload("res://art/gate_barrier_alt.res"),
	ChapterMap.Block.TORCH_DOOR: preload("res://art/gate_torch.res"),
	ChapterMap.Block.TIMED_GATE: preload("res://art/gate_timed.res"),
	ChapterMap.Block.EYE_DOOR: preload("res://art/gate_eye.res"),
	ChapterMap.Block.PINWHEEL_DOOR: preload("res://art/gate_pinwheel.res"),
}

## Tipo do bloqueio, um ChapterMap.Block.
var kind := ChapterMap.Block.SHUTTER


## Abre sem som nem animação, para a porta que começa aberta.
func open_silently() -> void:
	open = true
	_closing = false
	_shape.set_deferred("disabled", true)
	queue_redraw()


func _sheet() -> SpriteSheet:
	return SHEETS[kind]
