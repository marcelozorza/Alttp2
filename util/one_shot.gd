class_name OneShot
extends Node2D
## Efeito que toca uma sequência uma vez e some: poeira, faísca, estouro. É só
## desenho, sem efeito no jogo.

var _sheet: SpriteSheet
var _clip := &""
var _born_tick := 0
## Onde fica parado, para o efeito que é filho de quem se move.
var _spot := Vector2.INF
var _flipped := false


## Toca o efeito num ponto do mundo, na camada dos efeitos do chão, que some
## ao trocar de sala. above o põe por cima dos personagens, e wait é quantos
## ticks ele espera. Menor que zero, ele começa com esses ticks já passados.
static func spawn(
	near: Node, sheet: SpriteSheet, clip: StringName, at: Vector2, above := true, wait := 0
) -> void:
	var effect := _made(sheet, clip, wait)
	if above:
		effect.z_as_relative = false
		effect.z_index = 50
	FloorEffects.of(near).add_child(effect)
	effect.global_position = ArtTexture.pixel(at)


## Toca o efeito entre a sombra de who, que ele mesmo desenha, e o corpo dele. No chão, a
## sombra cobria o efeito. Ele fica no lugar enquanto who se move. flipped o espelha.
static func under(
	who: Node2D, sheet: SpriteSheet, clip: StringName, at: Vector2, flipped := false
) -> void:
	var effect := _made(sheet, clip, 0)
	effect._spot = ArtTexture.pixel(at)
	effect._flipped = flipped
	who.add_child(effect)
	who.move_child(effect, 0)
	effect.global_position = effect._spot


## Toca o efeito preso a who, no ponto at dele, e quem se move o leva junto. behind o põe
## atrás do corpo.
static func attach(
	who: Node2D, sheet: SpriteSheet, clip: StringName, at: Vector2, behind := false
) -> void:
	var effect := _made(sheet, clip, 0)
	effect.position = ArtTexture.pixel(at)
	who.add_child(effect)
	if behind:
		who.move_child(effect, 0)


static func _made(sheet: SpriteSheet, clip: StringName, wait: int) -> OneShot:
	var effect := OneShot.new()
	effect._sheet = sheet
	effect._clip = clip
	effect._born_tick = Clock.tick + wait
	return effect


func _physics_process(_delta: float) -> void:
	if _spot.is_finite():
		global_position = _spot
	if Clock.tick - _born_tick >= _sheet.duration(_clip):
		queue_free()
	else:
		queue_redraw()


func _draw() -> void:
	if Clock.tick >= _born_tick:
		_sheet.draw(self, _sheet.frame(_clip, Clock.tick - _born_tick), Vector2.ZERO, _flipped)
