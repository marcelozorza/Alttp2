class_name DungeonState
## Estado de uma dungeon: letras dos baús abertos, vagas dos bloqueios
## removidos, caixotes inteiros, blocos travados, mecanismos resolvidos, salas
## limpas e visitadas, chaves pequenas e a chave grande.
##
## No modo randomizado, a dungeon fica como o jogador a deixou ao sair e
## voltar (Progress.dungeons): Marcelo saiu de uma dungeon para buscar a bomba
## em outra e, na volta, achou portas, inimigos e mapa zerados (2026-11-13).
##
## Em qualquer modo, a derrota também mantém a dungeon, e a partida salva dentro dela
## (progression/save_game.gd): itens, portas e baús ficam, e o chefe recomeça inteiro (pedidos
## de Marcelo em 2026-12-26). O recomeço do zero ficou guardado em starts_over, para um modo
## mais duro que ele quer fazer depois.
##
## Se o mapa ou o item de um baú aberto mudou desde então, numa partida salva por um jogo
## mais velho, a dungeon recomeça com o que ele tinha ao entrar.

## Ligado, a derrota e a partida salva recomeçam a dungeon do zero, ou a derrota, numa semente,
## volta ao último salvamento. Nada no jogo liga isto ainda.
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
## voltam ao começo, porque ele pode ter deixado baixada só a cerca do outro lado.
static func record(chapter: Chapter) -> Dictionary:
	var state := capture(chapter)
	state["mechanisms"]["crystals"] = {}
	state["number"] = chapter.data.number
	state["tools"] = chapter.player().tool_bits()
	state["max_health"] = chapter.player().max_health
	state["ticks"] = chapter.elapsed_ticks
	state["loot"] = {}
	for chest: Chest in chapter.chests():
		if chest.is_open:
			state["loot"][chest.location_id] = chest.item
	return state


## Se a cena que começa é a volta de uma derrota ou de uma partida salva nesta dungeon. A de
## outro mapa, ou com outro item num baú que já foi aberto, não vale: com os itens de lá e os
## baús daqui, um coração se pegaria duas vezes.
static func is_kept(chapter: Chapter) -> bool:
	if _kept.get("number") != chapter.data.number or _kept.get("map") != _map_mark(chapter):
		return false
	return _kept["loot"].keys().all(
		func(letter: String) -> bool: return _kept["loot"][letter] == chapter.loot_at(letter)
	)


## Põe a dungeon como foi guardada, com a vida cheia. Só vale uma vez.
static func bring_back(chapter: Chapter) -> void:
	apply(chapter, _kept)
	chapter.player().restore(_kept["tools"], _kept["max_health"])
	chapter.elapsed_ticks = _kept["ticks"]
	forget()


## Esquece a dungeon guardada.
static func forget() -> void:
	_kept = {}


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


## Põe a dungeon como estava no estado guardado. Vazio, não muda nada.
static func apply(chapter: Chapter, state: Dictionary) -> void:
	if state.get("map") != _map_mark(chapter):
		return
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
	chapter.rooms.cleared.merge(state["cleared"])
	chapter.rooms.visited.merge(state["visited"])
	var player := chapter.player()
	player.keys = state["keys"]
	if state["boss_key"]:
		player.restore(player.tool_bits() | Item.bit(Item.Id.BOSS_KEY), player.max_health)


## O mapa da dungeon, resumido.
static func _map_mark(chapter: Chapter) -> String:
	return "\n".join(chapter.data.rows).md5_text()
