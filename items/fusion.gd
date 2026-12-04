class_name Fusion
extends Node2D
## Coleira de fusão e as três combinações (decisão de 2026-12-04). A coleira é
## passiva: aparece na grade do menu de itens e não vai para botão. Com ela,
## apertar dois botões de item juntos (Y, X ou A, o segundo até WINDOW_TICKS
## ticks depois do primeiro) dispara a combinação dos dois itens, em vez dos
## dois itens separados. Sem a coleira, nada muda.
##
## Como o item normal sai no aperto, a decisão precisa esperar: com a coleira
## e os dois itens de uma combinação nos botões, o aperto de um desses botões
## fica guardado até WINDOW_TICKS ticks à espera do outro, e só então usa o
## item sozinho. Um botão cujo item não combina com nenhum outro botão sai na
## hora, como sempre. Voando com as orelhas ou puxado pela guia, nada combina
## nem espera.
##
## As combinações:
## - Bazuca (chama + bomba): a bomba sai voando reta na direção da frente e
##   explode no impacto ou a 8 casas (items/rocket_bomb.gd). Gasta 1 bomba e
##   3 chamas, e sem essas cargas é negada como ferramenta sem carga.
## - Lança-chamas (ventarola + chama): um cone de fogo de 4 casas à frente,
##   enquanto os dois botões seguem apertados, até FLAME_TIME segundos. Gasta
##   1 chama no começo e outra a cada FLAME_CHARGE_TIME segundos, e para sem
##   carga. Acende as tochas, derrete gelo e gelo grosso, fere como fogo forte,
##   acende pavios e, com 1 s seguido, derrete o gelo eterno
##   (obstacles/eternal_ice.gd), que só ele derrete. O Giorgino anda à metade
##   da velocidade, com a frente travada, como na ventarola.
## - Voo planado (orelhas + ventarola): o Giorgino dispara em linha reta na
##   direção da frente, flutuando, a GLIDE_SPEED, por até GLIDE_REACH ou até
##   bater em algo sólido. Sobre o abismo, só ele não cai
##   (world/hole_field.gd). Se termina sobre um buraco, cai. Depois de passar
##   por cima de um buraco ou abismo, pousa no centro da primeira casa firme,
##   para a volta de uma plataforma no meio do abismo não passar dela.
##
## O nó nasce como filho do personagem com a coleira, no primeiro aperto, e
## desenha o fogo e o rastro do voo. A lógica fica toda aqui, e player.gd só
## chama as funções estáticas, para o personagem não crescer.

enum Combo { NONE, BAZOOKA, FLAMETHROWER, GLIDE }

const NODE_NAME := &"Fusion"
## Ticks em que o primeiro aperto espera pelo segundo.
const WINDOW_TICKS := 6
## Os dois itens de cada combinação.
const PAIRS := {
	Combo.BAZOOKA: [Item.Id.FIRE, Item.Id.BOMB],
	Combo.FLAMETHROWER: [Item.Id.FAN, Item.Id.FIRE],
	Combo.GLIDE: [Item.Id.EARS, Item.Id.FAN],
}
const NAMES := {
	Combo.BAZOOKA: "Bazuca",
	Combo.FLAMETHROWER: "Lança-chamas",
	Combo.GLIDE: "Voo planado",
}

## Chamas que a bazuca gasta, além de uma bomba.
const BAZOOKA_FIRE_COST := 3

## Lança-chamas: duração máxima, gasto de chama e alcance do cone.
const FLAME_TIME := 2.0
const FLAME_CHARGE_TIME := 0.4
const FLAME_REACH := 4.0 * ChapterMap.TILE
const FLAME_NEAR_HALF_WIDTH := 14.0
const FLAME_FAR_HALF_WIDTH := 60.0
## A cada quantos ticks o fogo golpeia quem está no cone. O gelo eterno conta
## todo tick.
const FLAME_HIT_TICKS := 12
const FLAME_SPEED_FACTOR := 0.5
const FLAME_SOUND_TICKS := 18
const FLAME_FRAMES: Array[Texture2D] = [
	preload("res://art/flame_jet_1.svg"),
	preload("res://art/flame_jet_2.svg"),
	preload("res://art/flame_jet_3.svg"),
]
const FLAME_FRAME_TICKS := 3
const FLAME_SPACING := 18.0
## Altura do bico de onde o fogo sai, acima dos pés.
const BODY_HEIGHT := 10.0

## Voo planado: 10 casas por segundo, por até 12 casas.
const GLIDE_SPEED := 10.0 * ChapterMap.TILE
const GLIDE_REACH := 12.0 * ChapterMap.TILE
## Se o alcance acaba sobre um buraco com chão logo adiante, o voo segue até
## esta distância a mais, para descer na primeira casa firme.
const GLIDE_LANDING_SLACK := 0.5 * ChapterMap.TILE
const GLIDE_LIFT := 8.0
const GLIDE_TRAIL: Array[Texture2D] = [
	preload("res://art/glide_trail_1.svg"),
	preload("res://art/glide_trail_2.svg"),
]
const GLIDE_TRAIL_LENGTH := 10
const GLIDE_TRAIL_STEP := 2

## Combinação em andamento: o lança-chamas ou o voo planado. A bazuca é
## instantânea e não fica aqui.
var active := Combo.NONE

## Botão guardado à espera do segundo, e o tick do aperto.
var _pending: StringName = &""
var _pending_tick := 0
var _start_tick := 0
var _direction := Vector2.DOWN
## Botões que mantêm o lança-chamas.
var _flame_actions: Array[StringName] = []
var _cone := ConvexPolygonShape2D.new()
var _traveled := 0.0
## Se o voo planado já passou por cima de um buraco ou abismo.
var _crossed := false
var _lift := 0.0
## Posições recentes do voo, no mundo, para o rastro.
var _trail: Array[Vector2] = []


func _ready() -> void:
	_cone.points = PackedVector2Array(
		[
			Vector2(0.0, -FLAME_NEAR_HALF_WIDTH),
			Vector2(FLAME_REACH, -FLAME_FAR_HALF_WIDTH),
			Vector2(FLAME_REACH, FLAME_FAR_HALF_WIDTH),
			Vector2(0.0, FLAME_NEAR_HALF_WIDTH),
		]
	)


## Itens que os botões de item usam neste tick, um por botão. Sem a coleira,
## são os itens dos botões apertados agora, como sempre. Com ela, um aperto
## pode esperar pelo segundo botão e virar uma combinação.
static func pressed_items(player: Player) -> Array[int]:
	var pressed: Array[StringName] = []
	for action: StringName in Loadout.SLOTS:
		if Input.is_action_just_pressed(action):
			pressed.append(action)
	if not player.has_tool(Item.Id.FUSION):
		return _items_of(pressed)
	var fusion := of(player)
	if not fusion:
		fusion = Fusion.new()
		fusion.name = NODE_NAME
		player.add_child(fusion)
	return fusion._read(player, pressed)


## Coleira do personagem, ou null antes do primeiro aperto com ela.
static func of(player: Player) -> Fusion:
	return player.get_node_or_null(NodePath(NODE_NAME)) as Fusion


## Combinação dos dois itens para quem tem os dois e a coleira, ou NONE.
static func combo_between(player: Player, first: int, second: int) -> Combo:
	if not player.has_tool(Item.Id.FUSION) or first == second:
		return Combo.NONE
	if not player.has_tool(first) or not player.has_tool(second):
		return Combo.NONE
	for combo: Combo in PAIRS:
		var pair: Array = PAIRS[combo]
		if pair.has(first) and pair.has(second):
			return combo
	return Combo.NONE


## Combinações dos botões de item, cada uma como [ação, ação, Combo], na
## ordem dos botões. O HUD e o menu de itens mostram.
static func slot_combos(player: Player) -> Array[Array]:
	var found: Array[Array] = []
	for i: int in Loadout.SLOTS.size():
		for j: int in range(i + 1, Loadout.SLOTS.size()):
			var first: StringName = Loadout.SLOTS[i]
			var second: StringName = Loadout.SLOTS[j]
			var combo := combo_between(player, Loadout.item_for(first), Loadout.item_for(second))
			if combo != Combo.NONE:
				found.append([first, second, combo])
	return found


## Combinações cujos dois itens o personagem tem, com a coleira, na ordem de
## PAIRS, estejam ou não nos botões. O menu de itens lista todas.
static func owned_combos(player: Player) -> Array[Combo]:
	var found: Array[Combo] = []
	for combo: Combo in PAIRS:
		var pair: Array = PAIRS[combo]
		if combo_between(player, pair[0], pair[1]) != Combo.NONE:
			found.append(combo)
	return found


## Diz se a combinação sairia agora, com as cargas de chama e bomba que
## restam. A faísca do HUD apaga quando não sai.
static func combo_ready(player: Player, combo: Combo) -> bool:
	match combo:
		Combo.BAZOOKA:
			return (
				player.charges_left(Item.Id.BOMB) >= 1
				and player.charges_left(Item.Id.FIRE) >= BAZOOKA_FIRE_COST
			)
		Combo.FLAMETHROWER:
			return player.charges_left(Item.Id.FIRE) >= 1
	return true


## Esquece um aperto guardado à espera do segundo botão. O menu de itens
## chama ao abrir, para o aperto não sair depois com o item de outro botão.
static func forget_pending(player: Player) -> void:
	var fusion := of(player)
	if fusion:
		fusion._pending = &""


## Diz se o personagem está no voo planado: ele não anda por conta própria e
## passa por cima do abismo.
static func is_gliding(player: Player) -> bool:
	var fusion := of(player)
	return fusion != null and fusion.active == Combo.GLIDE


## Diz se a frente do personagem fica travada: no lança-chamas e no voo.
static func holds(player: Player) -> bool:
	var fusion := of(player)
	return fusion != null and fusion.active != Combo.NONE


## Fração da velocidade do personagem: a metade no lança-chamas.
static func speed_factor(player: Player) -> float:
	var fusion := of(player)
	if fusion != null and fusion.active == Combo.FLAMETHROWER:
		return FLAME_SPEED_FACTOR
	return 1.0


## Diz se o ponto está no cone de fogo que sai de origin na direção dada.
static func covers(origin: Vector2, direction: Vector2, point: Vector2) -> bool:
	var offset := point - origin
	var along := offset.dot(direction)
	if along <= 0.0 or along > FLAME_REACH:
		return false
	var half_width := lerpf(FLAME_NEAR_HALF_WIDTH, FLAME_FAR_HALF_WIDTH, along / FLAME_REACH)
	return absf(offset.dot(direction.orthogonal())) <= half_width


static func _items_of(actions: Array[StringName]) -> Array[int]:
	var items: Array[int] = []
	for action: StringName in actions:
		items.append(Loadout.item_for(action))
	return items


## Decide o que os apertos deste tick fazem, com a coleira.
func _read(player: Player, pressed: Array[StringName]) -> Array[int]:
	var used: Array[int] = []
	if active != Combo.NONE:
		return used
	if player.floating_sources > 0:
		# Voando ou puxado: nada combina nem espera.
		_pending = &""
		return _items_of(pressed)
	if not _pending.is_empty() and Clock.tick - _pending_tick > WINDOW_TICKS + 1:
		# O personagem ficou sem controle no meio da espera: o aperto se perde.
		_pending = &""
	# O segundo botão chegou a tempo.
	if not _pending.is_empty():
		for action: StringName in pressed:
			var combo := _combo_of(player, _pending, action)
			if combo != Combo.NONE:
				_pending = &""
				_start(player, combo)
				return used
	# Dois botões no mesmo tick.
	for i: int in pressed.size():
		for j: int in range(i + 1, pressed.size()):
			var combo := _combo_of(player, pressed[i], pressed[j])
			if combo != Combo.NONE:
				_pending = &""
				_start(player, combo)
				return used
	for action: StringName in pressed:
		if _pending.is_empty() and _has_partner(player, action):
			_pending = action
			_pending_tick = Clock.tick
		elif action != _pending:
			used.append(Loadout.item_for(action))
	# A espera acabou: o item sai sozinho.
	if not _pending.is_empty() and Clock.tick - _pending_tick >= WINDOW_TICKS:
		used.append(Loadout.item_for(_pending))
		_pending = &""
	return used


func _combo_of(player: Player, first: StringName, second: StringName) -> Combo:
	if first == second:
		return Combo.NONE
	return combo_between(player, Loadout.item_for(first), Loadout.item_for(second))


## Diz se o item do botão combina com o de outro botão.
func _has_partner(player: Player, action: StringName) -> bool:
	for other: StringName in Loadout.SLOTS:
		if _combo_of(player, action, other) != Combo.NONE:
			return true
	return false


func _start(player: Player, combo: Combo) -> void:
	match combo:
		Combo.BAZOOKA:
			_fire_bazooka(player)
		Combo.FLAMETHROWER:
			_start_flame(player)
		Combo.GLIDE:
			_start_glide(player)


## Nega a combinação como player.gd nega uma ferramenta sem carga.
func _deny(player: Player, id: int) -> void:
	player.denied_tool = id
	player.denied_tick = Clock.tick
	Sfx.play(&"bump")


func _fire_bazooka(player: Player) -> void:
	if player.bomb_supply.left(player.bomb_charges) < 1:
		_deny(player, Item.Id.BOMB)
		return
	if player.fire_supply.left(player.fire_charges) < BAZOOKA_FIRE_COST:
		_deny(player, Item.Id.FIRE)
		return
	player.bomb_supply.spend(Clock.tick)
	for _i: int in BAZOOKA_FIRE_COST:
		player.fire_supply.spend(Clock.tick)
	var rocket := RocketBomb.new()
	rocket.direction = player.facing
	rocket.shooter = player
	rocket.position = player.position + player.facing * 18.0
	player.get_parent().add_child(rocket)
	Sfx.play(&"bazooka_shot")


func _start_flame(player: Player) -> void:
	if player.fire_supply.left(player.fire_charges) < 1:
		_deny(player, Item.Id.FIRE)
		return
	player.fire_supply.spend(Clock.tick)
	active = Combo.FLAMETHROWER
	_start_tick = Clock.tick
	_direction = player.facing
	_flame_actions = [Loadout.slot_of(Item.Id.FAN), Loadout.slot_of(Item.Id.FIRE)]
	Sfx.play(&"flamethrower")


func _start_glide(player: Player) -> void:
	active = Combo.GLIDE
	_start_tick = Clock.tick
	_direction = player.facing
	_traveled = 0.0
	_crossed = false
	_trail.clear()
	player.floating_sources += 1
	Sfx.play(&"glide")


func _physics_process(delta: float) -> void:
	var player := get_parent() as Player
	match active:
		Combo.FLAMETHROWER:
			_update_flame(player)
		Combo.GLIDE:
			_update_glide(player, delta)
	_update_lift(player)
	if active != Combo.NONE or not _trail.is_empty():
		if active != Combo.GLIDE and not _trail.is_empty():
			_trail.pop_front()
		queue_redraw()


func _exit_tree() -> void:
	if active == Combo.GLIDE:
		(get_parent() as Player).floating_sources -= 1
	active = Combo.NONE


# Lança-chamas ----------------------------------------------------------------


func _update_flame(player: Player) -> void:
	var age := Clock.tick - _start_tick
	if not _keeps_flaming(player) or age >= GameMath.ticks(FLAME_TIME):
		_stop()
		return
	var charge_ticks := GameMath.ticks(FLAME_CHARGE_TIME)
	if age > 0 and age % charge_ticks == 0:
		if player.fire_supply.left(player.fire_charges) <= 0:
			_stop()
			return
		player.fire_supply.spend(Clock.tick)
	if age % FLAME_SOUND_TICKS == FLAME_SOUND_TICKS - 1:
		Sfx.play(&"flamethrower")
	_direction = player.facing
	_burn(player, age % FLAME_HIT_TICKS == 0)


## O fogo segue com os dois botões apertados e o personagem no chão, de pé.
func _keeps_flaming(player: Player) -> bool:
	for action: StringName in _flame_actions:
		if action.is_empty() or not Input.is_action_pressed(action):
			return false
	return not player.is_dead() and not player.is_airborne()


func _stop() -> void:
	active = Combo.NONE


## Queima o que está no cone e à vista. O gelo eterno esquenta todo tick, e o
## resto recebe o fogo forte a cada FLAME_HIT_TICKS.
func _burn(player: Player, hits: bool) -> void:
	var origin := player.global_position
	var query := PhysicsShapeQueryParameters2D.new()
	query.shape = _cone
	query.transform = Transform2D(_direction.angle(), origin)
	query.collision_mask = Layers.SCENERY | Layers.ENEMY
	var excluded: Array[RID] = [player.get_rid()]
	query.exclude = excluded
	var handled: Array[Object] = []
	for result: Dictionary in get_world_2d().direct_space_state.intersect_shape(query, 32):
		var target: Object = result["collider"]
		if target in handled:
			continue
		handled.append(target)
		if not _in_sight(player, target as Node2D):
			continue
		if target.has_method("scorch"):
			target.call("scorch")
		elif hits and target.has_method("take_hit"):
			target.call("take_hit", 1, _direction, Hit.Kind.STRONG_FIRE)


## Diz se nada parado fica entre o personagem e o alvo. Paredes e bloqueios
## seguram o fogo. Corpos que se movem e as tochas, que são baixas, não.
func _in_sight(player: Player, target: Node2D) -> bool:
	if not target:
		return false
	var aim := target.global_position + Vector2(0.0, -2.0)
	var obstacle := target as Obstacle
	if obstacle:
		aim = obstacle.global_position + obstacle.size / 2.0
	var excluded: Array[RID] = [player.get_rid()]
	var body := target as CollisionObject2D
	if body:
		excluded.append(body.get_rid())
	var space := get_world_2d().direct_space_state
	for _i: int in 8:
		var query := PhysicsRayQueryParameters2D.create(
			player.global_position + Vector2(0.0, -1.0), aim, Layers.SCENERY
		)
		query.exclude = excluded
		var hit := space.intersect_ray(query)
		if hit.is_empty():
			return true
		var blocker: Object = hit["collider"]
		if not (blocker is MomentumBody or blocker is TimedTorch):
			return false
		excluded.append((blocker as CollisionObject2D).get_rid())
	return true


# Voo planado -------------------------------------------------------------------


func _update_glide(player: Player, delta: float) -> void:
	if player.is_dead():
		_land(player)
		return
	var reach := GLIDE_REACH
	if _traveled >= GLIDE_REACH and _landing_ahead(player):
		reach += GLIDE_LANDING_SLACK
	var length := minf(GLIDE_SPEED * delta, reach - _traveled)
	player.velocity = Vector2.ZERO
	var collision := player.move_and_collide(_direction * length)
	_traveled += length
	if Clock.tick % GLIDE_TRAIL_STEP == 0:
		_trail.append(player.global_position)
		if _trail.size() > GLIDE_TRAIL_LENGTH:
			_trail.pop_front()
	if collision or _traveled >= reach or _over_landing(player):
		_land(player)


## Depois de cruzar um buraco, chegou ao centro da primeira casa firme: a
## casa dos pés e a meia casa para trás estão fora do buraco.
func _over_landing(player: Player) -> bool:
	var holes := get_tree().get_first_node_in_group(HoleField.GROUP) as HoleField
	if not holes:
		return false
	var point := player.global_position
	if holes.is_hole(point):
		_crossed = true
		return false
	var behind := point - _direction * (ChapterMap.TILE * 0.5 - 1.0)
	return _crossed and not holes.is_hole(behind)


## Sobre um buraco, com a casa seguinte firme: vale seguir até ela.
func _landing_ahead(player: Player) -> bool:
	var holes := get_tree().get_first_node_in_group(HoleField.GROUP) as HoleField
	if not holes or not holes.is_hole(player.global_position):
		return false
	return not holes.is_hole(player.global_position + _direction * ChapterMap.TILE)


func _land(player: Player) -> void:
	active = Combo.NONE
	player.floating_sources -= 1
	if not player.is_dead():
		Sfx.play(&"land")


## O desenho sobe GLIDE_LIFT pixels no voo. O personagem posicionou o desenho
## neste tick, e a coleira, filha dele, roda depois.
func _update_lift(player: Player) -> void:
	_lift = move_toward(_lift, GLIDE_LIFT if active == Combo.GLIDE else 0.0, 2.0)
	if _lift > 0.0:
		var visual := player.get_node_or_null(^"Visual") as Node2D
		if visual:
			visual.position.y -= _lift


# Desenho -------------------------------------------------------------------------


func _draw() -> void:
	_draw_trail()
	if active == Combo.FLAMETHROWER:
		_draw_flame()


## Rastro do voo: sopros claros nas posições recentes, os mais velhos menores.
func _draw_trail() -> void:
	var count := _trail.size()
	for i: int in count:
		var point := to_local(_trail[i]) + Vector2(0.0, -_lift * 0.5)
		if point.length() < 10.0:
			continue
		var texture := GLIDE_TRAIL[(i + Clock.tick / 4) % GLIDE_TRAIL.size()]
		var fade := float(i + 1) / count
		var size := texture.get_size() * (0.5 + 0.5 * fade)
		var rect := Rect2((point - size / 2.0).floor(), size)
		draw_texture_rect(texture, rect, false, Color(1.0, 1.0, 1.0, 0.4 + 0.6 * fade))


## Labaredas correndo pelo cone, em três faixas que se abrem com a distância.
## O desenho aponta para a direita e gira para a frente.
func _draw_flame() -> void:
	draw_set_transform(Vector2(0.0, -BODY_HEIGHT), _direction.angle())
	var age := Clock.tick - _start_tick
	for lane: int in range(-1, 2):
		var along := fmod(age * 6.0 + lane * 7.0, FLAME_SPACING) + 10.0
		while along < FLAME_REACH:
			var grow := along / FLAME_REACH
			var spread := lerpf(FLAME_NEAR_HALF_WIDTH, FLAME_FAR_HALF_WIDTH, grow) * 0.6
			var frame := posmod(
				floori(float(age) / FLAME_FRAME_TICKS) + lane + int(along / FLAME_SPACING), 3
			)
			var texture := FLAME_FRAMES[frame]
			var size := texture.get_size() * (0.7 + 0.8 * grow)
			var center := Vector2(along, lane * spread)
			draw_texture_rect(texture, Rect2((center - size / 2.0).floor(), size), false)
			along += FLAME_SPACING
	draw_set_transform(Vector2.ZERO)
