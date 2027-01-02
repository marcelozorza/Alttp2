class_name Fan
extends StaticBody2D
## Ventilador: um pilar que sopra sem parar numa direção fixa
## (mechanics/wind.gd). Não fere nem morre. O vento empurra o personagem e
## carrega a bomba solta no chão até onde não se chega a pé. Só sopra com o
## personagem na sala (set_active).
##
## O tambor de ferro fica virado para onde sopra, com uma seta de bronze no
## alto no mesmo rumo, e a hélice gira quando está ligado.
##
## A origem fica no centro da base, para a ordenação por profundidade.

## Grupo do nó, para o buraco (world/hole_field.gd) saber que casas estão no vento.
const GROUP := &"fans"
const SIZE := Vector2(24.0, 16.0)
## Largura do pé dele, que é reto.
const FOOT := 22.0
const SHEET := preload("res://art/fan.res")
## Ticks entre uma lufada e a seguinte, que emenda nela.
const GUST_TICKS := 60

var direction := Vector2.RIGHT
## O mapa, onde o buraco é escuro. Na torre, em que ele é o céu, fica vazio.
var map: ChapterMap
## A faixa do vento (Wind.band_of).
var band := Rect2()

var _active := false


func _ready() -> void:
	add_to_group(GROUP)
	collision_layer = Layers.SCENERY
	add_child(BoxShape.standing(SIZE))


func set_active(active: bool) -> void:
	_active = active
	queue_redraw()


## Diz se o ponto fica na faixa de vento, com o ventilador ligado ou não.
func reaches(point: Vector2) -> bool:
	return Wind.covers(_axis(), direction, band, point)


## De onde o vento sai: o meio da casa, e não a base do pilar, que fica embaixo dele.
func _axis() -> Vector2:
	return global_position - Vector2(0.0, SIZE.y / 2.0)


func _physics_process(delta: float) -> void:
	if not _active:
		return
	Wind.push(get_tree(), _axis(), direction, band, delta)
	if Clock.tick % GUST_TICKS == 0:
		Sfx.play(&"fan_gust", self)
	queue_redraw()


func _draw() -> void:
	if _active and direction.y < 0.0:
		Wind.draw(self, direction, band, map)
	var index := SHEET.frame(SHEET.clip_for(&"spin", direction), Clock.tick if _active else 0)
	Footing.stand_box(self, SHEET, index, FOOT, Vector2.ZERO, direction.x < 0.0)
	if _active and direction.y >= 0.0:
		Wind.draw(self, direction, band, map)
