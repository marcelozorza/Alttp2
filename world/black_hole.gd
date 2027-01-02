class_name BlackHole
extends Loops
## O redemoinho de um buraco negro, lá no fundo dele. Da borda para dentro o buraco é como os
## outros, com a parede que some no escuro, e só lá embaixo, pequeno e longe, gira um círculo
## violeta de miolo preto (Marcelo, 2026-12-27: "A gente está vendo ele lá embaixo, lá longe").
## Ele fica embaixo do chão, que o corta na borda, e não mexe em nada do que está em volta.
##
## Ele acompanha uma parte do passo da câmera e por isso passa mais devagar que o piso, como o
## andar de baixo da torre (FloorBelow). Com o Giorgino na beira, fica no meio da boca.
##
## É só desenho: quem cai e quem passa por cima é com o HoleField. Quem é sugado desce girando
## até ele (swirl).

const GROUP := &"black_holes"
const WHIRL := preload("res://art/black_hole.res")
## Quanto a parede do norte e as outras bordas tapam da boca, em pixels do mundo.
const BACK := 42.0
const BRINK := 10.0
## Quanto do passo da câmera ele acompanha perto da boca.
const FOLLOW := 0.25
## Voltas de quem é sugado a cada vez que chega 2,7 vezes mais perto do meio.
const TWIST := 0.55
## Ticks entre um sopro do redemoinho e o seguinte, que entra na metade do anterior.
const DRONE_TICKS := 60

var _mouth := Rect2()
## O meio do escuro que se vê pela boca, e a metade do tamanho dele.
var _middle := Vector2.ZERO
var _reach := Vector2.ONE
## O centro da câmera com o Giorgino no meio da boca.
var _rest := Vector2.ZERO


## O buraco em place, em casas. area é a sala dele, em pixels.
func _init(place: Rect2i, area: Rect2) -> void:
	add_to_group(GROUP)
	sheet = WHIRL
	clip = &"spin"
	positions = [Vector2.ZERO]
	_mouth = ChapterMap.pixels_of(place)
	var opening := _mouth.grow_individual(-BRINK, -BACK, -BRINK, -BRINK)
	_middle = opening.get_center()
	_reach = opening.size / 2.0
	_rest = CameraFollow.centered(_mouth.get_center(), area)
	position = ArtTexture.pixel(_middle)


## O redemoinho do buraco em que um ponto está, ou nada.
static func under(tree: SceneTree, point: Vector2) -> BlackHole:
	for hole: BlackHole in tree.get_nodes_in_group(GROUP):
		if hole._mouth.has_point(point):
			return hole
	return null


func _physics_process(delta: float) -> void:
	super(delta)
	var lean := (Stage.view_of(self).get_center() - _rest) * FOLLOW
	# Quanto mais longe a câmera, menos ele ainda anda, para nunca sumir todo embaixo da borda.
	position = ArtTexture.pixel(_middle + lean / (Vector2.ONE + lean.abs() / _reach))
	if Clock.tick % DRONE_TICKS == 0:
		Sfx.play(&"void_pull", self)


## Onde está, na fração gone da queda, quem o buraco sugou em from. Ele desce numa espiral, no
## sentido do giro, até last do caminho entre a borda da boca e o meio do redemoinho.
func swirl(from: Vector2, gone: float, last: float) -> Vector2:
	var out := (from - _middle) / _reach
	var start := log(maxf(out.length(), last))
	var deep := lerpf(start, log(last), gone)
	var share := exp(deep)
	var turned := out.normalized().rotated(TWIST * TAU * (start - deep))
	return _middle.lerp(position, maxf(1.0 - share, 0.0)) + turned * _reach * share
