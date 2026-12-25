class_name FireWall
extends Obstacle
## Parede de fogo (bloqueio da ventarola, decisão de 2026-12-04): labaredas
## altas que fecham a passagem. Fere quem encosta: empurra para trás e tira
## 1 ponto de vida. Nenhum golpe a apaga, nem a espada nem a chama, que só a
## fazem tremer. Só o sopro da ventarola (items/hand_fan.gd) apaga, com
## BLOW_TIME segundos de sopro seguido. Soprada, a chama baixa, e se o sopro
## para antes do tempo ela volta inteira.
##
## A origem fica no canto superior esquerdo, como todo bloqueio. As chamas
## sobem acima da casa.

const SHEET := preload("res://art/fire_wall.res")
const SMOKE := preload("res://art/smoke.res")
## As línguas de fogo da folha, da maior à menor. Soprada, cada uma passa às menores.
const TONGUES: Array[StringName] = [&"tall", &"wide", &"mid", &"low", &"small", &"ember"]
## As línguas de uma casa, de trás para a frente: o pé, a partir do canto dela (x e y), e
## o tamanho em TONGUES (z). De frente elas formam uma fileira, que passa dos lados da casa
## para emendar na vizinha.
const ABREAST: Array[Vector3] = [
	Vector3(1.0, 29.0, 2.0),
	Vector3(31.0, 29.0, 2.0),
	Vector3(16.0, 29.0, 0.0),
	Vector3(8.0, 33.0, 3.0),
	Vector3(25.0, 33.0, 3.0),
]
## De lado elas vão em zigue-zague, com a frente de cada uma à vista. A casa de baixo é a
## de cima virada ao contrário, para a passagem não mostrar o mesmo fogo repetido.
const UPPER: Array[Vector3] = [
	Vector3(7.0, 5.0, 2.0), Vector3(25.0, 12.0, 2.0), Vector3(12.0, 24.0, 1.0)
]
const LOWER: Array[Vector3] = [
	Vector3(25.0, 5.0, 2.0), Vector3(7.0, 13.0, 2.0), Vector3(21.0, 25.0, 1.0)
]
## Ticks entre o tremular de uma língua e o da seguinte.
const STAGGER := 13
## Segundos de sopro seguido para apagar.
const BLOW_TIME := 0.5
## Quanto a chama baixa com o sopro quase completo.
const BLOWN_SHRINK := 0.5
## Ticks em que a chama apagada afunda até sumir.
const FADE_TICKS := 20
const DAMAGE := 1
## Velocidade com que a chama empurra quem encosta, e a folga do encosto.
const PUSH_SPEED := 260.0
const TOUCH_MARGIN := 3.0
## Até onde a luz vai além do tamanho da parede, em pixels.
const LIGHT_REACH := 70.0
## Meia largura e meia altura dos pés do personagem (player.tscn).
const FEET_HALF := Vector2(12.0, 8.0)

var _wind := SteadyWind.new(BLOW_TIME)
var _light: Lighting.Source


func _ready() -> void:
	super()
	_light = Lighting.add(self, 0.0, Lighting.FIRE, 0.12, size / 2.0)


## Sopro da ventarola, a cada tick.
func blow(_direction: Vector2) -> void:
	if not cleared and _wind.feel():
		cleared = true
		_clear_tick = Clock.tick
		var tiles := Vector2i(size / ChapterMap.TILE)
		for tile: int in tiles.x * tiles.y:
			var at := Vector2(tile % tiles.x + 0.5, tile / tiles.x + 0.9) * ChapterMap.TILE
			OneShot.spawn(self, SMOKE, &"rise", global_position + at)
		Sfx.play(_clear_sound(), self, size)


func _opens_with(_kind: Hit.Kind) -> bool:
	return false


func _deny_sound() -> StringName:
	return &"deny_fire"


func _clear_sound() -> StringName:
	return &"fire_out"


func _clear_animation_ticks() -> int:
	return FADE_TICKS


func _physics_process(delta: float) -> void:
	super(delta)
	if _light:
		_light.radius = (LIGHT_REACH + maxf(size.x, size.y)) * _flame_height()
	if cleared:
		return
	queue_redraw()
	var player := Player.find(get_tree())
	if player and not player.is_dead() and _touches(player.global_position):
		var away := _away(player.global_position)
		player.take_hit(DAMAGE, away, Hit.Kind.FIRE)
		player.add_impact_velocity(away * PUSH_SPEED - player.velocity)


## Diz se os pés do personagem encostam nas chamas.
func _touches(feet: Vector2) -> bool:
	var area := Rect2(global_position, size).grow_individual(
		FEET_HALF.x + TOUCH_MARGIN,
		FEET_HALF.y + TOUCH_MARGIN,
		FEET_HALF.x + TOUCH_MARGIN,
		FEET_HALF.y + TOUCH_MARGIN
	)
	return area.has_point(feet)


## Direção reta da chama para quem encosta, pelo lado de maior folga.
func _away(feet: Vector2) -> Vector2:
	var offset := feet - (global_position + size / 2.0)
	var relative := Vector2(offset.x / size.x, offset.y / size.y)
	if absf(relative.x) > absf(relative.y):
		return Vector2(signf(offset.x), 0.0)
	return Vector2(0.0, 1.0 if offset.y >= 0.0 else -1.0)


## Fração da altura das chamas: baixa com o sopro e afunda ao apagar.
func _flame_height() -> float:
	if cleared:
		return (1.0 - BLOWN_SHRINK) * maxf(0.0, 1.0 - float(_ticks_since_clear()) / FADE_TICKS)
	return 1.0 - BLOWN_SHRINK * _wind.share()


## Língua por língua, de trás para a frente, cada uma no próprio passo e uma sim, uma não
## espelhada, para a parede não parecer carimbo.
func _draw() -> void:
	var height := _flame_height()
	if height <= 0.0:
		return
	var tiles := Vector2i(size / ChapterMap.TILE)
	var smaller := roundi((1.0 - height) * TONGUES.size())
	var count := 0
	for y: int in tiles.y:
		for tongue: Vector3 in _tongues(tiles, y):
			for x: int in tiles.x:
				var foot := Vector2(x, y) * ChapterMap.TILE + Vector2(tongue.x, tongue.y)
				var clip := TONGUES[mini(int(tongue.z) + smaller, TONGUES.size() - 1)]
				var index := SHEET.frame(clip, Clock.tick + count * STAGGER)
				SHEET.draw(self, index, _shake_offset() + ArtTexture.pixel(foot), count % 2 == 1)
				count += 1


func _tongues(tiles: Vector2i, row: int) -> Array[Vector3]:
	if tiles.x >= tiles.y:
		return ABREAST
	return UPPER if row % 2 == 0 else LOWER
