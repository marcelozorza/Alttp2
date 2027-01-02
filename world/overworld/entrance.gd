class_name DungeonEntrance
extends WorldDoor
## Entrada de uma dungeon no mundo, com a fachada dela por cima, para o jogador
## saber qual é qual antes de entrar.
##
## Toda porta tem em cima uma placa com o número da dungeon, em algarismos
## romanos, que é a ordem em que elas se abrem. Fechada, tem uma grade de ferro
## na abertura, que treme ao toque como a porta trancada. Vencida, a placa é de
## ouro, com um brilho que passa de vez em quando, e a luz está acesa lá dentro.
## Na primeira volta depois da vitória, é a relíquia que salta e a doura
## (world/overworld/relic_leap.gd).

signal entered(chapter: int)

enum Mode { LOCKED, OPEN, DONE }

## Fachada de cada dungeon, da primeira à última.
const SHEETS: Array[SpriteSheet] = [
	preload("res://art/entrance_castle.res"),
	preload("res://art/entrance_ice.res"),
	preload("res://art/entrance_ruins.res"),
	preload("res://art/entrance_kennel.res"),
	preload("res://art/entrance_windmill.res"),
	preload("res://art/entrance_sky_tower.res"),
	preload("res://art/entrance_mine.res"),
	preload("res://art/entrance_keep.res"),
]
## Luzes de cada fachada: ponto a partir da origem, raio e cor.
const LIGHTS := {
	1: [[Vector2(-28.0, -34.0), 64.0, WARM], [Vector2(28.0, -34.0), 64.0, WARM]],
	4: [[Vector2(-47.0, -28.0), 40.0, WARM], [Vector2(47.0, -28.0), 40.0, WARM]],
	5: [[Vector2(-16.0, -52.0), 40.0, WARM], [Vector2(16.0, -52.0), 40.0, WARM]],
	6: [[Vector2(0.0, -108.0), 72.0, WARM]],
	7: [[Vector2(-34.0, -28.0), 72.0, WARM], [Vector2(34.0, -28.0), 72.0, WARM]],
	8: [[Vector2(0.0, -46.0), 72.0, EMBER]],
}
## A luz da porta das que já brilham por dentro antes da vitória: raio e cor.
const GLOWING := {2: [72.0, COLD], 8: [56.0, EMBER]}
const COLD := Color("#5cb8f5")
const EMBER := Color("#e5571d")
## As pás do moinho giram presas ao eixo, na frente da torre.
const BLADES := preload("res://art/mill_blades.res")
const BLADES_CHAPTER := 5
const BLADES_HUB := Vector2(0.0, -70.0)
## A placa do número e a altura do meio dela em cada fachada, em pixels de arte acima da
## soleira. No moinho ela fica no eixo das pás.
const PLATE := preload("res://art/dungeon_plate.res")
const PLATE_HEIGHTS: Array[int] = [80, 80, 86, 86, 105, 74, 78, 96]
## A base que barra nas fachadas mais largas que a porta e sem mata dos lados: no moinho, a
## parede de pedra. Os sacos de grão ficam de fora, para o trigo dos lados seguir inteiro.
const BASES := {5: Vector2(-35.0, 35.0)}
## Ticks entre um brilho e outro no ouro, e quanto o de cada dungeon se adianta ao da seguinte.
const GLEAM_EVERY := 300
const GLEAM_LEAD := 37
const SHAKE_COOLDOWN_TICKS := 30
## O grupo das entradas e até onde, a partir da soleira, o HUD diz o nome de uma delas.
const GROUP := &"dungeon_entrances"
const NEAR := 112.0

## As placas que o jogador já viu douradas nesta sessão, uma por bit: a relíquia só salta
## uma vez.
static var _seen_gold := 0

## Número do capítulo que a entrada abre.
var chapter := 1
var mode := Mode.LOCKED
## Se é dela que o Giorgino acabou de sair.
var just_left := false

## O tick em que a placa vira ouro e a luz acende.
var _gold_tick := 0
var _shake_tick := -1000


func _ready() -> void:
	super()
	add_to_group(GROUP)
	for light: Array in LIGHTS.get(chapter, []):
		Lighting.add(self, light[1], light[2], FLICKER, light[0])
	if mode == Mode.DONE:
		_gild()
	else:
		_seen_gold &= ~(1 << chapter)
		_light_door(GLOWING.get(chapter, []))


## O nome da entrada mais perto do Giorgino, ou nada longe de todas e dentro de casa. A Geleira e
## a Torre ficam a menos de duas distâncias uma da outra: no meio, vale a mais próxima.
static func name_near(player: Player) -> String:
	var nearest := NEAR
	var label := ""
	for entrance: DungeonEntrance in player.get_tree().get_nodes_in_group(GROUP):
		var distance := entrance.global_position.distance_to(player.global_position)
		if distance < nearest:
			nearest = distance
			label = ChapterData.name_of(entrance.chapter)
	return label


## Vencida: o ouro já está lá ou, na primeira volta depois da vitória, chega com a relíquia.
func _gild() -> void:
	var seen := _seen_gold & (1 << chapter) != 0
	_seen_gold |= 1 << chapter
	if seen or not just_left:
		_gold_tick = Clock.tick - (chapter + 1) * GLEAM_LEAD
		_light_door(DOOR_LIGHT)
		return
	_gold_tick = Clock.tick + RelicLeap.HELD_TICKS + RelicLeap.LEAP_TICKS
	var leap := RelicLeap.new(_plate_place())
	leap.struck.connect(_light_door.bind(DOOR_LIGHT))
	add_child(leap)


func _plate_place() -> Vector2:
	return Vector2(0.0, -PLATE_HEIGHTS[chapter - 1] * ArtTexture.PIXEL)


func _physics_process(delta: float) -> void:
	super(delta)
	var spinning := chapter == BLADES_CHAPTER
	if spinning or Clock.tick - _shake_tick <= BlockArt.SHAKE_TICKS or mode == Mode.DONE:
		queue_redraw()


func _base() -> Vector2:
	return BASES.get(chapter, super())


func _touched() -> void:
	if mode != Mode.LOCKED:
		super()
		entered.emit(chapter)
	elif Clock.tick - _shake_tick > SHAKE_COOLDOWN_TICKS:
		_shake_tick = Clock.tick
		Sfx.play(&"door_locked")


func _draw() -> void:
	var sheet := SHEETS[chapter - 1]
	sheet.draw(self, sheet.frame(&"open", 0))
	if mode == Mode.LOCKED:
		sheet.draw(self, sheet.frame(&"gate", 0), BlockArt.shake_offset(_shake_tick))
	var golden := Clock.tick - _gold_tick
	var done := mode == Mode.DONE and golden >= 0
	if done:
		sheet.draw(self, sheet.frame(&"lit", golden))
	if chapter == BLADES_CHAPTER:
		BLADES.draw(self, BLADES.frame(&"spin", Clock.tick), BLADES_HUB)
	var plate := PLATE.frame(&"stone", chapter - 1)
	if done:
		plate = PLATE.frame(StringName("gold_%d" % chapter), golden % GLEAM_EVERY)
	PLATE.draw(self, plate, _plate_place())
