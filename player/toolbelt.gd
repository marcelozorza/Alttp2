class_name Toolbelt
extends Node
## Os botões de item do Giorgino: o que cada aperto faz, as cargas da chama e da
## bomba e o item negado.
##
## Cada botão usa o item que o menu de itens pôs nele (progression/loadout.gd),
## e só depois de o Giorgino ter o item. Uma melhoria, como a chama forte, não
## vai para botão: muda o que o item faz. As cargas voltam todas juntas depois
## de um tempo sem uso (player/tool_charges.gd), e a mola não tem limite. No ar
## nenhum item funciona, e voando com as orelhas, só elas. O frisbee, a
## ventarola, as orelhas e a guia ficam cada um no seu arquivo, em items/.

## O que charges_left devolve para um item que não usa cargas.
const NO_CHARGES := -1

## Bolas de fogo seguidas antes de a chama precisar recarregar.
@export_range(1, 10, 1) var fire_charges := 5
## Segundos sem usar a chama até todas as cargas voltarem.
@export_range(0.5, 10.0, 0.5) var fire_recharge_time := 3.0
## Bombas seguidas antes de a bomba precisar recarregar.
@export_range(1, 10, 1) var bomb_charges := 2
## Segundos sem usar a bomba até todas as cargas voltarem.
@export_range(0.5, 10.0, 0.5) var bomb_recharge_time := 3.0
## Bombas no chão ao mesmo tempo, além do limite das cargas.
@export_range(1, 5, 1) var max_bombs := 2

## Último item negado e o tick do pedido. O Giorgino e o botão no HUD tremem.
var denied_item: int = Item.Id.NONE
var denied_tick := -1000
## Orelhas de voo, criadas no primeiro voo (items/ears.gd).
var ears: Ears

var _fire := ToolCharges.new()
var _bombs := ToolCharges.new()
## A bomba e a bola de fogo que saíram neste tick, para a bola não acender a bomba.
var _fresh_bomb: Bomb
var _fresh_fireball: Fireball

@onready var _player: Player = get_parent()


## Devolve as cargas de quem passou um tempo sem uso. Uma vez por tick.
func recharge() -> void:
	_fire.recharge(Clock.tick, GameMath.ticks(fire_recharge_time))
	_bombs.recharge(Clock.tick, GameMath.ticks(bomb_recharge_time))


## Usa os itens dos botões apertados neste tick.
func use_pressed() -> void:
	# Só valem as que saem neste tick: uma bomba velha no chão ou uma bola já em voo
	# seguem a regra de sempre.
	_fresh_bomb = null
	_fresh_fireball = null
	if _player.is_airborne():
		return
	var used: Array[int] = []
	for action: StringName in Loadout.SLOTS:
		if Input.is_action_just_pressed(action):
			used.append(Loadout.item_for(action))
	for id: int in used:
		_use(id)
	if Item.Id.FIRE in used and Item.Id.BOMB in used:
		_spare_fresh_bomb()


## Cargas que restam do item, ou NO_CHARGES se ele não usa cargas.
func charges_left(id: int) -> int:
	match id:
		Item.Id.FIRE:
			return _fire.left(fire_charges)
		Item.Id.BOMB:
			return _bombs.left(bomb_charges)
	return NO_CHARGES


## Cargas do item cheio, ou 0 se ele não usa cargas.
func max_charges(id: int) -> int:
	match id:
		Item.Id.FIRE:
			return fire_charges
		Item.Id.BOMB:
			return bomb_charges
	return 0


## Gasta cargas da chama ou da bomba. Quem chama já viu que elas bastam.
func spend(id: int, amount := 1) -> void:
	(_fire if id == Item.Id.FIRE else _bombs).spend(Clock.tick, amount)


## Diz se as cargas do item bastam. Se não bastam, o pedido é negado.
func demand(id: int, amount := 1) -> bool:
	if charges_left(id) >= amount:
		return true
	deny(id)
	return false


## Nega um item pedido sem carga, em descanso ou no voo, em que a espada, que não é item,
## também é negada, com NONE: toca o som de batida na parede,
## e o Giorgino e o botão tremem (pedido de Marcelo em 2026-11-13).
func deny(id: int) -> void:
	denied_item = id
	denied_tick = Clock.tick
	Sfx.play(&"bump")


## Voando com as orelhas: anda mais devagar e não usa a espada nem outro item.
func is_flying() -> bool:
	return ears != null and ears.flying


## Voando com as Orelhas x2, que vencem o puxão do buraco negro (world/hole_field.gd).
func is_soaring() -> bool:
	return is_flying() and _player.has_tool(Item.Id.STRONG_EARS)


func _use(id: int) -> void:
	if id == Item.Id.NONE or not _player.has_tool(id):
		return
	if is_flying() and id != Item.Id.EARS:
		deny(id)
		return
	match id:
		Item.Id.FIRE:
			_shoot_fire()
		Item.Id.BOMB:
			if _player.has_tool(Item.Id.HEAVY_BOMB):
				_fire_rocket()
			else:
				_place_bomb()
		Item.Id.SPRING:
			_player.leap.jump(_player.has_tool(Item.Id.STRONG_SPRING))
		Item.Id.BOOMERANG:
			Boomerang.throw_from(_player)
		Item.Id.FAN:
			HandFan.use(_player)
		Item.Id.EARS:
			_use_ears()
		Item.Id.LEASH:
			# Uma de cada vez. Com ela fora, o Giorgino não anda.
			if not Leash.is_out(_player):
				Leash.launch(_player)


## Um aperto começa o voo, e outro o encerra.
func _use_ears() -> void:
	if not ears:
		ears = Ears.new()
		ears.player = _player
		_player.art.add_child(ears)
	ears.toggle()


## Solta uma bomba aos pés, um pouco à frente. O Giorgino atravessa as próprias
## bombas, mas pode empurrá-las com a espada.
func _place_bomb() -> void:
	if not demand(Item.Id.BOMB):
		return
	if get_tree().get_nodes_in_group("bombs").size() >= max_bombs:
		return
	var bomb := Bomb.new()
	bomb.strong = _player.has_tool(Item.Id.STRONG_BOMB)
	bomb.position = _player.position + _player.facing * 12.0
	_player.get_parent().add_child(bomb)
	bomb.add_collision_exception_with(_player)
	_player.add_collision_exception_with(bomb)
	spend(Item.Id.BOMB)
	_fresh_bomb = bomb
	_player.art.gesture(&"place")
	Sfx.play(&"bomb_place")


## Com a Bomba x3, a bomba sai voando na direção da frente, uma de cada vez.
func _fire_rocket() -> void:
	if not demand(Item.Id.BOMB):
		return
	if not get_tree().get_nodes_in_group("rockets").is_empty():
		return
	var rocket := RocketBomb.new()
	rocket.direction = _player.facing
	rocket.shooter = _player
	rocket.position = _player.position + _player.facing * 18.0
	rocket.from = _player.art.cast(rocket.position - Vector2(0.0, RocketBomb.DRAW_HEIGHT))
	_player.get_parent().add_child(rocket)
	spend(Item.Id.BOMB)
	Sfx.play(&"bazooka_shot")


## Lança uma bola de fogo na direção da frente, uma de cada vez: a próxima só
## sai depois que a anterior some.
func _shoot_fire() -> void:
	if not demand(Item.Id.FIRE):
		return
	if not get_tree().get_nodes_in_group("fireballs").is_empty():
		return
	var fireball := Fireball.new()
	fireball.direction = _player.facing
	fireball.shooter = _player
	fireball.grade = Item.grade(Item.shown(_player.tool_bits(), Item.Id.FIRE))
	fireball.position = _player.position + _player.facing * 18.0
	fireball.from = _player.art.cast(fireball.position - Vector2(0.0, Fireball.DRAW_HEIGHT))
	_player.get_parent().add_child(fireball)
	_fresh_fireball = fireball
	spend(Item.Id.FIRE)
	Sfx.play(&"fire_shoot")


## Chama e bomba no mesmo tick: a bola de fogo sai por cima da bomba que acabou de
## cair e não acende o pavio dela. Sem isso, apertar os dois juntos explodia a bomba
## aos pés do Giorgino na hora.
func _spare_fresh_bomb() -> void:
	if is_instance_valid(_fresh_bomb) and is_instance_valid(_fresh_fireball):
		_fresh_fireball.spared.append(_fresh_bomb.get_rid())
