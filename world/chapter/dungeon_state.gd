class_name DungeonState
## Estado de uma dungeon: letras dos baús abertos, vagas dos bloqueios
## removidos, caixotes inteiros, blocos travados, mecanismos resolvidos, salas
## limpas e visitadas, chaves pequenas e a chave grande.
##
## A dungeon fica como o jogador a deixou, por qualquer caminho: ao sair e voltar
## (Progress.dungeons), na derrota e na partida salva dentro dela (progression/save_game.gd).
## Itens, portas e baús ficam, e o chefe recomeça inteiro. A já vencida também fica, sem o
## chefe, para ele voltar atrás dos baús que faltam. No modo randomizado é assim desde
## 2026-11-13, quando Marcelo saiu de uma dungeon para buscar a bomba em outra e achou tudo
## zerado na volta. No normal, desde 2026-12-26, também a pedido dele. O recomeço do zero ficou
## guardado em starts_over, para um modo mais duro que ele quer fazer depois.
##
## Se o mapa ou o item de um baú aberto mudou desde então, numa partida salva por um jogo
## mais velho, a dungeon recomeça da porta, e ele fica com as ferramentas e os corações dela. A
## vencida, nesse caso, recomeça com todo portão aberto (open_ways).

## Ligado, a derrota e a partida salva recomeçam a dungeon do zero, e sair dela no modo normal
## também. Numa semente, a derrota volta ao último salvamento. Nada no jogo liga isto ainda.
static var starts_over := false

## A dungeon da derrota ou da partida salva, à espera de a cena começar.
static var _kept := {}


## Guarda a dungeon da derrota.
static func keep(chapter: Chapter) -> void:
	_kept = record(chapter)


## Guarda a dungeon de uma partida salva, para a cena que vai abrir. Vazia, ela começa como
## sempre.
static func await_scene(recorded: Dictionary) -> void:
	_kept = recorded.duplicate(true)


## A dungeon com o que o personagem achou nela, para ele voltar à porta. As cercas de guizo
## voltam ao começo, porque ele pode ter deixado baixada só a cerca do outro lado: quem sai
## pela pausa não refaz o caminho.
static func record(chapter: Chapter) -> Dictionary:
	var state := capture(chapter)
	state["mechanisms"]["crystals"] = {}
	state["tools"] = chapter.player().tool_bits()
	state["max_health"] = chapter.player().max_health
	state["ticks"] = chapter.elapsed_ticks
	state["loot"] = {}
	for chest: Chest in chapter.chests():
		if chest.is_open:
			state["loot"][chest.location_id] = chest.item
	return state


## Como estava a dungeon da cena que começa: a da derrota ou da partida salva, que só vale uma
## vez, ou a de quando ele saiu dela. Vazio, ela começa do zero.
static func take(chapter: Chapter) -> Dictionary:
	var found: Array[Dictionary] = [_kept]
	if chapter.keeps_dungeon():
		found.append(Progress.dungeon_state(chapter.data.number))
	_kept = {}
	for state: Dictionary in found:
		if _fits(chapter, state):
			return state
	return {}


## A de outro mapa, ou com outro item num baú que já foi aberto, não vale: com os itens de lá
## e os baús daqui, um coração se pegaria duas vezes. Os dados da dungeon dizem os mapas de
## antes que ainda valem (SAME_MAPS). Uma semente guardada por um jogo mais velho não diz os
## itens, que nela nunca mudam.
static func _fits(chapter: Chapter, state: Dictionary) -> bool:
	var mark: String = state.get("map", "")
	if mark != _map_mark(chapter) and mark not in chapter.data.same_maps:
		return false
	var loot: Dictionary = state.get("loot", {})
	return loot.keys().all(
		func(letter: String) -> bool: return loot[letter] == chapter.loot_at(letter)
	)


## Como a dungeon está agora.
static func capture(chapter: Chapter) -> Dictionary:
	var chests := ""
	for chest: Chest in chapter.chests():
		if chest.is_open:
			chests += chest.location_id
	var slots := ""
	for slot: String in chapter.obstacle_slots():
		if not chapter.obstacle_at(slot) is SwitchDoor and chapter.block_cleared(slot):
			slots += slot
	var crates: Array[Vector2i] = []
	for crate: BoneCrate in chapter.crates():
		crates.append(crate.cell())
	var player := chapter.player()
	return {
		"map": _map_mark(chapter),
		"chests": chests,
		"crates": crates,
		"slots": slots,
		"blocks": chapter.gates.locked_blocks(),
		"mechanisms": chapter.mechanisms.solved(),
		"cleared": chapter.rooms.cleared.duplicate(),
		"visited": chapter.rooms.visited.duplicate(),
		"keys": player.keys,
		"boss_key": player.has_tool(Item.Id.BOSS_KEY),
	}


## Põe a dungeon como estava no estado guardado, já com o personagem na porta.
static func apply(chapter: Chapter, state: Dictionary) -> void:
	chapter.elapsed_ticks = state.get("ticks", 0)
	var chests: String = state["chests"]
	for chest: Chest in chapter.chests():
		if chests.contains(chest.location_id):
			chest.open_silently()
	for slot: String in state["slots"] as String:
		var obstacle := chapter.obstacle_at(slot)
		if obstacle is LockedDoor:
			(obstacle as LockedDoor).open_silently()
		elif obstacle is Obstacle and not obstacle is SwitchDoor:
			(obstacle as Obstacle).clear_silently()
	for crate: BoneCrate in chapter.crates():
		if crate.cell() not in state["crates"]:
			chapter.remove_crate(crate)
	chapter.gates.lock_blocks(state["blocks"])
	chapter.mechanisms.restore(state["mechanisms"])
	chapter.rooms.cleared.merge(_rooms_now(chapter, state["cleared"]))
	chapter.rooms.dismiss_minibosses()
	chapter.rooms.visited.merge(_rooms_now(chapter, state["visited"]))
	var player := chapter.player()
	player.keys = state["keys"]
	if state["boss_key"]:
		player.restore(player.tool_bits() | Item.bit(Item.Id.BOSS_KEY), player.max_health)


## As salas guardadas, trocadas pelas que hoje estão no lugar delas: num mapa de antes que ainda
## vale (SAME_MAPS), uma sala pode ter crescido ou saído.
static func _rooms_now(chapter: Chapter, kept: Dictionary) -> Dictionary:
	var rooms := {}
	var standing := chapter.rooms.all_of(chapter.map)
	for old: Rect2i in kept:
		var room := chapter.rooms.of_cell(old.get_center())
		if room in standing:
			rooms[room] = kept[old]
	return rooms


## A dungeon vencida de que não se sabe como ficou, numa partida salva por um jogo mais velho:
## todo portão aberto e todo baú de chave vazio. Nada se ganha duas vezes, e o que falta fica ao
## alcance.
static func open_ways(chapter: Chapter) -> void:
	for slot: String in chapter.obstacle_slots():
		var door := chapter.obstacle_at(slot) as LockedDoor
		if door:
			door.open_silently()
	for chest: Chest in chapter.chests():
		if chest.item in [Item.Id.KEY, Item.Id.BOSS_KEY]:
			chest.open_silently()


## O mapa da dungeon, resumido.
static func _map_mark(chapter: Chapter) -> String:
	return "\n".join(chapter.data.rows).md5_text()
