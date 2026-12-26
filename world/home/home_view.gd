class_name HomeView
extends Node2D
## O desenho da casa do Giorgino por dentro (tools/pixel/home.py): a sala inteira numa imagem só
## e, por cima, o que se mexe nela, o fogo da lareira e o disco da vitrola.
##
## Nada aqui se usa, mas nenhum enfeite precisa recuar como os das dungeons: na casa não há o que
## procurar. As cores só perdem um pouco da viveza.

const ROOM := preload("res://art/home_room.res")
const FIRE := preload("res://art/home_fire.res")
const RECORD := preload("res://art/home_record.res")
const FIRE_AT := Vector2(320.0, 72.0)
const RECORD_AT := Vector2(601.0, 62.0) * ArtTexture.PIXEL
## O vão da porta no mapa, em cima das duas casas de saída.
const DOOR_AT := Vector2(284.0, 288.0)

## O escuro da sala, que é pouco, e as luzes dela: a lareira, o abajur e a janela. A da porta é a
## de toda saída.
const AMBIENT := Color(0.84, 0.79, 0.80)
const HEARTH_AT := Vector2(320.0, 78.0)
const LAMP := Color("#ffcf72")
const LAMP_AT := Vector2(455.0, 46.0)
const DAY := Color("#f4ead2")
const WINDOW_AT := Vector2(252.0, 112.0)


func _ready() -> void:
	add_child(Loops.of(FIRE, [FIRE_AT]))
	add_child(Loops.of(RECORD, [RECORD_AT]))
	Lighting.current.ambient = AMBIENT
	Lighting.add(self, 150.0, Lighting.FIRE, 0.14, HEARTH_AT)
	Lighting.add(self, 76.0, LAMP, 0.0, LAMP_AT)
	Lighting.add(self, 84.0, DAY, 0.0, WINDOW_AT)
	Lighting.add(self, ExitDoor.LIGHT_REACH, ExitDoor.LIGHT, 0.0, DOOR_AT + Vector2(36.0, 0.0))


func _draw() -> void:
	draw_texture(ROOM, Vector2.ZERO)
	var beam := ExitDoor.BEAM.get_size()
	draw_texture(ExitDoor.BEAM, DOOR_AT + Vector2((ExitDoor.SIZE.x - beam.x) / 2.0, -beam.y))
	draw_texture(ExitDoor.TEXTURE, DOOR_AT)
