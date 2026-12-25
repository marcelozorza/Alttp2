class_name DungeonEntrance
extends StaticBody2D
## Entrada de uma dungeon no mundo: duas casas de largura, com a fachada da
## dungeon por cima, para o jogador saber qual é qual antes de entrar. O
## personagem entra ao encostar nela vindo do sul.
##
## Fechada, tem uma grade de ferro na abertura, que treme ao toque como a
## porta trancada. Vencida, mostra a relíquia do capítulo acima da porta. A
## origem fica no meio da soleira, para a ordenação por profundidade.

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
	2: [[Vector2(0.0, -10.0), 72.0, COLD]],
	5: [[Vector2(-16.0, -52.0), 40.0, WARM], [Vector2(16.0, -52.0), 40.0, WARM]],
	6: [[Vector2(0.0, -108.0), 72.0, WARM]],
	7: [[Vector2(-34.0, -28.0), 72.0, WARM], [Vector2(34.0, -28.0), 72.0, WARM]],
	8: [[Vector2(0.0, -46.0), 72.0, EMBER], [Vector2(0.0, -8.0), 56.0, EMBER]],
}
const WARM := Color("#ffcf52")
const COLD := Color("#5cb8f5")
const EMBER := Color("#e5571d")
const FLICKER := 0.12
## As pás do moinho giram presas ao eixo, na frente da torre.
const BLADES := preload("res://art/mill_blades.res")
const BLADES_CHAPTER := 5
const BLADES_HUB := Vector2(0.0, -70.0)
const RELIC := preload("res://art/relic_small.res")
## Onde a relíquia flutua, no vão da porta.
const RELIC_BASE := Vector2(0.0, -8.0)
const SIZE := Vector2(64.0, 32.0)
const SHAKE_COOLDOWN_TICKS := 30
const TOUCH_MARGIN := 4.0

## Número do capítulo que a entrada abre.
var chapter := 1
var mode := Mode.LOCKED

var _touch: Area2D
var _shake_tick := -1000
var _used := false


func _ready() -> void:
	add_child(BoxShape.standing(SIZE))
	var reach := SIZE + Vector2.ONE * TOUCH_MARGIN * 2.0
	_touch = BoxShape.touch_area(BoxShape.make(reach, Vector2(0.0, -SIZE.y / 2.0)))
	add_child(_touch)
	for light: Array in LIGHTS.get(chapter, []):
		Lighting.add(self, light[1], light[2], FLICKER, light[0])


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
	elif mode == Mode.DONE:
		var bob := Vector2(0.0, roundf(sin(Clock.tick * 0.08) * 2.0))
		RELIC.draw(self, RELIC.frame(&"turn", Clock.tick), RELIC_BASE + bob)
	if chapter == BLADES_CHAPTER:
		BLADES.draw(self, BLADES.frame(&"spin", Clock.tick), BLADES_HUB)
