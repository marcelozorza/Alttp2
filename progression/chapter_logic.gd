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
## barreiras do guizo) passam sem ferramenta, como no conferidor. A porta do guizo roxo e a do
## cata-vento abrem de vez quando todos os guizos roxos ou cata-ventos da sala já puderam ser
## ligados, cada um da linha de onde o frisbee ou o sopro o alcança (2026-12-24). A porta das
## tochas, quando a chama já alcança uma delas: o que as outras pedem está em SLOT_TOOLS.
##
## Com o frisbee, a placa da grade verde também é alcançada de longe
## (2026-12-05): de uma casa de chão alcançada na linha ou na coluna dela, a
## até BONE_REACH casas, por cima de buraco, abismo e chão. Ferramentas que
## uma vaga exige além da regra do tipo dela vêm dos dados (SLOT_TOOLS), como
## as tochas que só o puxão da guia deixa acender a tempo.
##
## Com um guizo só para a dungeon inteira (ONE_CRYSTAL nos dados, 2026-12-24), a
## barreira de uma sala depende do golpe dado em outra, e cada região vale por duas, uma
## por estado do guizo. De onde se acerta um guizo se troca de estado: da casa ao lado
## com a espada e de longe com o frisbee, que passa por cima das tochas, ou com a chama.
##
## O buraco com gradil ("‡", 2026-12-26) é parede para tudo, até para a chama, menos para o
## frisbee, que sobe por cima dele.
##
## O abismo ("`", 2026-12-04) forma regiões próprias, em que não se entra.
## Uma linha reta de casas de abismo, com buraco comum misturado, de até
## GLIDE_GAP casas entre duas casas de chão do mesmo nível passa com o voo
## planado da coleira de fusão (coleira, orelhas e ventarola), nas duas
## direções. A muralha de ferro passa com a bazuca (coleira, bomba e chama) e
## o gelo eterno com o lança-chamas (coleira, ventarola e chama). Uma
## passagem que exige várias ferramentas exige todas.
##
## A escadaria ("≡", 2026-12-24) é chão, e liga os dois níveis de uma face de degrau
## sem ferramenta. A escada entre andares ("①" a "⑨") leva da casa ao pé de uma ponta
## à casa ao pé da outra. O buraco que leva ao andar de baixo ("▽") forma regiões
## próprias em que sempre se entra: de cada casa dele se cai na do andar de baixo, sem
## volta, e só com as orelhas se sai dele voando.
##
## Numa visita à dungeon, cada chave pequena pode ser gasta em qualquer porta
## alcançada, e a ordem importa. A lógica percorre todas as ordens: um estado
## é o conjunto de portas abertas, e os estados sem saída, em que não sobra
## porta alcançada para gastar chave, são os fins possíveis da visita. Um baú
## é garantido com um conjunto de ferramentas quando é alcançado em todos
## esses fins, qualquer que seja a ordem. Como a dungeon fica como o jogador a
## deixou (world/chapter/dungeon_state.gd), porta aberta e chave gasta não
## voltam atrás, e o gerador só põe ferramenta em baú garantido.

const NO_NODE := -1
## Casas de abismo e buraco que o voo planado atravessa, no máximo.
const GLIDE_GAP := 11
## Vaga das casas de buraco no vento, que nada atravessa.
const WINDY := ",~"
## Alcance da guia retrátil e do vento do ventilador, em casas.
const LEASH_REACH := 7
const WIND_REACH := 7
## Alcance do frisbee, em casas (items/boomerang.gd, 192 px).
const BONE_REACH := 6
## Alcance da bola de fogo, em casas (240 px), que para na tocha.
const FLAME_REACH := 7
## Objetos de pé em que o frisbee bate e volta, antes de chegar à placa.
const BONE_STOPS := "!◎⇒⇐⇑⇓✱"
const CRYSTAL := "!"
## Portas que abrem de vez com os objetos da sala ligados: o caractere do objeto, as
## ferramentas que servem para ligá-lo e o alcance delas, em casas.
const TRIGGERS := {
	ChapterMap.Block.EYE_DOOR: ["◎", [Item.Id.BOOMERANG], BONE_REACH],
	ChapterMap.Block.PINWHEEL_DOOR: ["✱", [Item.Id.FAN], 4],
	ChapterMap.Block.TORCH_DOOR:
	[MapLegend.TORCH, [Item.Id.FIRE, Item.Id.STRONG_FIRE], FLAME_REACH],
}
## As cercas que um guizo troca.
const FENCES := [ChapterMap.Block.BARRIER, ChapterMap.Block.BARRIER_ALT]
## Placa de pressão da grade verde de tempo.
const PLATE := ";"
## Portas de mecanismo que a sala resolve sozinha, sem ferramenta.
const FREE_BLOCKS := [
	ChapterMap.Block.SHUTTER, ChapterMap.Block.BARRIER, ChapterMap.Block.BARRIER_ALT
]


## Uma visita à dungeon num certo ponto: as regiões alcançadas, as passagens recusadas
## até ali, o que já foi ganho e as portas trancadas já abertas. Ela só cresce, e por isso
## quem abre mais uma porta continua de onde estava, sem começar de novo.
class Visit:
	var reached := {}
	var refused := []
	var tools := 0
	var keys := 0
	var collected := {}
	## Os baús na ordem em que se tornam alcançáveis, em esferas.
	var order := []
	var opened := {}

	## A mesma visita depois de gastar uma chave nesta porta.
	func through(door: String) -> Visit:
		var next := Visit.new()
		next.reached = reached.duplicate()
		next.refused = refused.duplicate()
		next.tools = tools
		next.keys = keys
		next.collected = collected.duplicate()
		next.order = order.duplicate()
		next.opened = opened.duplicate()
		next.opened[door] = true
		return next


var map: ChapterMap
## Ferramentas que o chefe exige, como bits de Item.
var goal_tools := 0

var _rooms: ChapterRooms
## Região de cada casa livre.
var _node_of := {}
## Vaga de bloqueio de cada região, ou "" para chão livre.
var _node_slot: Array[String] = []
## Passagens que saem de cada região: [de, para, ferramentas exigidas como bits,
## regiões das grades verdes que o puxão da guia atravessa].
var _edges_from: Array[Array] = []
## Primeira casa de cada região, em ordem de leitura.
var _node_cell: Array[Vector2i] = []
## Regiões das placas da sala de cada grade verde, pela região da grade.
var _plate_sources := {}
## Regiões de onde o frisbee alcança uma placa da sala de cada grade verde.
var _plate_throws := {}
## Regiões de onde se liga cada guizo roxo ou cata-vento da sala, pela região da porta. As tochas
## contam como uma só.
var _trigger_sources := {}
## Regiões da casa ao lado de cada guizo da sala, de onde a espada o toca.
var _struck_sources := {}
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
## Os caracteres em que ninguém fica: parede, fora do mapa, baú, face de degrau, a estaca da
## guia retrátil e o que fica de pé no chão, como a pira e o guizo.
var _solid := {"#": true, " ": true, MapLegend.STAKE: true, MapLegend.BONE_CRATE: true}
## Onde se cai por um buraco que leva ao andar de baixo (DROPS, nos dados).
var _drops := {}
## Quantas regiões o mapa tem. Com um guizo para a dungeon inteira, a região n é
## _count + n com a barreira azul fechada, como no começo, e 2 * _count + n com a
## laranja fechada. O número n sozinho só marca que alguma das duas foi alcançada, para
## quem não depende do guizo: os baús, o chefe, os interruptores e as placas.
var _count := 0
var _start_node := NO_NODE
var _goal_node := NO_NODE


func _init(data: ChapterData) -> void:
	map = ChapterMap.new(data.rows, data.blocks)
	_rooms = ChapterRooms.new(data.rooms)
	goal_tools = Item.bits(data.goal_tools)
	_drops = data.drops
	for slot: String in data.slot_tools:
		_slot_need[slot] = Item.bits(data.slot_tools[slot])
	for character: String in (
		ChapterMap.LOCATIONS + MapLegend.STAIRWELLS + BONE_STOPS + MapLegend.TORCH
	):
		_solid[character] = true
	var slots: Array = data.blocks.keys()
	slots.sort()
	for slot: String in slots:
		match data.blocks[slot]:
			ChapterMap.Block.LOCKED:
				_locked.append(slot)
			ChapterMap.Block.GATE:
				_gates.append(slot)
			ChapterMap.Block.LEDGE, ChapterMap.Block.TALL_LEDGE:
				_solid[slot] = true
	_build_graph()
	_count = _node_slot.size()
	_start_node = _node_of.get(map.find("@"), NO_NODE)
	if data.one_crystal:
		_split_by_crystal()
		_start_node += _count
	_goal_node = _node_of.get(map.find(data.goal), NO_NODE)


## Baús alcançados em todos os fins possíveis de uma visita com as
## ferramentas dadas, em ordem alfabética.
func guaranteed(items: Dictionary, tools: int) -> Array[String]:
	var ends := _dead_ends(items, tools)
	var result: Array[String] = []
	for location: String in _locations:
		if ends.all(func(end: Visit) -> bool: return end.collected.has(location)):
			result.append(location)
	return result


## Vencível com as ferramentas dadas em qualquer ordem de abrir portas: todo
## fim de visita alcança o chefe com o que ele exige.
func is_beatable(items: Dictionary, tools: int) -> bool:
	for end: Visit in _dead_ends(items, tools):
		if not end.reached.has(_goal_node) or (end.tools & goal_tools) != goal_tools:
			return false
	return true


## Ordem em que os baús se tornam alcançáveis com todas as portas abertas, em
## esferas, para comparar com tools/check_chapter.py.
func spheres(items: Dictionary, tools: int) -> Array:
	var visit := _begin(tools)
	for slot: String in _locked:
		visit.opened[slot] = true
	_settle(visit, items)
	return visit.order


## Fins possíveis de uma visita: os estados sem porta alcançada para gastar
## chave, cada um com o que foi alcançado e ganho até ali.
func _dead_ends(items: Dictionary, tools: int) -> Array[Visit]:
	var ends: Array[Visit] = []
	var seen := {}
	var stack: Array[Visit] = [_begin(tools)]
	while not stack.is_empty():
		var visit: Visit = stack.pop_back()
		var key := _state_key(visit.opened)
		if seen.has(key):
			continue
		seen[key] = true
		_settle(visit, items)
		var doors := _doors_to_open(visit)
		if doors.is_empty():
			ends.append(visit)
		for door: String in doors:
			stack.append(visit.through(door))
	return ends


## O começo de uma visita, com as ferramentas de quem chega.
func _begin(tools: int) -> Visit:
	var visit := Visit.new()
	visit.tools = tools
	_reach(visit, _start_node)
	visit.refused = _edges_from[_start_node].duplicate()
	return visit


## Abre tudo o que alcança com as portas já abertas, ganha os itens e repete até não
## haver novidade.
func _settle(visit: Visit, items: Dictionary) -> void:
	while true:
		_spread(visit)
		var fresh: Array[String] = []
		for location: String in _locations:
			var known := visit.collected.has(location)
			if not known and _touches(visit.reached, _location_nodes[location]):
				fresh.append(location)
		if fresh.is_empty():
			return
		visit.order.append(fresh)
		for location: String in fresh:
			visit.collected[location] = true
			var item: int = items.get(location, Item.Id.NONE)
			if item == Item.Id.KEY:
				visit.keys += 1
			elif item in Item.PERMANENT:
				visit.tools = Item.collect(visit.tools, item)


## Passa por tudo o que está aberto. Uma passagem recusada fica guardada e é tentada de
## novo quando o alcance cresce, porque a grade e a grade verde dependem do que já foi
## alcançado (o interruptor e a placa), como em tools/check_chapter.py.
func _spread(visit: Visit) -> void:
	var grew := true
	while grew:
		grew = false
		var pending := visit.refused
		visit.refused = []
		while not pending.is_empty():
			var edge: Array = pending.pop_back()
			if visit.reached.has(edge[1]):
				continue
			if _can_pass(edge, visit):
				grew = true
				_reach(visit, edge[1])
				pending.append_array(_edges_from[edge[1]])
			else:
				visit.refused.append(edge)


func _reach(visit: Visit, node: int) -> void:
	visit.reached[node] = true
	visit.reached[node % _count] = true


## Portas trancadas em que dá para gastar uma chave agora: ainda fechadas e vizinhas de
## uma região alcançada. Sem chave sobrando, nenhuma.
func _doors_to_open(visit: Visit) -> Array[String]:
	var doors: Array[String] = []
	if visit.keys <= visit.opened.size():
		return doors
	for edge: Array in visit.refused:
		var slot := _node_slot[edge[1]]
		var closed := slot in _locked and not visit.opened.has(slot)
		if closed and (visit.tools & edge[2]) == edge[2] and slot not in doors:
			doors.append(slot)
	return doors


func _can_pass(edge: Array, visit: Visit) -> bool:
	if (visit.tools & edge[2]) != edge[2]:
		return false
	for gate: int in edge[3]:
		if not _plate_reached(gate, visit):
			return false
	return _can_enter(edge[1], visit)


## Verdadeiro se a região de alguma placa da sala da grade verde já foi
## alcançada, ou, com o frisbee, a região de onde ele alcança a placa.
func _plate_reached(gate: int, visit: Visit) -> bool:
	var door := gate % _count
	if _touches(visit.reached, _plate_sources.get(door, [])):
		return true
	var bone := Item.has(visit.tools, Item.Id.BOOMERANG)
	return bone and _touches(visit.reached, _plate_throws.get(door, []))


## Se o que abre a porta já pôde ser ligado.
func _triggers_reached(door: int, visit: Visit) -> bool:
	var tools := Item.bits(TRIGGERS[map.block_type(_node_slot[door])][1])
	var touched := func(sources: Array) -> bool: return _touches(visit.reached, sources)
	if _struck_sources.has(door % _count) and _struck_sources[door % _count].all(touched):
		return true
	return (visit.tools & tools) != 0 and _trigger_sources[door % _count].all(touched)


## Se uma região deixa entrar: o chão sempre, e um bloqueio, com o que ele pede.
func _can_enter(node: int, visit: Visit) -> bool:
	var slot := _node_slot[node]
	var tools := visit.tools
	if slot == "" or slot == MapLegend.DROP:
		return true
	if slot == MapLegend.HOLE:
		return Item.has(tools, Item.Id.EARS)
	if slot == MapLegend.ABYSS or slot == WINDY:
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
			passes = visit.reached.has(_gate_source.get(slot, NO_NODE)) and (tools & need) == need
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
			passes = visit.opened.has(slot)
		ChapterMap.Block.BOSS_DOOR:
			passes = Item.has(tools, Item.Id.BOSS_KEY)
		ChapterMap.Block.EYE_DOOR, ChapterMap.Block.PINWHEEL_DOOR, ChapterMap.Block.TORCH_DOOR:
			passes = _triggers_reached(node, visit)
		ChapterMap.Block.FIRE_WALL:
			passes = Item.has(tools, Item.Id.FAN)
		# A grade verde de tempo abre com a placa da sala pisada.
		ChapterMap.Block.TIMED_GATE:
			passes = _plate_reached(node, visit)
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


## Casa onde dá para ficar: chão ou bloqueio que não seja face de degrau.
func _is_space(cell: Vector2i) -> bool:
	return not _solid.has(map.tile(cell)) and not map.railed.has(cell)


## Vaga da casa, ou "" para chão livre. O buraco conta como uma vaga própria,
## para as casas de buraco formarem regiões à parte.
func _slot_of(cell: Vector2i) -> String:
	var character := map.tile(cell)
	if character == MapLegend.HOLE:
		return WINDY if _windy.has(cell) else MapLegend.HOLE
	if ChapterMap.is_slot(character) or character in [MapLegend.ABYSS, MapLegend.DROP]:
		return character
	return ""


## Casa de chegada de um passo e as ferramentas que ele exige, ou vazio se o
## passo não leva a lugar nenhum. O terceiro valor são as grades verdes no caminho, que só
## o puxão da guia tem. A face de degrau se atravessa de uma vez até
## a casa do outro lado: para cima só com a mola, ou com a mola forte no degrau
## duplo, e para baixo sempre.
func _step_target(cell: Vector2i, step: Vector2i) -> Array:
	var next := cell + step
	if not map.is_ledge(next):
		return [next, 0, []] if _is_space(next) else []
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
	return [beyond, need, []]


## Junta as casas livres em regiões e liga as regiões pelas passagens.
func _build_graph() -> void:
	_find_windy_holes()
	_find_regions()
	_find_gate_sources()
	_find_plate_sources()
	_find_trigger_sources()
	_find_gate_needs()
	for cell: Vector2i in _node_of:
		var falling := map.tile(cell) == MapLegend.DROP
		for step: Vector2i in ChapterMap.STEPS:
			# Quase todo passo fica na própria região, e aí não há passagem.
			if _node_of.get(cell + step, NO_NODE) == _node_of[cell]:
				continue
			var target := _step_target(cell, step)
			if falling and target:
				# De cima do buraco só se sai voando.
				target[1] |= Item.bit(Item.Id.EARS)
			_link(cell, target)
	for leaps: Dictionary in [_leash_pulls(), _glides(), _stairs(), _falls()]:
		for cell: Vector2i in leaps:
			for target: Array in leaps[cell]:
				_link(cell, target)
	for location: String in ChapterMap.LOCATIONS:
		var chest := map.find(location)
		if chest == ChapterMap.NO_CELL:
			continue
		_locations.append(location)
		var nodes: Array[int] = []
		for step: Vector2i in ChapterMap.STEPS:
			if _node_of.has(chest + step):
				nodes.append(_node_of[chest + step])
		_location_nodes[location] = nodes


## Reparte as regiões e as passagens pelos dois estados do guizo, como em
## tools/check_chapter.py.
func _split_by_crystal() -> void:
	var closed := [ChapterMap.Block.BARRIER, ChapterMap.Block.BARRIER_ALT]
	var edges := _edges_from
	var kinds: Array = _node_slot.map(func(slot: String) -> int: return map.block_type(slot))
	_node_slot = _node_slot + _node_slot + _node_slot
	_edges_from = []
	for node: int in _count:
		_edges_from.append([])
	for state: int in 2:
		var base := _count * (1 + state)
		for node: int in _count:
			var ways := []
			for edge: Array in edges[node]:
				if kinds[edge[1]] != closed[state]:
					ways.append([base + node, base + edge[1], edge[2], edge[3]])
			_edges_from.append(ways)
	for hit: Array in _crystal_hits():
		for state: int in 2:
			var from := _count * (1 + state) + int(hit[0])
			_edges_from[from].append([from, _count * (2 - state) + int(hit[0]), hit[1], []])


## Regiões de onde se acerta um guizo, com a ferramenta que o golpe exige.
func _crystal_hits() -> Array:
	var hits := []
	for crystal: Vector2i in map.find_all(CRYSTAL):
		for step: Vector2i in ChapterMap.STEPS:
			var is_shielded := false
			for k: int in range(1, maxi(BONE_REACH, FLAME_REACH) + 1):
				var cell := crystal + step * k
				if not _in_line(cell, _rooms.of_cell(crystal)):
					break
				var torch := map.tile(cell) == MapLegend.TORCH
				is_shielded = is_shielded or torch or map.railed.has(cell)
				if torch or _slot_of(cell) != "":
					continue
				if k == 1:
					hits.append([_node_of[cell], 0])
				if k <= BONE_REACH:
					hits.append([_node_of[cell], Item.bit(Item.Id.BOOMERANG)])
				if k <= FLAME_REACH and not is_shielded:
					hits.append([_node_of[cell], Item.bit(Item.Id.FIRE)])
	return hits


## Se o frisbee segue pela casa, na sala em que foi lançado: a parede, os bloqueios e os
## objetos em que ele bate (BONE_STOPS) cortam a linha.
func _in_line(cell: Vector2i, room: Rect2i) -> bool:
	if _rooms.of_cell(cell) != room:
		return false
	if not _node_of.has(cell):
		return map.railed.has(cell) or map.tile(cell) == MapLegend.TORCH
	return _slot_of(cell) in ["", MapLegend.HOLE, WINDY, MapLegend.ABYSS, MapLegend.DROP]


## Liga a região de uma casa à de onde se chega dela, se ainda não estiver ligada assim.
func _link(cell: Vector2i, target: Array) -> void:
	if target.is_empty() or _node_of[target[0]] == _node_of[cell]:
		return
	var edge := [_node_of[cell], _node_of[target[0]], target[1], target[2]]
	if edge not in _edges_from[edge[0]]:
		_edges_from[edge[0]].append(edge)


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
	for stake: Vector2i in map.find_all(MapLegend.STAKE):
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
				if map.railed.has(cell):
					break
				if character in [MapLegend.HOLE, MapLegend.DROP]:
					continue
				if not _node_of.has(cell) or _slot_of(cell) != "":
					break
				var list: Array = pulls.get_or_add(cell, [])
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
	return pulls


## Escadas entre andares, pela casa ao pé de cada ponta: levam à casa ao pé da outra.
func _stairs() -> Dictionary:
	var stairs := {}
	var landings := Stairwells.landings_in(map)
	for cell: Vector2i in landings:
		stairs[cell + Vector2i.DOWN] = [[landings[cell], 0, []]]
	return stairs


## Quedas para o andar de baixo, por casa de buraco que leva a ele.
func _falls() -> Dictionary:
	var falls := {}
	var landings := _rooms.drop_landings(map, _drops)
	for cell: Vector2i in landings:
		if _node_of.has(landings[cell]):
			falls[cell] = [[landings[cell], 0, []]]
	return falls


## Voos planados, pela casa de chão de onde saem: em linha reta, por até
## GLIDE_GAP casas de abismo ou buraco, com pelo menos um abismo, até a casa
## de chão livre do outro lado, no mesmo nível. Exigem a coleira de fusão, as
## orelhas e a ventarola.
func _glides() -> Dictionary:
	var glides := {}
	if map.find_all(MapLegend.ABYSS).is_empty():
		return glides
	var need := Item.bit(Item.Id.FUSION) | Item.bit(Item.Id.EARS) | Item.bit(Item.Id.FAN)
	for cell: Vector2i in map.cells:
		if not map.is_plain(cell):
			continue
		for step: Vector2i in ChapterMap.STEPS:
			var next := cell + step
			var pits := 0
			var abyss := false
			while map.is_pit(next) and not map.railed.has(next) and pits <= GLIDE_GAP:
				abyss = abyss or map.tile(next) == MapLegend.ABYSS
				pits += 1
				next += step
			if not abyss or pits > GLIDE_GAP or not map.is_plain(next):
				continue
			if map.height_level(next) != map.height_level(cell):
				continue
			glides.get_or_add(cell, []).append([next, need, []])
	return glides


## Casas de buraco na faixa de vento de um ventilador, com a geometria de
## mechanics/wind.gd: até WIND_REACH casas na direção do vento, na fileira do
## ventilador e na de baixo para o vento de lado, e só na coluna dele para o
## vento de cima ou de baixo.
func _find_windy_holes() -> void:
	var directions := {
		"right": Vector2i.RIGHT, "left": Vector2i.LEFT, "up": Vector2i.UP, "down": Vector2i.DOWN
	}
	for character: String in MapLegend.MECHANISMS:
		var entry: Array = MapLegend.MECHANISMS[character]
		if entry[0] != &"fan":
			continue
		var direction: Vector2i = directions[entry[1]]
		var rows := [0, 1] if direction.y == 0 else [0]
		for fan: Vector2i in map.find_all(character):
			for k: int in range(1, WIND_REACH + 1):
				for extra: int in rows:
					var cell := fan + direction * k + Vector2i(0, extra)
					if map.tile(cell) == MapLegend.HOLE:
						_windy[cell] = true


## Reparte em regiões as casas onde dá para ficar: vizinhas com a mesma vaga.
func _find_regions() -> void:
	var slots := {}
	for cell: Vector2i in map.cells:
		if _is_space(cell):
			slots[cell] = _slot_of(cell)
	for first: Vector2i in slots:
		if _node_of.has(first):
			continue
		var node := _node_slot.size()
		_node_slot.append(slots[first])
		_node_cell.append(first)
		_edges_from.append([])
		_node_of[first] = node
		var frontier: Array[Vector2i] = [first]
		while not frontier.is_empty():
			var cell: Vector2i = frontier.pop_back()
			for step: Vector2i in ChapterMap.STEPS:
				var next := cell + step
				if slots.get(next, "#") == slots[first] and not _node_of.has(next):
					_node_of[next] = node
					frontier.append(next)


## Região do interruptor de cada grade: um interruptor na mesma sala, numa
## região vizinha da grade. Sem ele, a grade nunca abre.
func _find_gate_sources() -> void:
	for slot: String in _gates:
		var cells := map.find_all(slot)
		if cells.is_empty():
			continue
		var room := _rooms.of_cell(cells[0])
		var neighbors := {}
		for cell: Vector2i in cells:
			for step: Vector2i in ChapterMap.STEPS:
				var next := cell + step
				if _node_of.has(next) and map.tile(next) != slot:
					neighbors[_node_of[next]] = true
		for switch: Vector2i in map.find_all("="):
			var node: int = _node_of.get(switch, NO_NODE)
			if _rooms.of_cell(switch) == room and neighbors.has(node):
				_gate_source[slot] = node
				break


## Regiões das placas da sala de cada grade verde de tempo.
func _find_plate_sources() -> void:
	for node: int in _node_slot.size():
		var slot := _node_slot[node]
		if slot == "" or map.block_type(slot) != ChapterMap.Block.TIMED_GATE:
			continue
		var room := _rooms.of_cell(_node_cell[node])
		var plates: Array[int] = []
		var throws: Array[int] = []
		for cell: Vector2i in map.find_all(PLATE):
			if _rooms.of_cell(cell) == room and _node_of.has(cell):
				plates.append(_node_of[cell])
				throws.append_array(_line_sources(cell, BONE_REACH))
		_plate_sources[node] = plates
		_plate_throws[node] = throws


## Regiões de onde se liga cada guizo roxo ou cata-vento da sala de cada porta deles, e de onde se
## acende alguma tocha. O guizo também se liga com a espada, da casa ao lado.
func _find_trigger_sources() -> void:
	for node: int in _node_slot.size():
		var kind := map.block_type(_node_slot[node])
		if not TRIGGERS.has(kind):
			continue
		var is_flame := kind == ChapterMap.Block.TORCH_DOOR
		var room := _rooms.of_cell(_node_cell[node])
		var all := []
		var struck := []
		for cell: Vector2i in map.find_all(TRIGGERS[kind][0]):
			if _rooms.of_cell(cell) == room:
				all.append(_line_sources(cell, TRIGGERS[kind][2], is_flame))
				struck.append(_line_sources(cell, 1))
		if kind == ChapterMap.Block.EYE_DOOR:
			_struck_sources[node] = struck
		if is_flame:
			var any := []
			for sources: Array in all:
				any.append_array(sources)
			all = [any]
		_trigger_sources[node] = all


## Regiões de onde o frisbee ou o sopro alcança uma casa, como em tools/check_chapter.py:
## as casas de chão da mesma sala na linha ou na coluna dela, a até reach casas, com
## buraco, abismo ou chão no meio. Parede, bloqueio e os objetos em que o frisbee bate
## (BONE_STOPS) cortam a linha. A parede de fogo não, porque o próprio sopro a apaga. A cerca
## azul ou laranja, só com past_fences: abaixada, ela deixa passar a chama.
func _line_sources(target: Vector2i, reach: int, past_fences := false) -> Array[int]:
	var sources: Array[int] = []
	var room := _rooms.of_cell(target)
	for step: Vector2i in ChapterMap.STEPS:
		for k: int in range(1, reach + 1):
			var cell := target + step * k
			var block := map.block_at(cell)
			if block == ChapterMap.Block.FIRE_WALL or past_fences and block in FENCES:
				continue
			if not _in_line(cell, room):
				break
			var node: int = _node_of.get(cell, NO_NODE)
			if node != NO_NODE and _slot_of(cell) == "" and not sources.has(node):
				sources.append(node)
	return sources


## A guia é exigida pela grade cujo bloco pesado não se empurra até o
## interruptor, encostado numa parede ou num buraco, mas chega puxado.
func _find_gate_needs() -> void:
	for slot: String in _gates:
		if not _gate_source.has(slot):
			continue
		var gate := map.find(slot)
		var room := _rooms.of_cell(gate)
		var pushed := false
		var pulled := false
		for switch: Vector2i in map.find_all("="):
			if _node_of.get(switch, NO_NODE) != _gate_source[slot]:
				continue
			for block: Vector2i in map.find_all("0"):
				if _rooms.of_cell(block) != room:
					continue
				var way := _block_reaches(block, switch)
				pushed = pushed or way == "push"
				pulled = pulled or way == "pull"
		if pulled and not pushed:
			_gate_need[slot] = Item.bit(Item.Id.LEASH)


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
		if not map.is_plain(cell):
			return ""
		cell += step
	return "push" if map.is_plain(block - step) else "pull"
