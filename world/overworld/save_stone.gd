class_name SaveStone
extends StaticBody2D
## Pedra de salvamento. Encostar nela enche a vida e marca o ponto de volta
## da sessão (Progress.mark_checkpoint): não há gravação em arquivo. A
## pata gravada acende por um instante, com raios de luz atrás da pedra, e um
## anel se abre no chão.
##
## A origem fica no centro da base, para a ordenação por profundidade.

const SHEET := preload("res://art/save_stone.res")
const SIZE := Vector2(24.0, 12.0)
const TOUCH_MARGIN := 6.0
const RING := preload("res://art/ground_ring.res")
const LIT_TICKS := 60
## De quantos em quantos ticks um risco de luz corre no ouro da pedra em repouso.
const GLEAM_EVERY := 200
const LIGHT := Lighting.GOLD
## Meio da pata gravada, de onde saem os raios.
const PAW := Vector2(0.0, -30.0)

var _lit_tick := -1000


func _ready() -> void:
	add_child(BoxShape.standing(SIZE))
	var reach := SIZE + Vector2.ONE * TOUCH_MARGIN * 2.0
	var touch := BoxShape.touch_area(BoxShape.make(reach, Vector2(0.0, -SIZE.y / 2.0)))
	touch.body_entered.connect(_on_body_entered)
	add_child(touch)


func _physics_process(_delta: float) -> void:
	if Clock.tick - _lit_tick <= LIT_TICKS + 1 or _gleam_ticks() < SHEET.duration(&"idle"):
		queue_redraw()


## Ticks desde que a luz correu no ouro pela última vez.
func _gleam_ticks() -> int:
	return CellLot.since_turn(ChapterMap.cell_of(global_position), GLEAM_EVERY)


func _on_body_entered(body: Node2D) -> void:
	var player := body as Player
	if not player:
		return
	player.health = player.max_health
	Progress.mark_checkpoint()
	Sfx.play(&"save")
	var resting := Clock.tick - _lit_tick > LIT_TICKS
	_lit_tick = Clock.tick
	Lighting.burst(global_position + PAW, 130.0, LIGHT, LIT_TICKS)
	if resting:
		var shine := Shine.new()
		shine.position = PAW
		shine.lasts = LIT_TICKS
		add_child(shine)


func _draw() -> void:
	var elapsed := Clock.tick - _lit_tick
	var lit := elapsed <= LIT_TICKS
	if elapsed < RING.duration(&"open"):
		RING.draw(self, RING.frame(&"open", elapsed), Vector2(0.0, -4.0))
	GroundShadow.draw(self, Vector2(0.0, -2.0), 34.0)
	SHEET.draw(self, SHEET.frame(&"lit" if lit else &"idle", _gleam_ticks()))
