class_name Progress
## Progresso do jogo contínuo: os capítulos vencidos, as ferramentas e as
## melhorias, a vida máxima e os baús de coração e de ferramenta já abertos
## em cada capítulo. Vale durante a sessão, e vai para o arquivo quando o
## jogador salva (progression/save_game.gd).
##
## Um capítulo só conta quando o personagem toca a relíquia. Nessa hora o
## progresso é registrado. Sair de um capítulo no meio perde o que foi feito
## nele.
##
## Num capítulo já vencido, os baús de coração e de ferramenta começam
## abertos, para a vida máxima não crescer duas vezes. Os baús de chave
## começam fechados, porque as portas também, e a chave grande não vem de um
## capítulo para outro.
##
## Com "active" desligado, o capítulo é jogado avulso, a partir do treino, e
## nada é registrado.
##
## No modo randomizado (seed diferente de zero), o item de cada baú vem da
## distribuição da seed (progression/randomizer.gd), todas as entradas do mundo
## abrem de início e cada baú de ferramenta, melhoria ou coração é registrado na
## hora em que abre, porque o jogador entra e sai das dungeons conforme acha
## itens. A dungeon fica como o jogador a deixou ao sair (dungeons): portas,
## bloqueios, baús, chaves na mão, salas limpas e mapa.
##
## O cronômetro do jogo inteiro (run_ticks) conta desde o Novo jogo, no mundo
## e nos capítulos, e para com a pausa.

const BASE_HEALTH := 6
## Sem entrada nem ponto de volta: o personagem aparece no início do mundo.
const NO_ENTRANCE := -1
const NO_SPOT := Vector2.INF

## Ligado durante o jogo contínuo. O treino joga um capítulo avulso.
static var active := false
## Capítulo de onde o personagem volta ao mundo, para aparecer na entrada
## dele, ou NO_ENTRANCE.
static var return_entrance := NO_ENTRANCE
## Onde o personagem estava no mundo ao salvar, para continuar dali, ou NO_SPOT.
static var return_spot := NO_SPOT
## Ligado enquanto o personagem está na dungeon de teste a partir do mundo:
## ela é um treino, com as ferramentas e a vida dela mesma, e nada do que
## acontece lá dentro passa para o jogo. Só fica gravado que foi vencida.
static var practice := false

## Número da partida, para salvar uma não apagar outra sem perguntar.
static var run := 0
## Bit n ligado quando o capítulo n foi vencido.
static var chapters_done := 0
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
## Como cada dungeon ficou quando o personagem saiu dela, no modo randomizado,
## por número do capítulo: baús abertos, bloqueios removidos, blocos travados,
## salas limpas, salas visitadas e chaves na mão (world/chapter/dungeon_state.gd).
## Marcelo saiu de uma dungeon para buscar a bomba em outra e, na volta, achou
## portas, inimigos e mapa zerados: "tudo fica como deixei" (2026-11-13).
static var dungeons := {}


static func start_new() -> void:
	active = true
	practice = false
	return_entrance = NO_ENTRANCE
	return_spot = NO_SPOT
	run = int(Time.get_unix_time_from_system() * 1000.0)
	chapters_done = 0
	tools = 0
	max_health = BASE_HEALTH
	run_ticks = 0
	opened = {}
	dungeons = {}
	seed = 0
	seed_items = {}
	Loadout.reset()
	SaveGame.forget()


## Jogo novo no modo randomizado, com a distribuição da seed.
static func start_seed(seed_value: int) -> void:
	start_new()
	seed = seed_value
	seed_items = Randomizer.generate(seed_value)


## No modo randomizado, a morte sem nada salvo perde tudo: a mesma seed
## recomeça do zero (decisão de Marcelo em 2026-11-07, jogando).
static func restart_seed() -> void:
	start_seed(seed)


## O que uma partida salva guarda daqui.
static func snapshot() -> Dictionary:
	return {
		"run": run,
		"chapters_done": chapters_done,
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


## O capítulo 1 está sempre aberto. Cada um dos outros abre quando o anterior
## foi vencido. No modo randomizado, todos abrem de início. Uma entrada do
## mundo para um capítulo que ainda não está em ChapterData.SOURCES nunca abre.
static func is_open(chapter: int) -> bool:
	if chapter > ChapterData.count():
		return false
	return chapter <= 1 or is_done(chapter - 1) or seed != 0


## Item de um baú: o da seed no modo randomizado, senão o da tabela linear.
static func item_at(chapter: int, location: String, linear_item: int) -> int:
	if active and seed != 0 and seed_items.has(chapter):
		return seed_items[chapter].get(location, linear_item)
	return linear_item


## Estado guardado de uma dungeon, ou vazio se o personagem ainda não saiu
## dela nesta partida.
static func dungeon_state(chapter: int) -> Dictionary:
	return dungeons.get(chapter, {})


## Guarda o estado de uma dungeon na saída.
static func record_dungeon(chapter: int, state: Dictionary) -> void:
	dungeons[chapter] = state


## Se o baú já foi aberto com o item que tem hoje. Numa partida salva por um jogo mais
## velho, o baú cujo item mudou volta fechado, para nada ficar fora de alcance.
static func was_opened(chapter: int, chest: Chest) -> bool:
	return opened.get(chapter, {}).get(chest.location_id, Item.Id.NONE) == chest.item


## Registra a dungeon de teste vencida. Ferramentas, vida e baús não mudam.
static func record_practice() -> void:
	chapters_done |= 1 << ChapterData.TUTORIAL
	return_entrance = ChapterData.TUTORIAL


## Registra o capítulo vencido, com o que o personagem tem ao fim dele.
static func record_chapter(chapter: int, player: Player, chests: Array[Chest]) -> void:
	chapters_done |= 1 << chapter
	return_entrance = chapter
	_keep_gear(player)
	for chest: Chest in chests:
		if chest.is_open and _persists(chest.item):
			_mark_opened(chapter, chest)


## No modo randomizado, grava um baú na hora em que abre, se o item dele
## fica: ferramenta, melhoria ou coração. As chaves ficam com o estado da
## dungeon, gravado na saída (record_dungeon).
static func record_chest(chapter: int, chest: Chest, player: Player) -> void:
	if _persists(chest.item):
		_keep_gear(player)
		_mark_opened(chapter, chest)


## O que o personagem leva de uma dungeon para as outras. A chave grande fica.
static func _keep_gear(player: Player) -> void:
	tools = player.tool_bits() & ~Item.bit(Item.Id.BOSS_KEY)
	max_health = player.max_health


static func _mark_opened(chapter: int, chest: Chest) -> void:
	opened.get_or_add(chapter, {})[chest.location_id] = chest.item


## Itens que não voltam ao baú num capítulo já vencido.
static func _persists(item: int) -> bool:
	return item == Item.Id.HEART or (item in Item.PERMANENT and item != Item.Id.BOSS_KEY)
