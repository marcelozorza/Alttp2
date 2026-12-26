class_name DungeonState
## Estado de uma dungeon: letras dos baús abertos, vagas dos bloqueios
## removidos, caixotes inteiros, blocos travados, mecanismos resolvidos, salas
## limpas e visitadas, chaves pequenas e a chave grande.
##
## No modo randomizado, a dungeon fica como o jogador a deixou ao sair e
## voltar (Progress.dungeons): Marcelo saiu de uma dungeon para buscar a bomba
## em outra e, na volta, achou portas, inimigos e mapa zerados (2026-11-13).
##
## Em qualquer modo, a derrota também mantém a dungeon: itens, portas e baús ficam, e o
## chefe recomeça inteiro (pedidos de Marcelo em 2026-12-26). O recomeço do zero ficou
## guardado em starts_over, para um modo mais duro que ele quer fazer depois.
##
## Se o mapa mudou desde então, numa partida salva por um jogo mais velho, a
## dungeon recomeça.

## Ligado, a derrota recomeça a dungeon do zero ou, numa semente, volta ao último
## salvamento. Nada no jogo liga isto ainda.
static var starts_over := false

## A dungeon da derrota, à espera de a cena recomeçar.
static var _kept := {}


## Guarda a dungeon da derrota, com o que o personagem achou nela. As cercas de cristal
## voltam ao começo, porque ele renasce na entrada e pode ter deixado baixada só a cerca
## do outro lado.
static func keep(chapter: Chapter) -> void:
	_kept = capture(chapter)
	_kept["mechanisms"]["crystals"] = {}
	_kept["number"] = chapter.data.number
	_kept["tools"] = chapter.player().tool_bits()
	_kept["max_health"] = chapter.player().max_health
	_kept["ticks"] = chapter.elapsed_ticks


## Se a cena que começa é a volta de uma derrota que manteve a dungeon.
static func is_kept(chapter: Chapter) -> bool:
	return _kept.get("number") == chapter.data.number


## Põe a dungeon como estava na derrota, com a vida cheia. Só vale uma vez.
static func bring_back(chapter: Chapter) -> void:
	apply(chapter, _kept)
	chapter.player().restore(_kept["tools"], _kept["max_health"])
	chapter.elapsed_ticks = _kept["ticks"]
	forget()


## Esquece a dungeon da derrota.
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
