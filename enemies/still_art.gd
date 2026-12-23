class_name StillArt
extends CreatureArt
## Cópia parada do desenho de um inimigo ou chefe da sala que o Giorgino
## acabou de deixar. A sala ainda está à vista enquanto a câmera desliza, e
## sem a cópia todos sumiriam dela de uma vez.
##
## É só desenho: o de verdade já voltou ao lugar dele e está desligado.

const GROUP := &"still_art"
## Ticks até a câmera deixar a sala para trás.
const LASTS := 45

var _born_tick := 0


## Põe a cópia no lugar do desenho, ao lado do dono dele.
static func leave(art: CreatureArt) -> void:
	var still := StillArt.new()
	still.sheet = art.sheet
	still.bar_width = art.bar_width
	still.bar_color = art.bar_color
	still.shadow_width = art.shadow_width
	still.bar_shown = art.bar_shown
	still.dizzy = art.dizzy
	still.lift = art.lift
	still.shake = art.shake
	still.life = art.life
	art.get_parent().add_sibling(still)
	still.global_position = art.global_position
	still._clip = art._clip
	still._index = art._index
	still._flipped = art._flipped
	Footing.plant(still._body, still, art._foot)
	still._drawn_life = art._drawn_life
	still._head = art._head
	still._show_frame()


func _ready() -> void:
	super()
	_born_tick = Clock.tick
	add_to_group(GROUP)


func _physics_process(_delta: float) -> void:
	if Clock.tick - _born_tick > LASTS:
		queue_free()
