extends "res://tools/route_test.gd"
## O piloto das sementes, a serviço de tools/seed_run_test.gd: entra numa dungeon numa ordem que
## a rota do jogo original não previu e abre os baús que a lógica promete para aquela visita. Não
## joga nada sozinho: o teste abre a dungeon pelo fluxo do jogo e pede uma visita (visit).
##
## Anda como o piloto das dungeons (tools/route_test.gd), pelos mesmos botões, mas decide
## sozinho aonde ir, como quem joga sem saber a ordem:
## - vai ao baú prometido mais perto, entre os que têm caminho agora;
## - sem caminho para nenhum, mexe no que alcança: toca um guizo roxo, ou faz um dos lances da
##   rota escrita em tools/route_plans.gd (as tochas, a placa e a corrida, o bloco, o vento),
##   cada um uma vez até algo mudar;
## - o guizo que troca as cercas entra na própria busca do caminho: cada casa vale por uma em
##   cada estado dos guizos, e o golpe é um passo como outro qualquer;
## - com todos os baús da visita abertos, vai ao chefe, se a dungeon já se vence.
## Nunca teletransporta. O que não alcança fica fechado, e o teste sai pela pausa e volta pela
## porta, como o jogador faria, antes de chamar aquilo de trava.

## O golpe num guizo no meio do caminho, além dos passos de Move.
const HIT := 100
const FENCES: Array[int] = [ChapterMap.Block.BARRIER, ChapterMap.Block.BARRIER_ALT]
const BLOW_REACH := 4
## O item que cada passo da rota usa.
const STEP_TOOLS := {
	"throw": Item.Id.BOOMERANG,
	"fire": Item.Id.FIRE,
	"flame": Item.Id.FIRE,
	"bomb": Item.Id.BOMB,
	"blow": Item.Id.FAN,
	"leash": Item.Id.LEASH,
	"blast": Item.Id.FAN,
}
## Passos que começam indo a uma casa.
const PLACED: Array[String] = [
	"go", "throw", "fire", "flame", "bomb", "blow", "leash", "sword", "push", "blast"
]
## As paredes que só a bomba soprada abre, fora das rotas: a casa de onde se sopra, a direção e
## a vaga, pelo baú que cada uma guarda.
const BLASTS := {
	5: {"G": ["blast", Vector2i(92, 9), Vector2i.UP, "5"]},
	6:
	{
		"I": ["blast", Vector2i(89, 35), Vector2i.UP, "5"],
		"J": ["blast", Vector2i(89, 49), Vector2i.UP, "6"],
	},
	8: {"M": ["blast", Vector2i(14, 63), Vector2i.DOWN, "3"]},
}
## Casas de um buraco, no rumo do vento, que ainda assustam, e quanto cada uma pesa na busca.
const WIND_FEAR := 4
const WIND_COST := 15
## Ticks de um sopro que gira um cata-vento.
const SPIN_TICKS := 80
## Passos que só conferem o jogo original.
const CHECKS: Array[String] = ["expect", "cleared"]
## Tentativas de um mesmo baú até algo mudar na dungeon.
const TRIES := 3
## Lances de uma visita antes de desistir dela.
const MAX_MOVES := 160

## As cercas de guizo, por casa: [bit do guizo, aberta agora].
var _fences := {}
## De onde se acerta um guizo, por casa: [bit, direção, item].
var _hits := {}
## O bit de cada guizo, pela sala dele, ou um só na dungeon de um guizo.
var _bits := {}
## Passos de cada casa nesta busca, sem contar as cercas.
var _steps_from := {}
## Golpes de guizo que não pegaram: [casa, direção, item].
var _misses := {}
## O que pesa estar em cada casa no vento, mais perto de ser jogado num buraco.
var _fear := {}
## As vagas que só a bomba soprada abre, na dungeon aberta.
var _blasted := []
## Se o último passo da rota deu certo.
var _went_well := false
## Com "conta" na linha de comando, escreve cada lance.
var _tells := OS.get_cmdline_user_args().has("conta")


## O piloto começaria a jogar sozinho.
func _run() -> void:
	pass


## Uma visita à dungeon aberta. Devolve as letras dos baús esperados que ficaram fechados, e
## "chefe" se a sala do chefe era esperada e ele não chegou.
func visit(chapter: Chapter, number: int, expected: Array, boss: bool) -> Array[String]:
	_enter(chapter)
	var blasts: Dictionary = BLASTS.get(number, {})
	_blasted = blasts.values().map(func(step: Array) -> String: return step[3])
	var lances := _lances_of(RoutePlans.route(number))
	for letter: String in blasts:
		lances.append([letter, [blasts[letter]]])
	var tried := {}
	var mark := _progress()
	for _move: int in MAX_MOVES:
		var left := expected.filter(func(letter: String) -> bool: return not _is_open(letter))
		if left.is_empty() and (not boss or _in_boss_room()):
			break
		var moved := false
		if left.is_empty():
			moved = await _try_boss(tried)
		else:
			moved = await _try_chest(left, tried)
		if not moved:
			moved = await _try_eye(tried)
		if not moved:
			moved = await _try_lance(lances, left if left else ["chefe"], tried)
		if not moved:
			moved = await _try_pinwheel(tried)
		if not moved:
			break
		if _progress() != mark:
			mark = _progress()
			tried.clear()
	_release_all()
	var missed: Array[String] = []
	for letter: String in expected:
		if not _is_open(letter):
			missed.append(letter)
	if boss and not _in_boss_room():
		missed.append("chefe")
	return missed


## Esquece o capítulo, que vai sair da árvore.
func forget() -> void:
	_release_all()
	_chapter = null
	_player = null


func _enter(chapter: Chapter) -> void:
	_chapter = chapter
	_player = chapter.player()
	_map = chapter.map
	_bits.clear()
	_misses.clear()
	_find_stairs()
	_player.invulnerable = true
	_player.sprint.double_tap_window = 0.0
	chapter.bone_drop_chance = 0
	chapter.bone_drop_sure_health = -1
	_query.exclude = [_player.get_rid()]
	_dismiss_guards()
	_clear_enemies()
	_falls = 0


# --- O que tentar -------------------------------------------------------


## O baú mais perto, entre os que têm caminho agora.
func _try_chest(left: Array, tried: Dictionary) -> bool:
	var spots: Array[Vector2i] = []
	var letter_at := {}
	for letter: String in left:
		if tried.get(letter, 0) >= TRIES:
			continue
		for dir: Vector2i in DIRS:
			var spot := _map.find(letter) + dir
			if not letter_at.has(spot):
				letter_at[spot] = letter
				spots.append(spot)
	var nearest := _nearest(spots)
	if nearest == ChapterMap.NO_CELL:
		return false
	var chosen: String = letter_at[nearest]
	tried[chosen] = tried.get(chosen, 0) + 1
	_tell("baú %s" % chosen)
	await _open_chest(chosen)
	return true


func _try_boss(tried: Dictionary) -> bool:
	if tried.get("chefe", 0) >= TRIES:
		return false
	var goal := _map.find(_chapter.data.goal)
	var spots: Array[Vector2i] = [goal + Vector2i.LEFT * 2, goal + Vector2i.RIGHT * 2]
	for k: int in range(2, 5):
		spots.append(goal + Vector2i.DOWN * k)
	if _nearest(spots.filter(_map.is_firm)) == ChapterMap.NO_CELL:
		return false
	tried["chefe"] = tried.get("chefe", 0) + 1
	_tell("chefe")
	await _reach_boss()
	return true


## Um guizo roxo que ainda cala, da casa ao lado com a espada ou de longe com o frisbee.
func _try_eye(tried: Dictionary) -> bool:
	return await _try_trigger(
		tried, DoorBell, ChapterMap.Block.EYE_DOOR, ChapterLogic.BONE_REACH, Item.Id.BOOMERANG
	)


## Um cata-vento que ainda roda solto, fora do alcance do lance da rota.
func _try_pinwheel(tried: Dictionary) -> bool:
	return await _try_trigger(
		tried, Pinwheel, ChapterMap.Block.PINWHEEL_DOOR, BLOW_REACH, Item.Id.FAN
	)


func _try_trigger(
	tried: Dictionary, script: Script, kind: ChapterMap.Block, reach: int, tool: int
) -> bool:
	_scan()
	var spots: Array[Vector2i] = []
	var aims := {}
	for trigger: RoomTrigger in _in_chapter(script):
		var cell := ChapterMap.cell_of(trigger.global_position)
		if trigger.held or not _doors_are(_room_of(cell), kind, false):
			continue
		for line: Array in _lines_to(cell, reach, script == DoorBell, _player.has_tool(tool), tool):
			if not tried.has([line[0], line[1]]) and not aims.has(line[0]):
				aims[line[0]] = line
				spots.append(line[0])
	var spot := _nearest(spots)
	if spot == ChapterMap.NO_CELL:
		return false
	var dir: Vector2i = aims[spot][1]
	var used: int = aims[spot][2]
	tried[[spot, dir]] = true
	_tell("%s de %s para %s" % [ChapterMap.Block.keys()[kind], spot, dir])
	if not await _travel([spot]):
		return true
	await _stop()
	_player.facing = Vector2(dir)
	if used == Item.Id.NONE:
		await _hold(&"attack", 3)
	else:
		await _use(used, 80 if used == Item.Id.FAN else 2)
	await _frames(20)
	await _settle_tools()
	return true


## Casas de chão na linha de um alvo: [casa, direção até ele, item]. Da casa ao lado vale a
## espada, com sword, e de longe o item, com armed.
func _lines_to(target: Vector2i, reach: int, sword: bool, armed: bool, tool: int) -> Array:
	var lines := []
	var room := _room_of(target)
	for step: Vector2i in DIRS:
		for k: int in range(1, reach + 1):
			var cell := target + step * k
			if _room_of(cell) != room or _fences.has(cell):
				break
			if _map.railed.has(cell) or _map.tile(cell) == MapLegend.TORCH:
				continue
			var kind: int = _grid.get(cell, Cell.SOLID)
			if kind in PITS:
				continue
			if kind != Cell.FLOOR:
				break
			if k == 1 and sword:
				lines.append([cell, -step, Item.Id.NONE])
			elif armed:
				lines.append([cell, -step, tool])
	return lines


## O primeiro lance da rota que ainda não fez desde a última novidade, que não está pronto e
## que dá para começar daqui. Antes, os que na rota levam a um baú que falta, e, entre eles, os
## que mexem em alguma coisa. Os que só atravessam um lugar ficam para depois.
func _try_lance(lances: Array, left: Array, tried: Dictionary) -> bool:
	for rank: int in 4:
		for i: int in lances.size():
			var steps: Array = lances[i][1]
			var place := 0 if lances[i][0] in left else 2
			if steps.all(_only_walks):
				place += 1
			if place != rank or tried.has(i) or _is_settled(steps):
				continue
			if await _play_lance(steps):
				tried[i] = true
				return true
	return false


## Faz um lance. Os primeiros passos que não têm caminho, ou pedem um item que ele não tem,
## ficam de fora, e o primeiro que falha depois deles encerra o lance. Falso se nada se fez.
func _play_lance(lance: Array) -> bool:
	var acted := false
	var steps := lance
	var swap := _swap_between_flames(lance)
	if swap > 0:
		if _nearest([lance[swap][1]]) == ChapterMap.NO_CELL:
			return false
		await _travel([lance[swap][1]])
		steps = _turned(lance, swap)
	for step: Array in steps:
		var kind: String = step[0]
		if kind in CHECKS:
			continue
		if STEP_TOOLS.has(kind) and not _player.has_tool(STEP_TOOLS[kind]):
			continue
		var placed := kind in PLACED
		if not acted:
			if not placed or _nearest([step[1]]) == ChapterMap.NO_CELL:
				continue
			_tell("lance %s" % str(lance))
		_went_well = false
		await _step(step)
		if placed and not _went_well:
			return acted
		acted = true
	return acted


## As tochas do canil: o passo do guizo entre as duas chamas, ou zero nos outros lances.
static func _swap_between_flames(lance: Array) -> int:
	for i: int in range(1, lance.size()):
		if lance[i][0] == "throw" and lance[i - 1][0] == "flame":
			return i
	return 0


## O mesmo lance começando pela tocha cuja cerca está aberta agora, já diante do guizo.
func _turned(lance: Array, swap: int) -> Array:
	var first: Array = lance[swap - 1]
	_scan()
	var fence: Vector2i = first[1] + first[2]
	if not _fences.has(fence) or _fences[fence][1]:
		return lance
	var turned := lance.duplicate()
	for i: int in range(swap + 1, lance.size()):
		if lance[i][0] == "flame":
			turned[swap - 1] = lance[i]
			turned[i] = first
			break
	return turned


## Se o que o lance faz já está feito: a porta aberta, ou o cata-vento travado.
func _is_settled(steps: Array) -> bool:
	var last: Array = steps[-1]
	match last[0]:
		"cleared":
			return _chapter.block_cleared(last[1])
		"blast":
			return _chapter.block_cleared(last[3])
		"expect":
			return _doors_are(_room_of(last[1]), last[2])
		"push":
			var room := _room_of(last[1])
			return _chapter.obstacle_slots().all(
				func(slot: String) -> bool:
					var is_gate := _map.block_type(slot) == ChapterMap.Block.GATE
					var here := is_gate and _room_of(_map.find(slot)) == room
					return not here or _chapter.block_cleared(slot)
			)
		"blow":
			return _in_chapter(Pinwheel).any(
				func(wheel: Pinwheel) -> bool:
					var offset: Vector2i = ChapterMap.cell_of(wheel.global_position) - last[1]
					var far := absi(offset.x) + absi(offset.y)
					return wheel.held and far <= BLOW_REACH and offset == last[2] * far
			)
	return false


## Reparte a rota em lances, [o baú a que levam, os passos]: os passos entre um baú e outro,
## cortados também onde uma porta abre de vez e em cada cata-vento. Os que só trocam as cercas
## saem, porque a busca já os faz. Cada sequência de casas de passagem vale também sozinha, para
## atravessar o vento com a porta já aberta.
static func _lances_of(route: Array) -> Array:
	var lances := []
	var pieces := []
	var piece := []
	for step: Array in route:
		var closes: bool = step[0] in ["chest", "boss"]
		var ends := closes
		if not closes:
			piece.append(step)
			if step[0] == "expect" and step[2] in FENCES:
				if piece.all(_only_swaps):
					piece = []
				continue
			ends = step[0] in CHECKS or step[0] == "blow" and step[3] >= SPIN_TICKS
		if ends:
			if not piece.all(_only_swaps):
				pieces.append(piece)
			piece = []
		if closes:
			var target: String = step[1] if step[0] == "chest" else "chefe"
			for whole: Array in pieces + _walks_in(pieces):
				lances.append([target, whole])
			pieces = []
	return lances


## As sequências de casas de passagem que são parte de um lance.
static func _walks_in(pieces: Array) -> Array:
	var walks := []
	for whole: Array in pieces:
		var walk := []
		for step: Array in whole + [["wait", 0]]:
			if step[0] == "go":
				walk.append(step)
				continue
			if walk.size() > 1 and walk.size() < whole.size():
				walks.append(walk)
			walk = []
	return walks


static func _only_walks(step: Array) -> bool:
	return step[0] in ["go", "race", "hold", "until", "wait"]


static func _only_swaps(step: Array) -> bool:
	return step[0] in ["sword", "throw", "wait"] or step[0] == "expect" and step[2] in FENCES


## O que já mudou de vez na dungeon.
func _progress() -> int:
	var count := 0
	for chest: Chest in _chapter.chests():
		count += int(chest.is_open)
	for slot: String in _chapter.obstacle_slots():
		var kind := _map.block_type(slot)
		if kind not in FENCES and kind != ChapterMap.Block.TIMED_GATE:
			count += int(_chapter.block_cleared(slot))
	return count + (_chapter.mechanisms.solved()["held"] as Dictionary).size()


func _is_open(letter: String) -> bool:
	return _chapter.chest_is_open(letter)


## Além dos passos da rota, a bomba soprada: solta a bomba e a leva com a ventarola.
func _step(step: Array) -> void:
	if step[0] != "blast":
		await super(step)
		return
	for _try: int in TRIES:
		if not await _travel([step[1]]):
			break
		await _stop()
		_player.facing = Vector2(step[2])
		Loadout.assign(&"item_x", Item.Id.BOMB)
		Loadout.assign(&"item_a", Item.Id.FAN)
		for _i: int in 300:
			if _player.belt.charges_left(Item.Id.BOMB) != 0:
				break
			await _frames(1)
		await _frames(70)
		await _hold(&"item_x", 2)
		Input.action_press(&"item_a")
		for _i: int in 240:
			await _frames(1)
			if get_tree().get_first_node_in_group("bombs") == null:
				break
		_release_all()
		await _frames(30)
		if _chapter.block_cleared(step[3]):
			break
	_leg("bomba soprada de %s" % step[1], _chapter.block_cleared(step[3]), _why)


func _in_boss_room() -> bool:
	return _room_of(_here()) == _room_of(_map.find(_chapter.data.goal))


func _tell(what: String) -> void:
	if _tells:
		print("    %s: %s" % [_here(), what])


# --- Por cima do piloto das dungeons ------------------------------------


func _leg(what: String, passed: bool, why := "") -> void:
	_went_well = passed
	if _tells and not passed:
		print("    não deu: %s (%s), Giorgino em %s" % [what, why, _here()])


## O aviso do piloto das dungeons não serve aqui: quem fica sem caminho sai pela pausa.
func _check_way_back(_location: String) -> void:
	pass


## Sem teletransporte.
func _teleport_near(_cells: Array) -> void:
	_release_all()


## No vento, acerta a linha com mais cuidado: o vão de uma casa só deixa entrar no meio dele.
func _steer_both(offset: Vector2) -> void:
	var slack := 1.0 if _feels_wind() else DEADZONE
	_press(&"move_right", offset.x > slack)
	_press(&"move_left", offset.x < -slack)
	_press(&"move_down", offset.y > slack)
	_press(&"move_up", offset.y < -slack)


# --- A busca, com os guizos ---------------------------------------------


func _scan() -> void:
	_fences.clear()
	super()
	_steps_from.clear()
	_hits.clear()
	for bell: Vector2i in _map.find_all(ChapterLogic.CRYSTAL):
		_find_hits(bell)


## A cerca de guizo é chão, aberto ou não conforme os golpes do caminho.
func _classify_slot(character: String, cell: Vector2i) -> Cell:
	if _map.block_type(character) in FENCES:
		_fences[cell] = [_bit_of(cell), _chapter.block_cleared(character, cell)]
		return Cell.FLOOR
	if character in _blasted and not _chapter.block_cleared(character, cell):
		return Cell.SOLID
	return super(character, cell)


## O vento que leva a um buraco assusta mais quanto mais perto ele está.
func _scan_wind() -> void:
	super()
	_fear.clear()
	for fan: Vector2i in FanWind.fans_in(_map):
		var way: Vector2i = FanWind.WAYS[_map.tile(fan)]
		for cell: Vector2i in FanWind.cells_of(_map, fan):
			for k: int in range(1, WIND_FEAR + 1):
				if _grid.get(cell + way * k, Cell.SOLID) in PITS:
					_fear[cell] = maxi(_fear.get(cell, 0), (WIND_FEAR + 1 - k) * WIND_COST)
					break


func _bit_of(cell: Vector2i) -> int:
	var scope := Rect2i() if _chapter.mechanisms.one_crystal else _room_of(cell)
	if not _bits.has(scope):
		_bits[scope] = _bits.size()
	return _bits[scope]


func _find_hits(bell: Vector2i) -> void:
	var bit := _bit_of(bell)
	var has_bone := _player.has_tool(Item.Id.BOOMERANG)
	var aims := _lines_to(bell, ChapterLogic.BONE_REACH, true, has_bone, Item.Id.BOOMERANG)
	if _player.has_tool(Item.Id.FIRE) and not has_bone:
		for aim: Array in _lines_to(bell, ChapterLogic.FLAME_REACH, false, true, Item.Id.FIRE):
			if _is_bare(bell, aim[0]):
				aims.append(aim)
	for aim: Array in aims:
		if not _misses.has(aim):
			(_hits.get_or_add(aim[0], []) as Array).append([bit, aim[1], aim[2]])


## Se nada no meio do caminho para a chama, que não passa por cima de tocha nem de gradil.
func _is_bare(from: Vector2i, to: Vector2i) -> bool:
	var step := (to - from).sign()
	var cell := from + step
	while cell != to:
		if _map.railed.has(cell) or _map.tile(cell) == MapLegend.TORCH:
			return false
		cell += step
	return true


## Passos de uma casa, guardados durante a busca. Sobre o buraco no vento as orelhas não vão.
func _steps(cell: Vector2i, flying: bool) -> Array:
	var key := [cell, flying]
	if not _steps_from.has(key):
		_steps_from[key] = _moves(cell, flying).filter(
			func(move: Array) -> bool:
				return not (move[2] == Move.FLY and _windy.has(move[0]) and _grid[move[0]] in PITS)
		)
	return _steps_from[key]


## Se as cercas deixam dar o passo, com estes guizos trocados.
func _lets_through(cell: Vector2i, move: Array, swapped: int) -> bool:
	if _fences.is_empty():
		return true
	var next: Vector2i = move[0]
	if _is_shut(next, swapped):
		return false
	if move[2] == Move.LEASH:
		var step: Vector2i = move[3]
		var between := cell + step
		while between != next:
			if _is_shut(between, swapped):
				return false
			between += step
	return true


func _is_shut(cell: Vector2i, swapped: int) -> bool:
	if not _fences.has(cell):
		return false
	var fence: Array = _fences[cell]
	return fence[1] == ((swapped >> int(fence[0])) & 1 == 1)


## A casa mais perto entre estas, pelo caminho, ou NO_CELL.
func _nearest(cells: Array) -> Vector2i:
	if cells.is_empty():
		return ChapterMap.NO_CELL
	if _here() in cells:
		return _here()
	var targets: Array[Vector2i] = []
	targets.assign(cells)
	_avoided.clear()
	var path := _plan(targets)
	return ChapterMap.NO_CELL if path.is_empty() else path[-1][0]


## Caminho mais barato até uma das casas: lista de [casa, passo, direção, item], com os
## golpes nos guizos no meio. O estado é a casa, se ele está voando e quais guizos já trocou.
func _plan(targets: Array[Vector2i]) -> Array:
	_scan()
	var goal := {}
	for target: Vector2i in targets:
		goal[target] = true
	var width := _map.width
	var states := 1 << _bits.size()
	var here := _here()
	var first := (here.y * width + here.x) * 2 * states
	var cost := {first: 0}
	var back := {}
	var buckets: Array = [[first]]
	var index := 0
	while index < buckets.size():
		var bucket: Array = buckets[index]
		while not bucket.is_empty():
			var key: int = bucket.pop_back()
			if cost[key] != index:
				continue
			var swapped := key % states
			@warning_ignore("integer_division")
			var place := key / states
			var flying := place & 1 == 1
			var spot := place >> 1
			@warning_ignore("integer_division")
			var cell := Vector2i(spot % width, spot / width)
			if goal.has(cell) and not flying:
				return _trace(back, key)
			for move: Array in _steps(cell, flying):
				var next: Vector2i = move[0]
				if _avoided.has(next) or not _lets_through(cell, move, swapped):
					continue
				var aloft: bool = move[2] == Move.FLY and _grid[next] in PITS
				var next_key := ((next.y * width + next.x) * 2 + int(aloft)) * states + swapped
				var total: int = index + move[1]
				if _windy.has(next):
					total += 12 + _fear.get(next, 0)
				if total < cost.get(next_key, 1 << 30):
					cost[next_key] = total
					back[next_key] = [key, [next, move[2], move[3]]]
					_drop_in(buckets, total, next_key)
			if flying:
				continue
			for hit: Array in _hits.get(cell, []):
				var rung_key := key ^ (1 << int(hit[0]))
				var total := index + (4 if hit[2] == Item.Id.NONE else 8)
				if total < cost.get(rung_key, 1 << 30):
					cost[rung_key] = total
					back[rung_key] = [key, [cell, HIT, hit[1], hit[2]]]
					_drop_in(buckets, total, rung_key)
		index += 1
	return []


func _drop_in(buckets: Array, at: int, key: int) -> void:
	while buckets.size() <= at:
		buckets.append([])
	(buckets[at] as Array).append(key)


func _trace(back: Dictionary, key: int) -> Array:
	var path: Array = []
	while back.has(key):
		var link: Array = back[key]
		path.push_front(link[1])
		key = link[0]
	return path


## Segue o caminho, parando em cada guizo para o golpe.
func _follow(path: Array) -> bool:
	var leg: Array = []
	for step: Array in path:
		if step[1] != HIT:
			leg.append(step)
			continue
		if not leg.is_empty() and not await super(leg):
			return false
		leg = []
		await _land()
		if not await _ring(step):
			return false
	return leg.is_empty() or await super(leg)


## Golpeia o guizo daquela casa. Sem efeito, esquece a linha, e a busca acha outra.
func _ring(step: Array) -> bool:
	var dir: Vector2i = step[2]
	var bell := _bell_ahead(step[0], dir)
	for _try: int in 2:
		await _stop()
		_player.facing = Vector2(dir)
		var was := bell.lit
		if step[3] == Item.Id.NONE:
			await _hold(&"attack", 3)
			await _frames(20)
		else:
			await _use(step[3], 2)
			await _frames(40)
			await _settle_tools()
		if bell.lit != was:
			return true
	_misses[[step[0], dir, step[3]]] = true
	_why = "o guizo não respondeu de %s para %s" % [step[0], dir]
	_tell(_why)
	return false


## O primeiro guizo das cercas naquela direção.
func _bell_ahead(cell: Vector2i, dir: Vector2i) -> JingleBell:
	var nearest: JingleBell = null
	var best := 1 << 30
	for bell: JingleBell in _in_chapter(JingleBell):
		var offset := ChapterMap.cell_of(bell.global_position) - cell
		var far := absi(offset.x) + absi(offset.y)
		if offset == dir * far and far < best:
			nearest = bell
			best = far
	return nearest
