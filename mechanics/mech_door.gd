class_name MechDoor
extends SwitchDoor
## Porta de mecanismo: a grade com as estacas esmaltadas na cor do que a abre e a
## cabeça que diz o que é.
## Quem decide quando ela abre é mechanics/room_mechanisms.gd.
##
## - SHUTTER (vermelha, com a bola de espinhos): fecha quando o personagem entra numa arena e abre
##   quando o último inimigo da última leva morre.
## - BARRIER (gema azul) e BARRIER_ALT (gema laranja): trocam de estado a cada golpe no
##   cristal da sala. Uma abre quando a outra fecha.
## - TORCH_DOOR (dourada, com a chama): abre com todas as tochas da sala acesas.
## - TIMED_GATE (verde, com o mostrador): aberta por alguns segundos depois de a placa de
##   pressão da sala ser pisada, e avisa antes de fechar (warn).
## - EYE_DOOR (lilás, com o olho): abre de vez com os olhos de pedra
##   da sala abertos pelo osso bumerangue.
## - PINWHEEL_DOOR (verde-água, com o cata-vento): abre de vez quando todos os
##   cata-ventos da sala giram.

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

## Tipo do bloqueio, um ChapterMap.Block.
var kind := ChapterMap.Block.SHUTTER


func _style() -> StringName:
	return STYLES[kind]


func _light() -> Color:
	return LIGHTS[kind]
