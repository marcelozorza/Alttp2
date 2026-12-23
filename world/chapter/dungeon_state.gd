class_name DungeonState
## Estado de uma dungeon: letras dos baús abertos, vagas dos bloqueios
## removidos, blocos travados, mecanismos resolvidos, salas limpas e visitadas,
## chaves pequenas e a chave grande.
##
## No modo randomizado, a dungeon fica como o jogador a deixou ao sair e
## voltar (Progress.dungeons): Marcelo saiu de uma dungeon para buscar a bomba
## em outra e, na volta, achou portas, inimigos e mapa zerados (2026-11-13).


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
	var player := chapter.player()
	return {
		"chests": chests,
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
	if state.is_empty():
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
	chapter.gates.lock_blocks(state["blocks"])
	chapter.mechanisms.restore(state["mechanisms"])
	chapter.rooms.cleared.merge(state["cleared"])
	chapter.rooms.visited.merge(state["visited"])
	var player := chapter.player()
	player.keys = state["keys"]
	if state["boss_key"]:
		player.restore(player.tool_bits() | Item.bit(Item.Id.BOSS_KEY), player.max_health)
