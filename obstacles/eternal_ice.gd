class_name EternalIce
extends IceBlock
## Gelo eterno (2026-12-04): uma pilha de gelo enorme, azul-escuro quase preto, com trincas
## curtas e geada no alto, sempre com pelo menos 2 por 2 casas. A chama e a chama forte só o
## fazem tremer. Só o Fogo x3 derrete (Marcelo, 2026-12-27, no lugar do lança-chamas da
## coleira de fusão): a bola o esquenta por HEAT_TICKS, em que ele clareia, treme e estala, e
## então ele cede.

const ETERNAL_SHEET := preload("res://art/ice_eternal.res")
const ETERNAL_MELT_TICKS := 40
## Ticks entre a bola de fogo e o gelo ceder.
const HEAT_TICKS := 30
## Esquentando, o gelo clareia até a cor do gelo comum.
const THAW := Color("#6fbaf1")
## O clarão tinge o desenho e deixa escuro o que já é escuro, e este gelo quase preto mal
## mudava. Então a luz dele também cresce, até esta parte a mais.
const BRIGHTEN := 0.8
## De quantos em quantos ticks ele solta uma nuvem de vapor e um pingo.
const STEAM_EVERY := 6

var _heat_tick := -1


func _ready() -> void:
	super()
	material = Lighting.BUILT


## O golpe certo não o abre na hora: começa a esquentar. Esquentando, nada mais conta.
func take_hit(amount: int, direction: Vector2, kind := Hit.Kind.SWORD) -> void:
	if _is_heating():
		return
	if cleared or not _opens_with(kind):
		super(amount, direction, kind)
		return
	_heat_tick = Clock.tick
	Sfx.play(&"ice_strain", self, size)


func _physics_process(delta: float) -> void:
	super(delta)
	if not _is_heating():
		return
	var elapsed := Clock.tick - _heat_tick
	var heat := minf(float(elapsed) / HEAT_TICKS, 1.0)
	material = Lighting.BODY
	set_instance_shader_parameter(&"flash", Color(THAW, 0.8 * heat))
	var light := 1.0 + BRIGHTEN * heat
	self_modulate = Color(light, light, light)
	if elapsed % STEAM_EVERY == 0:
		_steam_off(elapsed / STEAM_EVERY)
	if elapsed >= HEAT_TICKS:
		Sfx.hush(&"ice_strain")
		_clear()
	queue_redraw()


func _is_heating() -> bool:
	return _heat_tick >= 0 and not cleared


## Uma nuvem sai do alto do gelo, e um pingo cai na frente dele.
func _steam_off(turn: int) -> void:
	var spot := _spot(turn * 3)
	var clip := &"steam_0" if turn % 2 == 0 else &"steam_1"
	OneShot.spawn(self, MELT, clip, global_position + spot - Vector2(0.0, FACE))
	OneShot.spawn(self, MELT, &"splash", global_position + Vector2(spot.x, size.y + 3.0), false)


## Prestes a ceder, o gelo treme sem parar.
func _shake_offset() -> Vector2:
	if _is_heating():
		return Vector2(ArtTexture.PIXEL * (1.0 if Clock.tick % 6 < 3 else -1.0), 0.0)
	return super()


func _opens_with(kind: Hit.Kind) -> bool:
	return kind == Hit.Kind.FIERCE_FIRE


func _sheet() -> SpriteSheet:
	return ETERNAL_SHEET


func _melt_ticks() -> int:
	return ETERNAL_MELT_TICKS
