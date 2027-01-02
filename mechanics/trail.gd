class_name Trail
extends Enemy
## Rastro: bolha de lava que anda devagar atrás do personagem e deixa uma
## trilha de fogo no chão, que fica alguns segundos e fere quem pisa. A trilha
## divide a sala e fecha caminhos por um tempo. Ele morre com a espada.
##
## Não tem golpe, então não avisa: o que se ouve dele é a lava borbulhar enquanto anda,
## uma vez a cada BUBBLE_EVERY chamas. Parado, ele cala.

## Ticks entre uma chama da trilha e a seguinte.
const DROP_TICKS := 12
## De quantas em quantas chamas a lava borbulha.
const BUBBLE_EVERY := 4

var _last_drop_tick := 0
var _dropped := 0


func _ready() -> void:
	super()
	Lighting.add(self, 70.0, Lighting.FIRE, 0.12)


func _physics_process(delta: float) -> void:
	super(delta)
	if is_dead() or velocity.length() < 10.0:
		return
	if Clock.tick - _last_drop_tick < DROP_TICKS:
		return
	_last_drop_tick = Clock.tick
	_drop_fire(FloorEffects.of(self))
	if _dropped % BUBBLE_EVERY == 0:
		Sfx.play(&"lava_bubble", self)
	_dropped += 1


## Põe uma chama onde ele está. As de baixo ficam na frente das de cima.
func _drop_fire(layer: Node) -> void:
	var patch := FirePatch.new()
	patch.position = global_position
	layer.add_child(patch)
	for other: Node in layer.get_children():
		if other is FirePatch and (other as FirePatch).position.y > patch.position.y:
			layer.move_child(patch, other.get_index())
			break
