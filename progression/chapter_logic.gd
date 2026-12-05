class_name ChapterLogic
extends RefCounted
## Lógica de alcance de um capítulo, a mesma de tools/check_chapter.py, dentro
## do jogo, para o gerador de seeds (progression/randomizer.gd). Qualquer
## mudança nas regras precisa ser feita nos dois, e o teste de fumaça imprime
## as esferas dos capítulos lineares para comparar com as do conferidor.
##
## Como no NES, que guardava o mapa em blocos e não em pixels, a lógica não
## anda casa por casa. As casas livres ligadas entre si viram uma região, e
## cada bloqueio vira uma região própria. A lógica anda pelo grafo dessas
## regiões. As regras são as do jogo: parede rachada passa com a bomba, gelo
## com a chama ou a chama forte, gelo grosso só com a chama forte, porta
## trancada depois de aberta com uma chave pequena, porta do chefe com a chave
## grande, a face de degrau sobe só com a mola e desce sempre, a do degrau
## duplo sobe só com a mola forte, e a grade abre quando a região do
## interruptor dela é alcançada. Um baú conta como alcançado se alguma casa
## vizinha for alcançada.
##
## O buraco (",", 2026-12-04) forma regiões próprias, que passam com as
## orelhas de voo. O buraco na faixa de vento de um ventilador não passa com
## nada: as orelhas não vencem o vento. A guia retrátil puxa o Giorgino em
## linha reta até a casa de chão diante de uma estaca ("+", sólida), por cima
## dos buracos, de uma casa de chão a até 7 casas dela, só na direção da
## estaca. A grade verde de tempo passa quando a região de alguma placa da
## sala dela foi alcançada, a pé ou pelo puxão da guia, e o puxão que para
## diante dela fechada também passa. A grade cujo bloco pesado está
## encostado, sem chão atrás para empurrar, exige também a guia, que puxa o
## bloco para fora.
##
## As portas de mecanismo que a sala resolve sozinha (a porta da arena e as
## barreiras do cristal) passam sem ferramenta, e a porta das tochas passa com
## a chama, como no conferidor. No canil, o que de fato exige o osso nessas
## salas fica atrás das portas do olho, que a lógica conhece.
##
## Com o osso bumerangue, a placa da grade verde também é alcançada de longe
## (2026-12-05): de uma casa de chão alcançada na linha ou na coluna dela, a
## até BONE_REACH casas, por cima de buraco, abismo e chão. Ferramentas que
## uma vaga exige além da regra do tipo dela vêm dos dados (SLOT_TOOLS), como
## as tochas que só o osso alcança.
##
## O abismo ("`", 2026-12-04) forma regiões próprias, em que não se entra.
## Uma linha reta de casas de abismo, com buraco comum misturado, de até
## GLIDE_GAP casas entre duas casas de chão do mesmo nível passa com o voo
## planado da coleira de fusão (coleira, orelhas e ventarola), nas duas
## direções. A muralha de ferro passa com a bazuca (coleira, bomba e chama) e
## o gelo eterno com o lança-chamas (coleira, ventarola e chama). Uma
## passagem que exige várias ferramentas exige todas.
##
## Numa visita à dungeon, cada chave pequena pode ser gasta em qualquer porta
## alcançada, e a ordem importa. A lógica percorre todas as ordens: um estado
## é o conjunto de portas abertas, e os estados sem saída, em que não sobra
## porta alcançada para gastar chave, são os fins possíveis da visita. Um baú
## é garantido com um conjunto de ferramentas quando é alcançado em todos
## esses fins, qualquer que seja a ordem. Sair da dungeon e entrar de novo
## fecha as portas e devolve as chaves, então o pior que uma ordem ruim faz é
## obrigar a sair e voltar.

const NO_NODE := -1
const HOLE := ","
const ABYSS := "`"
## Casas de abismo e buraco que o voo planado atravessa, no máximo.
const GLIDE_GAP := 11
const STAKE := "+"
## Vaga das casas de buraco no vento, que nada atravessa.
const WINDY := ",~"
## Alcance da guia retrátil e do vento do ventilador, em casas.
const LEASH_REACH := 7
const WIND_REACH := 7
## Alcance do osso bumerangue, em casas (items/boomerang.gd, 192 px).
const BONE_REACH := 6
## Objetos de pé em que o osso bate e volta, antes de chegar à placa.
const BONE_STOPS := "!◎⇒⇐⇑⇓✱"
const ROOM_TILES := ChapterRooms.ROOM_TILES
## Placa de pressão da grade verde de tempo.
const PLATE := ";"
## Portas de mecanismo que a sala resolve sozinha, sem ferramenta.
const FREE_BLOCKS := [
	ChapterMap.Block.SHUTTER, ChapterMap.Block.BARRIER, ChapterMap.Block.BARRIER_ALT
]

var map: ChapterMap
## Ferramentas que o chefe exige, como bits de Item.
var goal_tools := 0

var _rooms: Array = []
## Região de cada casa livre.
var _node_of := {}
## Vaga de bloqueio de cada região, ou "" para chão livre.
var _node_slot: Array[String] = []
## Passagens entre regiões: [de, para, ferramentas exigidas como bits,
## regiões das grades verdes que o puxão da guia atravessa].
var _edges: Array[Array] = []
var _edges_from: Array[Array] = []
## Primeira casa de cada região, em ordem de leitura.
var _node_cell: Array[Vector2i] = []
## Regiões das placas da sala de cada grade verde, pela região da grade.
var _plate_sources := {}
## Regiões de onde o osso alcança uma placa da sala de cada grade verde.
var _plate_throws := {}
## Ferramentas que cada vaga exige além da regra do tipo, como bits de Item.
var _slot_need := {}
## Letras dos baús, em ordem, e as regiões vizinhas de cada um.
var _locations: Array[String] = []
var _location_nodes := {}
var _gates: Array[String] = []
## Região do interruptor de cada grade.
var _gate_source := {}
## Ferramenta que cada grade exige além do interruptor, como bits de Item.
var _gate_need := {}
## Casas de buraco na faixa de vento de um ventilador.
var _windy := {}
var _locked: Array[String] = []
var _start_node := NO_NODE
var _goal_node := NO_NODE


func _init(data: ChapterData) -> void:
	map = ChapterMap.new(data.rows, data.blocks)
	_rooms = data.rooms
	for id: int in data.goal_tools:
		goal_tools |= Item.bit(id)
	for slot: String in data.slot_tools:
		var need := 0
		for id: int in data.slot_tools[slot]:
			need |= Item.bit(id)
		_slot_need[slot] = need
	var slots: Array = data.blocks.keys()
	slots.sort()
	for slot: String in slots:
		if data.blocks[slot] == ChapterMap.Block.LOCKED:
			_locked.append(slot)
		elif data.blocks[slot] == ChapterMap.Block.GATE:
			_gates.append(slot)
	_build_graph()
	_start_node = _node_of.get(map.find("@"), NO_NODE)
	_goal_node = _node_of.get(map.find(data.goal), NO_NODE)


## Baús alcançados em todos os fins possíveis de uma visita com as
## ferramentas dadas, em ordem alfabética.
func guaranteed(items: Dictionary, tools: int) -> Array[String]:
	var ends := dead_ends(items, tools)
	var result: Array[String] = []
	for location: String in _locations:
		var everywhere := true
		for end: Dictionary in ends:
			if not end["collected"].has(location):
				everywhere = false
				break
		if everywhere:
			result.append(location)
	return result


## Vencível com as ferramentas dadas em qualquer ordem de abrir portas: todo
## fim de visita alcança o chefe com o que ele exige.
func is_beatable(items: Dictionary, tools: int) -> bool:
	for end: Dictionary in dead_ends(items, tools):
		if not end["reached"].has(_goal_node) or (end["tools"] & goal_tools) != goal_tools:
			return false
	return true


## Ordem em que os baús se tornam alcançáveis com todas as portas abertas, em
## esferas, para comparar com tools/check_chapter.py.
func spheres(items: Dictionary, tools: int) -> Array:
	var opened := {}
	for slot: String in _locked:
		opened[slot] = true
	return settle(items, tools, opened)["order"]


## Fins possíveis de uma visita: os estados sem porta alcançada para gastar
## chave, cada um com o que foi alcançado e ganho até ali.
func dead_ends(items: Dictionary, tools: int) -> Array[Dictionary]:
	var ends: Array[Dictionary] = []
	var seen := {}
	var stack: Array[Dictionary] = [{}]
	while not stack.is_empty():
		var opened: Dictionary = stack.pop_back()
		var key := _state_key(opened)
		if seen.has(key):
			continue
		seen[key] = true
		var settled := settle(items, tools, opened)
		var doors: Array[String] = []
		if settled["keys"] - opened.size() > 0:
			doors = _doors_in_reach(settled["reached"], settled["tools"], opened)
		if doors.is_empty():
			ends.append(settled)
		for door: String in doors:
			var next := opened.duplicate()
			next[door] = true
			stack.append(next)
	return ends


## Abre tudo o que alcança com as portas dadas, ganha os itens e repete até
## não haver novidade. Devolve as regiões alcançadas, as ferramentas, as
## chaves, os baús abertos e a ordem deles em esferas.
func settle(items: Dictionary, starting_tools: int, opened: Dictionary) -> Dictionary:
	var tools := starting_tools
	var keys := 0
	var collected := {}
	var order := []
	var reached := {}
	var progressed := true
	while progressed:
		reached = reachable_nodes(_start_node, tools, opened)
		var fresh: Array[String] = []
		for location: String in _locations:
			if not collected.has(location) and _touches(reached, _location_nodes[location]):
				fresh.append(location)
		progressed = not fresh.is_empty()
		if progressed:
			order.append(fresh)
		for location: String in fresh:
			collected[location] = true
			var item: int = items.get(location, Item.Id.NONE)
			if item == Item.Id.KEY:
				keys += 1
			elif item in Item.PERMANENT:
				tools = Item.collect(tools, item)
	return {
		"reached": reached, "tools": tools, "keys": keys, "collected": collected, "order": order
	}


## Regiões alcançáveis a partir de start, num dicionário usado como conjunto.
## Uma passagem recusada fica guardada e é tentada de novo quando o alcance
## cresce, porque a grade e a grade verde dependem do que já foi alcançado (o
## interruptor e a placa), como em tools/check_chapter.py.
func reachable_nodes(start: int, tools: int, opened: Dictionary) -> Dictionary:
	var reached := {start: true}
	var frontier: Array[int] = [start]
	var waiting: Array[Array] = []
	while not frontier.is_empty():
		while not frontier.is_empty():
			var node: int = frontier.pop_back()
			for edge: Array in _edges_from[node]:
				if reached.has(edge[1]):
					continue
				if _can_pass(edge, tools, opened, reached):
					reached[edge[1]] = true
					frontier.append(edge[1])
				else:
					waiting.append(edge)
		var still: Array[Array] = []
		for edge: Array in waiting:
			if reached.has(edge[1]):
				continue
			if _can_pass(edge, tools, opened, reached):
				reached[edge[1]] = true
				frontier.append(edge[1])
			else:
				still.append(edge)
		waiting = still
	return reached


## Portas trancadas, ainda fechadas, vizinhas de uma região alcançada.
func _doors_in_reach(reached: Dictionary, tools: int, opened: Dictionary) -> Array[String]:
	var doors: Array[String] = []
	for edge: Array in _edges:
		var slot := _node_slot[edge[1]]
		if not reached.has(edge[0]) or doors.has(slot) or opened.has(slot):
			continue
		if map.block_type(slot) != ChapterMap.Block.LOCKED:
			continue
		if edge[2] != 0 and (tools & edge[2]) != edge[2]:
			continue
		doors.append(slot)
	return doors


func _can_pass(edge: Array, tools: int, opened: Dictionary, reached: Dictionary) -> bool:
	if edge[2] != 0 and (tools & edge[2]) != edge[2]:
		return false
	for gate: int in edge[3]:
		if not _plate_reached(gate, reached, tools):
			return false
	return _can_enter_slot(_node_slot[edge[1]], tools, opened, reached, edge[1])


## Verdadeiro se a região de alguma placa da sala da grade verde já foi
## alcançada, ou, com o osso bumerangue, a região de onde ele alcança a placa.
func _plate_reached(gate: int, reached: Dictionary, tools: int) -> bool:
	for plate: int in _plate_sources.get(gate, []):
		if reached.has(plate):
			return true
	if not Item.has(tools, Item.Id.BOOMERANG):
		return false
	for source: int in _plate_throws.get(gate, []):
		if reached.has(source):
			return true
	return false


func _can_enter_slot(
	slot: String, tools: int, opened: Dictionary, reached: Dictionary, node: int
) -> bool:
	if slot == "":
		return true
	if slot == HOLE:
		return Item.has(tools, Item.Id.EARS)
	if slot == ABYSS or slot == WINDY:
		# O abismo só o voo planado passa, por cima (_glides), e o buraco no
		# vento só o puxão da guia.
		return false
	var extra: int = _slot_need.get(slot, 0)
	if (tools & extra) != extra:
		return false
	var kind := map.block_type(slot)
	if kind in FREE_BLOCKS:
		return true
	var passes := false
	match kind:
		ChapterMap.Block.GATE:
			var need: int = _gate_need.get(slot, 0)
			passes = reached.has(_gate_source.get(slot, NO_NODE)) and (tools & need) == need
		ChapterMap.Block.CRACKED:
			passes = Item.has(tools, Item.Id.BOMB)
		ChapterMap.Block.BOARDED:
			passes = Item.has(tools, Item.Id.STRONG_BOMB)
		ChapterMap.Block.ICE:
			passes = Item.has(tools, Item.Id.FIRE) or Item.has(tools, Item.Id.STRONG_FIRE)
		ChapterMap.Block.THICK_ICE:
			passes = Item.has(tools, Item.Id.STRONG_FIRE)
		# A muralha de ferro só abre com a bazuca, e o gelo eterno só derrete
		# com o lança-chamas: as combinações da coleira de fusão.
		ChapterMap.Block.IRON_WALL:
			passes = _has_all(tools, [Item.Id.FUSION, Item.Id.BOMB, Item.Id.FIRE])
		ChapterMap.Block.ETERNAL_ICE:
			passes = _has_all(tools, [Item.Id.FUSION, Item.Id.FAN, Item.Id.FIRE])
		ChapterMap.Block.LOCKED:
			passes = opened.has(slot)
		ChapterMap.Block.BOSS_DOOR:
			passes = Item.has(tools, Item.Id.BOSS_KEY)
		ChapterMap.Block.EYE_DOOR:
			# O olho de pedra da sala só abre com o osso bumerangue.
			passes = Item.has(tools, Item.Id.BOOMERANG)
		# A parede de fogo e a porta do cata-vento passam com a ventarola. A
		# porta precisa de um cata-vento na sala, o que tools/check_chapter.py
		# confere.
		ChapterMap.Block.FIRE_WALL, ChapterMap.Block.PINWHEEL_DOOR:
			passes = Item.has(tools, Item.Id.FAN)
		# A porta das tochas abre com a chama, e a grade verde de tempo com a
		# placa da sala pisada.
		ChapterMap.Block.TORCH_DOOR:
			passes = Item.has(tools, Item.Id.FIRE) or Item.has(tools, Item.Id.STRONG_FIRE)
		ChapterMap.Block.TIMED_GATE:
			passes = _plate_reached(node, reached, tools)
	return passes


static func _has_all(tools: int, ids: Array) -> bool:
	for id: int in ids:
		if not Item.has(tools, id):
			return false
	return true


func _touches(reached: Dictionary, nodes: Array) -> bool:
	for node: int in nodes:
		if reached.has(node):
			return true
	return false


func _state_key(opened: Dictionary) -> String:
	var slots: Array = opened.keys()
	slots.sort()
	return "".join(PackedStringArray(slots))


## Casa onde dá para ficar: chão ou bloqueio que não seja face de degrau. A
## estaca da guia retrátil é sólida, como parede.
func _is_space(cell: Vector2i) -> bool:
	var character := map.tile(cell)
	if character == "#" or character == " " or character == STAKE:
		return false
	if ChapterMap.is_location(character):
		return false
	if character == MapLegend.STAKE:
		return false
	return not _is_ledge(cell)


func _is_ledge(cell: Vector2i) -> bool:
	var kind := map.block_at(cell)
	return kind == ChapterMap.Block.LEDGE or kind == ChapterMap.Block.TALL_LEDGE


## Vaga da casa, ou "" para chão livre. O buraco conta como uma vaga própria,
## para as casas de buraco formarem regiões à parte.
func _slot_of(cell: Vector2i) -> String:
	var character := map.tile(cell)
	if character == HOLE:
		return WINDY if _windy.has(cell) else HOLE
	if ChapterMap.is_slot(character) or character == ABYSS:
		return character
	return ""


## Sala de uma casa, em unidades de tela: a sala maior que contém a tela, ou
## a própria tela.
func _room_of_cell(cell: Vector2i) -> Rect2i:
	var screen := Vector2i(cell.x / ROOM_TILES.x, cell.y / ROOM_TILES.y)
	for rect: Rect2i in _rooms:
		if rect.has_point(screen):
			return rect
	return Rect2i(screen, Vector2i.ONE)


## Casa de chegada de um passo e as ferramentas que ele exige, ou vazio se o
## passo não leva a lugar nenhum. A face de degrau se atravessa de uma vez até
## a casa do outro lado: para cima só com a mola, ou com a mola forte no degrau
## duplo, e para baixo sempre.
func _step_target(cell: Vector2i, step: Vector2i) -> Array:
	var next := cell + step
	if not _is_ledge(next):
		return [next, 0] if _is_space(next) else []
	if step != Vector2i.UP and step != Vector2i.DOWN:
		return []
	var slot := map.tile(next)
	var beyond := next
	while map.tile(beyond) == slot:
		beyond += step
	if not _is_space(beyond):
		return []
	var need := 0
	if step == Vector2i.UP:
		var tall := map.block_at(next) == ChapterMap.Block.TALL_LEDGE
		need = Item.bit(Item.Id.STRONG_SPRING if tall else Item.Id.SPRING)
	return [beyond, need]


## Junta as casas livres em regiões e liga as regiões pelas passagens.
func _build_graph() -> void:
	_find_windy_holes()
	for y: int in map.height:
		for x: int in map.width:
			var cell := Vector2i(x, y)
			if not _is_space(cell) or _node_of.has(cell):
				continue
			_flood(cell, _node_slot.size())
			_node_slot.append(_slot_of(cell))
			_node_cell.append(cell)
	_find_gate_sources()
	_find_plate_sources()
	_find_gate_needs()
	var pulls := _leash_pulls()
	var glides := _glides()
	var known := {}
	for y: int in map.height:
		for x: int in map.width:
			var cell := Vector2i(x, y)
			if not _node_of.has(cell):
				continue
			var targets: Array = pulls.get(cell, []).duplicate()
			targets.append_array(glides.get(cell, []))
			for step: Vector2i in ChapterMap.STEPS:
				targets.append(_step_target(cell, step))
			for target: Array in targets:
				if target.is_empty():
					continue
				var from: int = _node_of[cell]
				var to: int = _node_of[target[0]]
				var gates: Array = target[2] if target.size() > 2 else []
				var key := "%d>%d>%d>%s" % [from, to, target[1], gates]
				if from != to and not known.has(key):
					known[key] = true
					_edges.append([from, to, target[1], gates])
	for _node: int in _node_slot.size():
		_edges_from.append([])
	for edge: Array in _edges:
		_edges_from[edge[0]].append(edge)
	for y: int in map.height:
		for x: int in map.width:
			var cell := Vector2i(x, y)
			var character := map.tile(cell)
			if not ChapterMap.is_location(character):
				continue
			var nodes: Array[int] = []
			for step: Vector2i in ChapterMap.STEPS:
				if _node_of.has(cell + step):
					nodes.append(_node_of[cell + step])
			_location_nodes[character] = nodes
	_locations.assign(_location_nodes.keys())
	_locations.sort()


## Puxões da guia retrátil, pela casa de chão de onde saem, como em
## tools/check_chapter.py. A guia puxa o Giorgino até a casa diante da
## estaca, que precisa ser chão. Da estaca para fora vêm essa casa e depois
## até LEASH_REACH casas de chão, buraco ou grade verde, e cada casa de chão é
## de onde se lança. O puxão atravessa a grade verde aberta: guarda as regiões
## das grades no caminho, que passam com a placa da sala alcançada. Com a
## grade fechada, o puxão para na casa logo depois dela, do lado de quem
## lançou.
func _leash_pulls() -> Dictionary:
	var pulls := {}
	var leash := Item.bit(Item.Id.LEASH)
	for y: int in map.height:
		for x: int in map.width:
			var stake := Vector2i(x, y)
			if map.tile(stake) != STAKE:
				continue
			for step: Vector2i in ChapterMap.STEPS:
				var landing := stake + step
				if not _node_of.has(landing) or _slot_of(landing) != "":
					continue
				var gates: Array[int] = []
				var stop := ChapterMap.NO_CELL
				for k: int in range(2, LEASH_REACH + 1):
					var cell := stake + step * k
					var character := map.tile(cell)
					if map.block_at(cell) == ChapterMap.Block.TIMED_GATE and _node_of.has(cell):
						stop = cell + step
						if not gates.has(_node_of[cell]):
							gates.append(_node_of[cell])
						continue
					if character == HOLE:
						continue
					if not _node_of.has(cell) or _slot_of(cell) != "":
						break
					var list: Array = pulls.get(cell, [])
					var crossed := gates.duplicate()
					crossed.sort()
					list.append([landing, leash, crossed])
					if (
						not gates.is_empty()
						and stop != cell
						and _node_of.has(stop)
						and _slot_of(stop) == ""
					):
						list.append([stop, leash, []])
					pulls[cell] = list
	return pulls


## Voos planados, pela casa de chão de onde saem: em linha reta, por até
## GLIDE_GAP casas de abismo ou buraco, com pelo menos um abismo, até a casa
## de chão livre do outro lado, no mesmo nível. Exigem a coleira de fusão, as
## orelhas e a ventarola.
func _glides() -> Dictionary:
	var glides := {}
	var need := Item.bit(Item.Id.FUSION) | Item.bit(Item.Id.EARS) | Item.bit(Item.Id.FAN)
	for y: int in map.height:
		for x: int in map.width:
			var cell := Vector2i(x, y)
			if not _is_floor(cell):
				continue
			for step: Vector2i in ChapterMap.STEPS:
				var next := cell + step
				var pits := 0
				var abyss := false
				while _is_pit(next) and pits <= GLIDE_GAP:
					abyss = abyss or map.tile(next) == ABYSS
					pits += 1
					next += step
				if not abyss or pits > GLIDE_GAP or not _is_floor(next):
					continue
				if map.height_level(next) != map.height_level(cell):
					continue
				var list: Array = glides.get(cell, [])
				list.append([next, need])
				glides[cell] = list
	return glides


func _is_floor(cell: Vector2i) -> bool:
	return map.tile(cell) in [".", ":", "^"]


func _is_pit(cell: Vector2i) -> bool:
	var character := map.tile(cell)
	return character == HOLE or character == ABYSS


## Casas de buraco na faixa de vento de um ventilador, com a geometria de
## mechanics/wind.gd: até WIND_REACH casas na direção do vento, na fileira do
## ventilador e na de baixo para o vento de lado, e só na coluna dele para o
## vento de cima ou de baixo.
func _find_windy_holes() -> void:
	var directions := {
		"right": Vector2i.RIGHT, "left": Vector2i.LEFT, "up": Vector2i.UP, "down": Vector2i.DOWN
	}
	for y: int in map.height:
		for x: int in map.width:
			var fan := Vector2i(x, y)
			var entry: Array = MapLegend.MECHANISMS.get(map.tile(fan), [])
			if entry.is_empty() or entry[0] != &"fan":
				continue
			var direction: Vector2i = directions[entry[1]]
			var rows: Array[int] = [0]
			if direction.y == 0:
				rows.append(1)
			for k: int in range(1, WIND_REACH + 1):
				for extra: int in rows:
					var cell := fan + direction * k + Vector2i(0, extra)
					if map.tile(cell) == HOLE:
						_windy[cell] = true


## Marca a região que começa em first: casas livres vizinhas com a mesma vaga.
func _flood(first: Vector2i, node: int) -> void:
	var slot := _slot_of(first)
	_node_of[first] = node
	var frontier: Array[Vector2i] = [first]
	while not frontier.is_empty():
		var cell: Vector2i = frontier.pop_back()
		for step: Vector2i in ChapterMap.STEPS:
			var next := cell + step
			if _node_of.has(next) or not _is_space(next) or _slot_of(next) != slot:
				continue
			_node_of[next] = node
			frontier.append(next)


## Região do interruptor de cada grade: um interruptor na mesma sala, numa
## região vizinha da grade. Sem ele, a grade nunca abre.
func _find_gate_sources() -> void:
	for slot: String in _gates:
		var cells: Array[Vector2i] = []
		for y: int in map.height:
			for x: int in map.width:
				if map.tile(Vector2i(x, y)) == slot:
					cells.append(Vector2i(x, y))
		if cells.is_empty():
			continue
		var room := _room_of_cell(cells[0])
		var neighbors := {}
		for cell: Vector2i in cells:
			for step: Vector2i in ChapterMap.STEPS:
				var next := cell + step
				if _node_of.has(next) and map.tile(next) != slot:
					neighbors[_node_of[next]] = true
		for y: int in map.height:
			for x: int in map.width:
				var switch := Vector2i(x, y)
				if map.tile(switch) != "=" or _room_of_cell(switch) != room:
					continue
				var node: int = _node_of.get(switch, NO_NODE)
				if neighbors.has(node):
					_gate_source[slot] = node
					break
			if _gate_source.has(slot):
				break


## Regiões das placas da sala de cada grade verde de tempo.
func _find_plate_sources() -> void:
	for node: int in _node_slot.size():
		var slot := _node_slot[node]
		if slot == "" or map.block_type(slot) != ChapterMap.Block.TIMED_GATE:
			continue
		var room := _room_of_cell(_node_cell[node])
		var plates: Array[int] = []
		var throws: Array[int] = []
		for y: int in map.height:
			for x: int in map.width:
				var cell := Vector2i(x, y)
				if map.tile(cell) == PLATE and _room_of_cell(cell) == room and _node_of.has(cell):
					plates.append(_node_of[cell])
					throws.append_array(_bone_sources(cell))
		_plate_sources[node] = plates
		_plate_throws[node] = throws


## Regiões de onde o osso alcança a placa, como em tools/check_chapter.py: as
## casas de chão da mesma sala na linha ou na coluna dela, a até BONE_REACH
## casas, com buraco, abismo ou chão no meio. Parede, bloqueio e os objetos
## em que o osso bate (BONE_STOPS) cortam a linha.
func _bone_sources(plate: Vector2i) -> Array[int]:
	var sources: Array[int] = []
	var room := _room_of_cell(plate)
	for step: Vector2i in ChapterMap.STEPS:
		for k: int in range(1, BONE_REACH + 1):
			var cell := plate + step * k
			if not _node_of.has(cell) or _room_of_cell(cell) != room:
				break
			if BONE_STOPS.contains(map.tile(cell)):
				break
			var slot := _slot_of(cell)
			if slot == HOLE or slot == WINDY or slot == ABYSS:
				continue
			if slot != "":
				break
			if not sources.has(_node_of[cell]):
				sources.append(_node_of[cell])
	return sources


## A guia é exigida pela grade cujo bloco pesado não se empurra até o
## interruptor, encostado numa parede ou num buraco, mas chega puxado.
func _find_gate_needs() -> void:
	for slot: String in _gates:
		if not _gate_source.has(slot):
			continue
		var gate := _first_cell(slot)
		var room := _room_of_cell(gate)
		var pushed := false
		var pulled := false
		for y: int in map.height:
			for x: int in map.width:
				var switch := Vector2i(x, y)
				if map.tile(switch) != "=" or _node_of.get(switch, NO_NODE) != _gate_source[slot]:
					continue
				for by: int in map.height:
					for bx: int in map.width:
						var block := Vector2i(bx, by)
						if map.tile(block) != "0" or _room_of_cell(block) != room:
							continue
						var way := _block_reaches(block, switch)
						pushed = pushed or way == "push"
						pulled = pulled or way == "pull"
		if pulled and not pushed:
			_gate_need[slot] = Item.bit(Item.Id.LEASH)


## Primeira casa de uma vaga, em ordem de leitura.
func _first_cell(slot: String) -> Vector2i:
	for y: int in map.height:
		for x: int in map.width:
			if map.tile(Vector2i(x, y)) == slot:
				return Vector2i(x, y)
	return Vector2i(-1, -1)


## Como o bloco chega ao interruptor em linha reta, como em
## tools/check_chapter.py: "push" com chão atrás dele, "pull" sem, e "" se
## não chega.
func _block_reaches(block: Vector2i, switch: Vector2i) -> String:
	var delta := switch - block
	if (delta.x == 0) == (delta.y == 0):
		return ""
	var step := delta.sign()
	var cell := block + step
	while cell != switch:
		if not ".:^".contains(map.tile(cell)):
			return ""
		cell += step
	return "push" if ".:^".contains(map.tile(block - step)) else "pull"
