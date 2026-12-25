class_name LockedDoor
extends StaticBody2D
## Portão trancado. Abre quando o personagem encosta nele com a chave certa: as duas folhas
## correm para dentro da parede, e o arco fica.
##
## O comum gasta uma chave pequena. O do chefe pede a chave grande, que nunca se gasta, e
## a caveira dele se parte ao meio. Sem a chave, encostar só faz as folhas tremerem, como
## os outros bloqueios fazem com o golpe errado.
##
## O portão é um objeto em pé (obstacles/block_part.gd). De lado ele aparece quase de quina,
## e cada metade é uma peça, porque quem atravessa passa entre elas.
##
## A origem fica no canto superior esquerdo. O construtor do mapa define o tamanho, o lado e
## o arco antes de adicionar o portão à cena e depois chama plant.

const LEAVES := preload("res://art/door_leaves.res")
const TWINKLE := preload("res://art/twinkle.res")
const LOCK_LIGHT := Color(0.62, 0.5, 0.24)
## Altura da fechadura acima do chão.
const LOCK_HEIGHT := 16.0
## Ticks entre duas tremidas, para o portão não tremer sem parar com o personagem encostado.
const SHAKE_COOLDOWN_TICKS := 30
## Quanto a área de toque passa do portão, em pixels.
const TOUCH_MARGIN := 4.0
## A parede em que o portão está, como nos nomes dos desenhos.
const FRONT := &"front"
const WEST := &"west"
const EAST := &"east"
## As metades do portão de lado, de cima para baixo.
const ENDS: Array[String] = ["_north", "_south"]

## Tamanho em pixels.
@export var size := Vector2(32.0, 32.0)
## Ligado, é o portão do chefe, que pede a chave grande.
@export var needs_boss_key := false

var opened := false
var side := FRONT
## O arco, da pedra do tema da sala.
var doorway: SpriteSheet

var _shape: CollisionShape2D
var _touch: Area2D
var _leaves: Array[BlockPart] = []
var _shake_tick := -1000
var _open_tick := -1000


func _ready() -> void:
	_shape = BoxShape.make(size, size / 2.0)
	add_child(_shape)
	var reach := size + Vector2.ONE * TOUCH_MARGIN * 2.0
	_touch = BoxShape.touch_area(BoxShape.make(reach, size / 2.0))
	add_child(_touch)


## Põe o arco e as folhas em layer, a camada dos personagens.
func plant(layer: Node2D) -> void:
	if side == FRONT:
		_add_part(layer, Vector2(size.x / 2.0, size.y), 0)
	else:
		for end: int in ENDS.size():
			_add_part(layer, Vector2(size.x / 2.0, size.y * end), end)
	_pose_leaves()


## Abre o portão sem som nem animação e sem gastar chave, para a dungeon voltar como o
## jogador a deixou.
func open_silently() -> void:
	opened = true
	_shape.set_deferred("disabled", true)
	_pose_leaves()


func _physics_process(_delta: float) -> void:
	var now := Clock.tick
	if not opened:
		for body: Node2D in _touch.get_overlapping_bodies():
			var player := body as Player
			if player:
				_try_open(player, now)
	if now - _shake_tick <= BlockArt.SHAKE_TICKS or now - _open_tick <= _travel_ticks():
		_pose_leaves()


func _try_open(player: Player, now: int) -> void:
	var unlocked := false
	if needs_boss_key:
		unlocked = player.has_tool(Item.Id.BOSS_KEY)
	else:
		unlocked = player.use_key()
	if unlocked:
		opened = true
		_open_tick = now
		_shape.set_deferred("disabled", true)
		Sfx.play(&"boss_gate_open" if needs_boss_key else &"gate_open", self, size)
		_flash_lock()
		if needs_boss_key:
			# O portão do chefe é pesado, e o chão sente.
			Debris.spout(self, global_position + _middle(), {&"small": 5}, 4, 1.0, 0.0, false)
			Shake.start(self, 2.0)
		else:
			BlockArt.raise_dust(self, size)
			if side != FRONT:
				BlockArt.raise_dust(self, Vector2(size.x, 0.0))
	elif now - _shake_tick > SHAKE_COOLDOWN_TICKS:
		_shake_tick = now
		Sfx.play(&"boss_gate_locked" if needs_boss_key else &"door_locked", self, size)


## A fechadura brilha quando a chave entra.
func _flash_lock() -> void:
	var at := global_position + _middle() - Vector2(0.0, LOCK_HEIGHT)
	OneShot.spawn(self, TWINKLE, &"pop", at)
	Lighting.burst(at, 60.0, LOCK_LIGHT, 12)


## O meio do portão no chão, onde fica a origem dos desenhos.
func _middle() -> Vector2:
	return Vector2(size.x / 2.0, size.y if side == FRONT else size.y / 2.0)


## Uma folha com o arco dela por cima. De frente a peça tem as duas folhas.
func _add_part(layer: Node2D, foot: Vector2, end: int) -> void:
	var upright := side == FRONT
	var leaf := BlockPart.new(LEAVES, _middle() - foot, 0.0, upright)
	leaf.position = position + foot
	layer.add_child(leaf)
	_leaves.append(leaf)
	var arch := BlockPart.new(doorway, _middle() - foot, 0.0, upright)
	leaf.add_child(arch)
	arch.pose(doorway.frame(_clip(), 0) + end)


## O nome dos desenhos deste portão, com o comprimento em casas.
func _clip() -> StringName:
	var kind := "boss" if needs_boss_key else "locked"
	return StringName("%s_%s_%d" % [kind, side, _tiles()])


func _tiles() -> int:
	return roundi(maxf(size.x, size.y) / ChapterMap.TILE)


## O nome da sequência de uma das peças.
func _leaf_clip(index: int) -> StringName:
	return _clip() if side == FRONT else StringName(_clip() + ENDS[index])


## Ticks que as folhas levam para sumir na parede.
func _travel_ticks() -> int:
	return LEAVES.duration(_leaf_clip(0))


## Põe cada folha no lugar do momento.
func _pose_leaves() -> void:
	var moved := Clock.tick - _open_tick if opened else 0
	for index: int in _leaves.size():
		var frame := BlockPart.GONE
		if moved < _travel_ticks():
			frame = LEAVES.frame(_leaf_clip(index), moved)
		_leaves[index].pose(frame, BlockArt.shake_offset(_shake_tick))
	queue_redraw()


## A sombra no chão. A do portão de lado tem a forma dele, e aberto fica a do arco.
func _draw() -> void:
	if side != FRONT:
		var clip := StringName("shadow_%s_%d" % [side, _tiles()])
		LEAVES.draw(self, LEAVES.frame(clip, 0) + int(opened), _middle())
	elif not opened:
		BlockArt.draw_shadow(self, size)
