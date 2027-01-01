class_name Progress
## Progresso do jogo contínuo: os capítulos vencidos, as ferramentas e as
## melhorias, a vida máxima e os baús de coração e de ferramenta já abertos
## em cada capítulo. Vale durante a sessão, e vai para o arquivo quando o
## jogador salva (progression/save_game.gd).
##
## Um capítulo só conta quando o personagem toca a relíquia. Quem sai dele no
## meio o acha como deixou (dungeons): portas, bloqueios, baús, chaves na mão,
## salas limpas e mapa. As ferramentas, as melhorias e os corações que achou lá
## vão com ele, gravados na hora em que cada baú abre.
##
## O capítulo vencido também fica como estava, sem o chefe. Um baú de coração ou de
## ferramenta já aberto nunca volta fechado, nem quando o resto se perde, para a vida máxima
## não crescer duas vezes. A chave grande não vem de um capítulo para outro.
##
## Com "active" desligado, o capítulo é jogado avulso, a partir do treino, e
## nada é registrado.
##
## No modo randomizado (seed diferente de zero), o item de cada baú vem da
## distribuição da semente (progression/seed_deck.gd), todas as entradas do mundo
## abrem de início, porque o jogador entra e sai das dungeons conforme acha itens.
##
## O cronômetro do jogo inteiro (run_ticks) conta desde o Novo jogo, no mundo
## e nos capítulos, e para com a pausa.

const BASE_HEALTH := 6
## Sem entrada nem ponto de volta: o personagem aparece no início do mundo.
const NO_ENTRANCE := -1
## A casa do Giorgino, no lugar do número de uma dungeon.
const HOME := -2
const NO_SPOT := Vector2.INF

## Ligado durante o jogo contínuo. O treino joga um capítulo avulso.
static var active := false
## Capítulo de onde o personagem volta ao mundo, para aparecer na entrada
## dele, HOME quando sai de casa, ou NO_ENTRANCE.
static var return_entrance := NO_ENTRANCE
## Onde o personagem estava ao salvar, no mundo ou em casa, para continuar dali, ou NO_SPOT.
static var return_spot := NO_SPOT

## Número da partida, para salvar uma não apagar outra sem perguntar.
static var run := 0
## Bit n ligado quando o capítulo n foi vencido.
static var chapters_done := 0
## Bit n ligado quando a entrada n segue aberta mesmo sem a dungeon anterior vencida, porque
## esta foi zerada (forget_dungeon).
static var kept_open := 0
## Ferramentas e melhorias, nos bits de Item, sem a chave grande.
static var tools := 0
static var max_health := BASE_HEALTH
## Ticks de jogo desde o Novo jogo, para o cronômetro do jogo inteiro (pedido
## de Marcelo em 2026-11-07).
static var run_ticks := 0
## Número da seed do modo randomizado. Zero é o modo original.
@warning_ignore("shadowed_global_identifier") static var seed := 0
## Distribuição da seed: item de cada baú, por número de capítulo e letra.
static var seed_items := {}
## Item de cada baú já aberto, por número do capítulo e letra.
static var opened := {}
## Como cada dungeon ficou quando o personagem saiu dela, por número do capítulo
## (world/chapter/dungeon_state.gd). "Tudo fica como deixei", Marcelo pediu para as
## sementes em 2026-11-13, e para o jogo normal em 2026-12-26.
static var dungeons := {}


static func start_new() -> void:
	active = true
	return_entrance = NO_ENTRANCE
	return_spot = NO_SPOT
	run = int(Time.get_unix_time_from_system() * 1000.0)
	chapters_done = 0
	kept_open = 0
	tools = 0
	max_health = BASE_HEALTH
	run_ticks = 0
	opened = {}
	dungeons = {}
	seed = 0
	seed_items = {}
	Loadout.reset()
	SaveGame.forget()


## Jogo novo no modo randomizado, com a distribuição da semente da cartela
## (progression/seed_deck.gd).
static func start_seed(seed_value: int) -> void:
	start_new()
	seed = seed_value
	seed_items = SeedDeck.table(seed_value)


## No modo randomizado, a morte sem nada salvo perde tudo: a mesma seed
## recomeça do zero (decisão de Marcelo em 2026-11-07, jogando).
static func restart_seed() -> void:
	start_seed(seed)


## O que uma partida salva guarda daqui.
static func snapshot() -> Dictionary:
	return {
		"run": run,
		"chapters_done": chapters_done,
		"kept_open": kept_open,
		"tools": tools,
		"max_health": max_health,
		"run_ticks": run_ticks,
		"seed": seed,
		"seed_items": seed_items.duplicate(true),
		"opened": opened.duplicate(true),
		"dungeons": dungeons.duplicate(true),
	}


## Volta a uma partida salva. O que falta nela fica como num jogo novo.
static func restore(saved: Dictionary) -> void:
	start_new()
	var state := SaveGame.known_only(saved, snapshot())
	run = state["run"]
	chapters_done = state["chapters_done"]
	kept_open = state["kept_open"]
	tools = state["tools"] & Item.bits(Item.PERMANENT)
	max_health = maxi(state["max_health"], BASE_HEALTH)
	run_ticks = state["run_ticks"]
	seed = state["seed"]
	seed_items = state["seed_items"].duplicate(true)
	opened = state["opened"].duplicate(true)
	dungeons = state["dungeons"].duplicate(true)


static func is_done(chapter: int) -> bool:
	return (chapters_done & (1 << chapter)) != 0


## Todos os capítulos do mundo vencidos: a vitória. Conta pelos capítulos de
## ChapterData.SOURCES, então vencer o chefe de um capítulo que não é o último
## volta ao mundo, e um capítulo novo na lista adia a vitória sem mudar nada
## aqui.
static func all_done() -> bool:
	for chapter: int in range(1, ChapterData.count() + 1):
		if not is_done(chapter):
			return false
	return true


## Verdadeiro numa partida do modo randomizado.
static func is_randomized() -> bool:
	return active and seed != 0


## O capítulo 1 está sempre aberto. Cada um dos outros abre quando o anterior
## foi vencido. No modo randomizado, todos abrem de início. Uma entrada do
## mundo para um capítulo que ainda não está em ChapterData.SOURCES nunca abre.
static func is_open(chapter: int) -> bool:
	if chapter > ChapterData.count():
		return false
	var kept := (kept_open & (1 << chapter)) != 0
	return chapter <= 1 or is_done(chapter - 1) or kept or seed != 0


## Item de um baú: o da seed no modo randomizado, senão o da tabela linear.
static func item_at(chapter: int, location: String, linear_item: int) -> int:
	if is_randomized() and seed_items.has(chapter):
		return seed_items[chapter].get(location, linear_item)
	return linear_item


## Estado guardado de uma dungeon, ou vazio se o personagem ainda não saiu
## dela nesta partida.
static func dungeon_state(chapter: int) -> Dictionary:
	return dungeons.get(chapter, {})


## Guarda o estado de uma dungeon na saída, e o que o personagem leva dela.
static func record_dungeon(
	chapter: int, state: Dictionary, player: Player, chests: Array[Chest]
) -> void:
	dungeons[chapter] = state
	_keep_finds(chapter, player, chests)


## Se o baú já foi aberto com o item que tem hoje. Numa partida salva por um jogo mais
## velho, o baú cujo item mudou volta fechado, para nada ficar fora de alcance.
static func was_opened(chapter: int, chest: Chest) -> bool:
	return opened.get(chapter, {}).get(chest.location_id, Item.Id.NONE) == chest.item


## Registra o capítulo vencido, com o que o personagem tem ao fim dele.
static func record_chapter(chapter: int, player: Player, chests: Array[Chest]) -> void:
	chapters_done |= 1 << chapter
	return_entrance = chapter
	_keep_finds(chapter, player, chests)


## Esquece uma dungeon, como se ele nunca tivesse entrado nela, mesmo já vencida: o estado, os
## baús, a vitória e, do que ele leva, os itens, as melhorias e os corações que saíram de lá. O
## que veio das outras fica, e nenhuma entrada do mundo se fecha (ui/reset_button.gd).
static func forget_dungeon(chapter: int, player: Player) -> void:
	if is_done(chapter):
		kept_open |= 1 << (chapter + 1)
	chapters_done &= ~(1 << chapter)
	dungeons.erase(chapter)
	var before := _found_tools()
	opened.erase(chapter)
	var lost := before & ~_found_tools()
	tools &= ~lost
	Loadout.seen &= ~lost
	var hearts := 0
	for finds: Dictionary in opened.values():
		hearts += finds.values().count(Item.Id.HEART)
	max_health = mini(BASE_HEALTH + hearts * player.heart_bonus, player.max_health_cap)


## As ferramentas e as melhorias dos baús já abertos. Numa semente, a primeira de cada par vale
## a ferramenta, como ao abrir. No jogo normal cada uma vale por si, e zerar o castelo tira a
## bomba de quem já tem a bomba forte.
static func _found_tools() -> int:
	var found := 0
	for finds: Dictionary in opened.values():
		for item: int in finds.values():
			if item in Item.PERMANENT:
				found = Item.collect(found, item) if seed != 0 else found | Item.bit(item)
	return found


## Grava um baú na hora em que abre, se o item dele fica: ferramenta, melhoria
## ou coração. As chaves ficam com o estado da dungeon, gravado na saída
## (record_dungeon).
static func record_chest(chapter: int, chest: Chest, player: Player) -> void:
	_keep_finds(chapter, player, [chest])


## O que o personagem leva de uma dungeon para as outras, e os baús de onde saiu. A chave
## grande fica.
static func _keep_finds(chapter: int, player: Player, chests: Array[Chest]) -> void:
	tools = player.tool_bits() & ~Item.bit(Item.Id.BOSS_KEY)
	max_health = player.max_health
	for chest: Chest in chests:
		if chest.is_open and _persists(chest.item):
			opened.get_or_add(chapter, {})[chest.location_id] = chest.item


## Itens que nunca voltam ao baú.
static func _persists(item: int) -> bool:
	return item == Item.Id.HEART or (item in Item.PERMANENT and item != Item.Id.BOSS_KEY)
