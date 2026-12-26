class_name EyeSwitch
extends RoomTrigger
## Olho de pedra: interruptor que só o osso bumerangue aciona (2026-12-04).
## Espada, chama e explosão não fazem nada. Acertado, o olho abre e fica
## aberto, e com todos os olhos da sala abertos as portas do olho abrem de vez.

const SIZE := Vector2(22.0, 14.0)
const SHEET := preload("res://art/eye_switch.res")
const TWINKLE := preload("res://art/twinkle.res")
const LIGHT: Color = MechDoor.LIGHTS[ChapterMap.Block.EYE_DOOR]
## Meio do olho.
const EYE := Vector2(0.0, -19.0)
## De quantos em quantos ticks a pálpebra do olho fechado treme.
const STIR_EVERY := 150

var _open_tick := -1000


func _ready() -> void:
	collision_layer = Layers.SCENERY
	add_child(BoxShape.standing(SIZE))


## Nenhum golpe comum abre o olho.
func take_hit(_amount: int, _direction: Vector2, _kind := Hit.Kind.SWORD) -> void:
	pass


## O osso bumerangue acertou: o olho abre.
func strike() -> void:
	if held:
		return
	_open_tick = Clock.tick
	hold()
	OneShot.spawn(self, TWINKLE, &"pop", heart())
	Lighting.flash(heart(), LIGHT)
	Sfx.play(&"jingle_spent", self)
	changed.emit()


func heart() -> Vector2:
	return global_position + EYE


## O olho aberto brilha.
func hold() -> void:
	if not held:
		Lighting.add(self, 74.0, LIGHT, 0.1, EYE)
	super()


func _physics_process(_delta: float) -> void:
	if _elapsed() <= SHEET.duration(_clip()):
		queue_redraw()


func _draw() -> void:
	Footing.stand(self, SHEET, SHEET.frame(_clip(), _elapsed()), 26.0)


func _clip() -> StringName:
	return &"open" if held else &"closed"


## Ticks desde que o olho abriu ou, no fechado, desde que a pálpebra tremeu.
func _elapsed() -> int:
	if held:
		return Clock.tick - _open_tick
	return CellLot.since_turn(ChapterMap.cell_of(global_position), STIR_EVERY)
