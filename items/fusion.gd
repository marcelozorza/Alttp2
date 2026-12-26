class_name Fusion
extends Node2D
## Coleira de fusão e as três combinações (decisão de 2026-12-04). A coleira é
## passiva: aparece na grade do menu de itens e não vai para botão. Com ela,
## apertar dois botões de item juntos (quaisquer dois, o segundo até WINDOW_TICKS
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
## desenha o fogo e o rastro do voo. A lógica fica toda aqui, e o personagem só
## chama as funções estáticas, para não crescer.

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
## Até onde vai a luz do jato.
const FLAME_GLOW := FLAME_REACH * 1.2
## A fumaça que fica onde o fogo solto se apaga, em rolos que se encostam: a distância do
## Giorgino e o desvio para o lado, em pixels, e quantos ticks depois de solto cada um aparece.
const FLAME_SMOKE: Array[Vector3i] = [
	Vector3i(100, 4, 7), Vector3i(110, -4, 9), Vector3i(118, 5, 11), Vector3i(107, 7, 12)
]
const JET := preload("res://art/flame_jet.res")
## O fogo sai da palma, que não fica bem na linha da frente dele. O jato entra nela um pixel de
## arte por fatia, cada uma com tantos pixels de comprimento.
const JET_SLICE := 4.0
## Altura do meio do fogo acima da origem dele.
const BODY_HEIGHT := 10.0

## Voo planado: 10 casas por segundo, por até 12 casas.
const GLIDE_SPEED := 10.0 * ChapterMap.TILE
const GLIDE_REACH := 12.0 * ChapterMap.TILE
## Se o alcance acaba sobre um buraco com chão logo adiante, o voo segue até
## esta distância a mais, para descer na primeira casa firme.
const GLIDE_LANDING_SLACK := 0.5 * ChapterMap.TILE
const GLIDE_LIFT := 8.0
## Ticks entre um risco de vento e outro no rastro, a que distância atrás dele cada um nasce e
## os lados do caminho por onde passam, em pixels.
const GLIDE_TRAIL_STEP := 4
const GLIDE_TRAIL_GAP := 22.0
const GLIDE_LANES: Array[float] = [-8.0, 5.0, -2.0, 10.0]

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
var _sweep := Sweep.new(FLAME_REACH, FLAME_NEAR_HALF_WIDTH, FLAME_FAR_HALF_WIDTH)
var _light: Lighting.Source
## Quando e onde o último fogo foi solto, para ele seguir sozinho até sumir.
var _loose_tick := -1000
var _loose_at := Vector2.ZERO
var _loose_way := Vector2.DOWN
var _traveled := 0.0
## Se o voo planado já passou por cima de um buraco ou abismo.
var _crossed := false
var _lift := 0.0
## Os riscos de vento do rastro: onde ele estava, no mundo, e o tick.
var _trail: Array[Vector3] = []


func _ready() -> void:
	_sweep.over_torches = true
	_light = Lighting.add(self, 0.0, Lighting.FIRE, 0.15)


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
				player.belt.charges_left(Item.Id.BOMB) >= 1
				and player.belt.charges_left(Item.Id.FIRE) >= BAZOOKA_FIRE_COST
			)
		Combo.FLAMETHROWER:
			return player.belt.charges_left(Item.Id.FIRE) >= 1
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


func _fire_bazooka(player: Player) -> void:
	var belt := player.belt
	if not belt.demand(Item.Id.BOMB) or not belt.demand(Item.Id.FIRE, BAZOOKA_FIRE_COST):
		return
	belt.spend(Item.Id.BOMB)
	belt.spend(Item.Id.FIRE, BAZOOKA_FIRE_COST)
	var rocket := RocketBomb.new()
	rocket.direction = player.facing
	rocket.shooter = player
	rocket.position = player.position + player.facing * 18.0
	rocket.from = player.art.cast(rocket.position - Vector2(0.0, RocketBomb.DRAW_HEIGHT))
	player.get_parent().add_child(rocket)
	Sfx.play(&"bazooka_shot")


func _start_flame(player: Player) -> void:
	if not player.belt.demand(Item.Id.FIRE):
		return
	player.belt.spend(Item.Id.FIRE)
	active = Combo.FLAMETHROWER
	_start_tick = Clock.tick
	_trail.clear()
	_direction = player.facing
	# De costas para a câmera, o fogo sai por trás dele.
	player.move_child(self, 0 if _direction == Vector2.UP else -1)
	_shine(FLAME_GLOW, Vector2.ZERO, _direction)
	_flame_actions = [Loadout.slot_of(Item.Id.FAN), Loadout.slot_of(Item.Id.FIRE)]
	player.art.flash_palm()
	Sfx.play(&"flamethrower")


func _start_glide(player: Player) -> void:
	active = Combo.GLIDE
	_start_tick = Clock.tick
	_direction = player.facing
	_traveled = 0.0
	_crossed = false
	_trail.clear()
	player.move_child(self, 0)
	player.leap.kick_dust()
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
	var is_fading := Clock.tick - _loose_tick <= JET.duration(&"fade")
	if is_fading and active != Combo.FLAMETHROWER:
		_dim(Clock.tick - _loose_tick)
	if active != Combo.NONE or is_fading or not _trail.is_empty():
		while not _trail.is_empty() and Clock.tick - int(_trail[0].z) >= Wind.GUST_LIFE:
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
		_stop_flame()
		return
	var charge_ticks := GameMath.ticks(FLAME_CHARGE_TIME)
	if age > 0 and age % charge_ticks == 0:
		if player.belt.charges_left(Item.Id.FIRE) <= 0:
			_stop_flame()
			return
		player.belt.spend(Item.Id.FIRE)
	if age % FLAME_SOUND_TICKS == FLAME_SOUND_TICKS - 1:
		Sfx.play(&"flamethrower")
	_direction = player.facing
	_shine(FLAME_GLOW, Vector2.ZERO, _direction)
	_burn(player, age % FLAME_HIT_TICKS == 0)


## O fogo segue com os dois botões apertados e o personagem no chão, de pé.
func _keeps_flaming(player: Player) -> bool:
	for action: StringName in _flame_actions:
		if action.is_empty() or not Input.is_action_pressed(action):
			return false
	return not player.is_dead() and not player.is_airborne()


func _stop_flame() -> void:
	active = Combo.NONE
	_loose_tick = Clock.tick
	_loose_at = global_position
	_loose_way = _direction
	for i: int in FLAME_SMOKE.size():
		var place := FLAME_SMOKE[i]
		var at := _direction * place.x + _direction.orthogonal() * place.y
		var puff := RocketBomb.PUFFS[i % RocketBomb.PUFFS.size()]
		at += global_position - Vector2(0.0, BODY_HEIGHT)
		OneShot.spawn(self, RocketBomb.SMOKE, puff, at, false, place.z)


## O fogo solto ilumina enquanto queima. Sem a luz, ele ficava cinza no escuro.
func _dim(age: int) -> void:
	var gone := float(age) / JET.duration(&"fade")
	var drift := _loose_way * FLAME_REACH * 0.35 * gone
	_shine(FLAME_GLOW * (1.0 - gone * gone), to_local(_loose_at) + drift, _loose_way)


## A luz do fogo de quem está em feet, no meio do jato.
func _shine(reach: float, feet: Vector2, way: Vector2) -> void:
	if _light:
		_light.radius = reach
		_light.at = feet + way * FLAME_REACH * 0.5 - Vector2(0.0, BODY_HEIGHT)


## Queima o que está no cone e à vista. O gelo eterno esquenta todo tick, e o
## resto recebe o fogo forte a cada FLAME_HIT_TICKS.
func _burn(player: Player, hits: bool) -> void:
	for target: Object in _sweep.targets(player, _direction):
		if target.has_method("scorch"):
			target.call("scorch")
		elif hits and target.has_method("take_hit"):
			target.call("take_hit", 1, _direction, Hit.Kind.STRONG_FIRE)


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
		var place := player.global_position
		_trail.append(Vector3(place.x, place.y, Clock.tick))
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


## O desenho sobe GLIDE_LIFT pixels no voo. O personagem posicionou o desenho
## neste tick, e a coleira, filha dele, roda depois.
func _update_lift(player: Player) -> void:
	var was_up := _lift > 0.0
	_lift = move_toward(_lift, GLIDE_LIFT if active == Combo.GLIDE else 0.0, 2.0)
	if _lift > 0.0:
		player.art.position.y -= _lift
	elif was_up:
		player.leap.touch_down()


# Desenho -------------------------------------------------------------------------


func _draw() -> void:
	_draw_trail()
	if active == Combo.FLAMETHROWER:
		var age := Clock.tick - _start_tick
		var rise := JET.duration(&"start")
		if age < rise:
			_draw_jet(&"start", age, Vector2.ZERO, _direction)
		else:
			_draw_jet(&"burn", age - rise, Vector2.ZERO, _direction)
	elif Clock.tick - _loose_tick < JET.duration(&"fade"):
		_draw_jet(&"fade", Clock.tick - _loose_tick, to_local(_loose_at), _loose_way)


## Rastro do voo: riscos de vento, os da ventarola, que nascem atrás dele e quase o alcançam.
func _draw_trail() -> void:
	for mark: Vector3 in _trail:
		var number := int(mark.z) / GLIDE_TRAIL_STEP
		var place := to_local(Vector2(mark.x, mark.y)) - Vector2(0.0, GLIDE_LIFT)
		var lane := Vector2(-GLIDE_TRAIL_GAP, GLIDE_LANES[number % GLIDE_LANES.size()])
		var at := place.rotated(-_direction.angle()) + lane
		Wind.streak(self, _direction, number, Clock.tick - int(mark.z), at)
	draw_set_transform_matrix(Transform2D.IDENTITY)


## O fogo sai da palma de quem está em feet e aponta para onde ele olhava. De frente e de
## costas, ela fica ao lado da linha da frente, e o jato vai entrando nela.
func _draw_jet(clip: StringName, age: int, feet: Vector2, way: Vector2) -> void:
	var palm := PlayerArt.palm(way)
	var index := JET.frame(clip, age)
	var slices := roundi(absf(palm.x) / ArtTexture.PIXEL) if way.x == 0.0 else 0
	for i: int in slices + 1:
		var part := Rect2(i * JET_SLICE, -JET.cell.y, JET_SLICE, JET.cell.y * 2.0)
		if i == 0:
			part = part.grow_side(SIDE_LEFT, JET.cell.x)
		if i == slices:
			part = part.grow_side(SIDE_RIGHT, JET.cell.x)
		var at := feet + palm - Vector2(signf(palm.x) * i * ArtTexture.PIXEL, 0.0)
		draw_set_transform_matrix(Transform2D(way.angle(), ArtTexture.pixel(at)))
		JET.draw_part(self, index, part)
	draw_set_transform_matrix(Transform2D.IDENTITY)
