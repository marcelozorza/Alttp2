class_name DungeonEntrance
extends StaticBody2D
## Entrada de uma dungeon no mundo: duas casas de largura, com a fachada da
## dungeon por cima, para o jogador saber qual é qual antes de entrar. O
## personagem entra ao encostar nela vindo do sul.
##
## Toda porta tem em cima um medalhão de pedra com uma pata gravada. Fechada,
## tem uma grade de ferro na abertura, que treme ao toque como a porta
## trancada. Vencida, o medalhão é de ouro, com um brilho que passa de vez em
## quando, e a luz está acesa lá dentro. Na primeira volta depois da vitória, é
## a relíquia que salta e o doura (world/overworld/relic_leap.gd). A origem
## fica no meio da soleira, para a ordenação por profundidade.

signal entered(chapter: int)

enum Mode { LOCKED, OPEN, DONE }

## Fachada de cada dungeon, pelo número do capítulo.
const SHEETS: Array[SpriteSheet] = [
	preload("res://art/entrance_cave.res"),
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
	0: [[Vector2(-32.0, -26.0), 64.0, WARM], [Vector2(32.0, -26.0), 64.0, WARM]],
	1: [[Vector2(-28.0, -34.0), 64.0, WARM], [Vector2(28.0, -34.0), 64.0, WARM]],
	5: [[Vector2(-16.0, -52.0), 40.0, WARM], [Vector2(16.0, -52.0), 40.0, WARM]],
	6: [[Vector2(0.0, -108.0), 72.0, WARM]],
	7: [[Vector2(-34.0, -28.0), 72.0, WARM], [Vector2(34.0, -28.0), 72.0, WARM]],
	8: [[Vector2(0.0, -46.0), 72.0, EMBER]],
}
## A luz que sai da porta, onde ela já brilha antes da vitória, e a de toda dungeon vencida:
## raio e cor.
const DOOR := Vector2(0.0, -8.0)
const DOOR_LIGHTS := {2: [72.0, COLD], 8: [56.0, EMBER]}
const DONE_LIGHT := [56.0, WARM]
const WARM := Color("#ffcf52")
const COLD := Color("#5cb8f5")
const EMBER := Color("#e5571d")
const FLICKER := 0.12
## As pás do moinho giram presas ao eixo, na frente da torre.
const BLADES := preload("res://art/mill_blades.res")
const BLADES_CHAPTER := 5
const BLADES_HUB := Vector2(0.0, -70.0)
## O medalhão de ouro vai por cima do de pedra, que é parte da fachada. As alturas do meio
## dele, em pixels de arte acima da soleira, vêm de tools/pixel/models/entrances.py (MEDALS).
## No moinho ele fica no eixo das pás.
const MEDAL := preload("res://art/medal.res")
const MEDALS: Array[int] = [66, 65, 63, 74, 60, 105, 60, 60, 84]
## Ticks entre um brilho e outro no ouro, e quanto o de cada dungeon se adianta ao da seguinte.
const GLEAM_EVERY := 300
const GLEAM_LEAD := 37
const SIZE := Vector2(64.0, 32.0)
const SHAKE_COOLDOWN_TICKS := 30
const TOUCH_MARGIN := 4.0

## As que o jogador já viu douradas nesta sessão, uma por bit: a relíquia só salta uma vez.
static var _seen_gold := 0

## Número do capítulo que a entrada abre.
var chapter := 1
var mode := Mode.LOCKED
## Se é dela que o Giorgino acabou de sair.
var just_left := false

var _touch: Area2D
## O tick em que o medalhão vira ouro e a luz acende.
var _gold_tick := 0
var _shake_tick := -1000
var _used := false


func _ready() -> void:
	add_child(BoxShape.standing(SIZE))
	# Só a soleira chama: quem passa rente à lateral da fachada segue o caminho dele.
	_touch = BoxShape.touch_area(BoxShape.make(Vector2(SIZE.x, TOUCH_MARGIN * 2.0)))
	add_child(_touch)
	for light: Array in LIGHTS.get(chapter, []):
		Lighting.add(self, light[1], light[2], FLICKER, light[0])
	if mode == Mode.DONE:
		_crown()
	else:
		_seen_gold &= ~(1 << chapter)
		_light_door(DOOR_LIGHTS.get(chapter, []))


## Vencida: o ouro já está lá ou, na primeira volta depois da vitória, chega com a relíquia.
func _crown() -> void:
	var seen := _seen_gold & (1 << chapter) != 0
	_seen_gold |= 1 << chapter
	if seen or not just_left:
		_gold_tick = Clock.tick - (chapter + 1) * GLEAM_LEAD
		_light_door(DONE_LIGHT)
		return
	_gold_tick = Clock.tick + RelicLeap.HELD_TICKS + RelicLeap.LEAP_TICKS
	var leap := RelicLeap.new(_medal_place())
	leap.struck.connect(_light_door.bind(DONE_LIGHT))
	add_child(leap)


func _light_door(light: Array) -> void:
	if light:
		Lighting.add(self, light[0], light[1], FLICKER, DOOR)


func _medal_place() -> Vector2:
	return Vector2(0.0, -MEDALS[chapter] * ArtTexture.PIXEL)


func _physics_process(_delta: float) -> void:
	var now := Clock.tick
	if not _used:
		for body: Node2D in _touch.get_overlapping_bodies():
			if body is Player:
				_touched(now)
	var spinning := chapter == BLADES_CHAPTER
	if spinning or now - _shake_tick <= BlockArt.SHAKE_TICKS or mode == Mode.DONE:
		queue_redraw()


func _touched(now: int) -> void:
	if mode == Mode.LOCKED:
		if now - _shake_tick > SHAKE_COOLDOWN_TICKS:
			_shake_tick = now
			Sfx.play(&"door_locked")
		return
	_used = true
	Sfx.play(&"enter_dungeon")
	entered.emit(chapter)


## Centro da casa logo ao sul, onde o personagem aparece ao voltar.
func exit_position() -> Vector2:
	return global_position + Vector2(0.0, ChapterMap.TILE / 2.0)


func _draw() -> void:
	var sheet := SHEETS[chapter]
	sheet.draw(self, sheet.frame(&"open", 0))
	if mode == Mode.LOCKED:
		sheet.draw(self, sheet.frame(&"gate", 0), BlockArt.shake_offset(_shake_tick))
	var golden := Clock.tick - _gold_tick
	var done := mode == Mode.DONE and golden >= 0
	if done:
		sheet.draw(self, sheet.frame(&"lit", golden))
	if chapter == BLADES_CHAPTER:
		BLADES.draw(self, BLADES.frame(&"spin", Clock.tick), BLADES_HUB)
	if done:
		MEDAL.draw(self, MEDAL.frame(&"gleam", golden % GLEAM_EVERY), _medal_place())
