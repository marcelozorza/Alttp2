extends PlayTest
## Teste do Castelo final, a dungeon 8 (world/keep/keep_data.gd), rodado pelo
## Godot sem tela junto com o teste de fumaça (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/keep_test.tscn
##
## Abre o capítulo 8 com a coleira de fusão já ganha e confere,
## pelos botões, como o jogador faria: o pátio das estacas da primeira metade
## (a guia cruza o poço contra o vento), as três saídas da sala da
## coleira (a bazuca abre a muralha de ferro, o lança-chamas derrete o gelo
## eterno e o voo planado cruza a faixa de abismo, em que as orelhas caem), os
## voos da ponte quebrada, da passarela, do fosso rente ao trono, do salão e do
## cofre, o foguete que abre uma muralha do outro lado do abismo, as três tochas
## do rei, que a chama não acende juntas, e o Rei de Ferro: de armadura nada o
## fere, o foguete da bazuca parte a armadura e só então a espada fere. Refeita, ela
## sai em brasa e ele responde com a pancada. A onda dele cobre a sala, ele dá a volta
## nas colunas e só ataca à vista.
## Confere também a lógica do jogo (progression/chapter_logic.gd): sem a
## coleira, o castelo não é vencível. Cada conferência imprime uma linha, e a
## última diz quantas falharam. Não muda nada no projeto.

const CHAPTER := 8
## Quadros de espera que cobrem a recarga da chama e da bomba.
const RELOAD := 200
## Ticks em que um voo tem de chegar.
const FLIGHT_LIMIT := 200
const LEASH_LIMIT := 240
## Empurrão do foguete em quem está perto (items/rocket_bomb.gd).
const BLAST_PUSH := 960.0


func _run() -> void:
	RunSettings.chapter = CHAPTER
	var data := ChapterData.load_number(CHAPTER)
	_check_logic(data)
	var tools: Array = data.starting_tools.duplicate()
	tools.append(Item.Id.FUSION)
	data.starting_tools = tools
	await _open_chapter(data)
	_expect("o castelo abre com a coleira", _player != null and _player.has_tool(Item.Id.FUSION))
	_expect("tema do castelo final", _chapter.get("_map_view").theme.name == "keep")
	_expect("o tema vale para o capítulo 8", DungeonTheme.for_chapter(8).name == "keep")
	_player.invulnerable = true
	_remove_enemies()
	await _check_stakes()
	await _check_bazooka()
	await _check_flamethrower()
	await _check_glide()
	await _check_bridges()
	await _check_far_rocket()
	await _check_torches()
	await _check_boss()
	await _finish_checks("CASTELO")


func _check_logic(data: ChapterData) -> void:
	var tools := Item.bits(data.starting_tools)
	var logic := ChapterLogic.new(data)
	_expect("lógica do jogo: com a coleira no baú, vence", logic.is_beatable(data.items, tools))
	var without: Dictionary = data.items.duplicate()
	without["F"] = Item.Id.HEART
	_expect(
		"lógica do jogo: sem a coleira, o castelo não é vencível",
		not logic.is_beatable(without, tools)
	)
	var no_leash := tools & ~Item.bit(Item.Id.LEASH)
	_expect(
		"lógica do jogo: sem a guia, a primeira metade fecha",
		not logic.is_beatable(data.items, no_leash)
	)


## Lança a guia pelo botão e espera ela voltar ou acabar o puxão.
func _throw() -> void:
	await _tap([&"item_a"])
	for _i: int in LEASH_LIMIT:
		if not Leash.is_out(_player):
			return
		await _frames(1)


## A travessia da galeria oeste: os ventiladores em (7, 42) e (7, 44) sopram para leste sobre os
## buracos de (8, 43) a (11, 43). A guia puxa de (12, 43) até (6, 43), contra o vento, e a volta,
## a favor dele, é voando.
func _check_stakes() -> void:
	Loadout.assign(&"item_a", Item.Id.LEASH)
	# No vento, o Giorgino parado é empurrado: o teste lança logo ao chegar.
	await _go(Vector2i(12, 43), Vector2.LEFT, 2)
	await _throw()
	print("  estacas: a guia deixou o Giorgino em %s" % (_player.global_position / TILE))
	_expect("estacas: a guia cruza o poço contra o vento", _near(Vector2i(6, 43)))
	Loadout.assign(&"item_y", Item.Id.EARS)
	await _go(Vector2i(6, 43), Vector2.RIGHT, 2)
	await _tap([&"item_y"])
	for _i: int in FLIGHT_LIMIT:
		if _falling() or _near(Vector2i(12, 43)):
			break
		_head_to(_center(Vector2i(12, 43)))
		await _frames(1)
	_release_all()
	_expect("estacas: a volta é voando, a favor do vento", _near(Vector2i(12, 43)))
	await _tap([&"item_y"])


## Dispara a bazuca: a chama no botão Y e a bomba no X, quase juntas.
func _launch() -> void:
	Input.action_press(&"item_y")
	await _frames(3)
	Input.action_press(&"item_x")
	await _frames(2)
	_release_all()


## A sala da coleira, saída do alto: a muralha de ferro em (28, 33) e (29, 33). A bomba
## forte e a chama não abrem, e a bazuca abre.
func _check_bazooka() -> void:
	Loadout.assign(&"item_y", Item.Id.FIRE)
	Loadout.assign(&"item_x", Item.Id.BOMB)
	Loadout.assign(&"item_a", Item.Id.FAN)
	var wall := _chapter.obstacle_at("3") as IronWall
	_expect("muralha de ferro: está na sala da coleira", wall != null)
	if not wall:
		return
	wall.take_hit(1, Vector2.UP, Hit.Kind.STRONG_BLAST)
	wall.take_hit(1, Vector2.UP, Hit.Kind.STRONG_FIRE)
	_expect("muralha de ferro: a bomba forte e a chama forte não abrem", not wall.cleared)
	await _go(Vector2i(28, 37), Vector2.UP, RELOAD)
	await _launch()
	_expect("bazuca: o foguete sai", get_tree().get_nodes_in_group("rockets").size() == 1)
	await _frames(60)
	_expect("bazuca: a explosão abre a muralha de ferro", wall.cleared)


## A sala da coleira, saída leste: o gelo eterno de (60, 40) a (61, 41). A
## chama forte não derrete, e 1 s de lança-chamas derrete.
func _check_flamethrower() -> void:
	var ice := _chapter.obstacle_at("4") as EternalIce
	_expect("gelo eterno: está na sala da coleira", ice != null)
	if not ice:
		return
	ice.take_hit(1, Vector2.RIGHT, Hit.Kind.STRONG_FIRE)
	_expect("gelo eterno: a chama forte não derrete", not ice.cleared)
	await _go(Vector2i(57, 40), Vector2.RIGHT, RELOAD)
	await _tap([&"item_y", &"item_a"], GameMath.ticks(EternalIce.SCORCH_TIME) + 4)
	_expect("lança-chamas: 1 s derrete o gelo eterno", ice.cleared)
	await _frames(40)


## Dispara o voo planado e espera ele acabar.
func _glide() -> bool:
	await _tap([&"item_y", &"item_a"])
	await _frames(6)
	var gliding := Fusion.is_gliding(_player)
	for _i: int in 120:
		if not Fusion.is_gliding(_player):
			break
		await _frames(1)
	await _frames(12)
	return gliding


## A sala da coleira, para a porta do rei: duas casas de abismo, de (53, 39) a (53, 38).
## As orelhas caem, e o voo planado desce em (53, 37).
func _check_glide() -> void:
	Loadout.assign(&"item_y", Item.Id.EARS)
	await _go(Vector2i(53, 40), Vector2.UP)
	await _tap([&"item_y"])
	await _frames(Fusion.WINDOW_TICKS + 2)
	var flying := _player.is_floating()
	Input.action_press(&"move_up")
	var fell := false
	for _i: int in 40:
		await _frames(1)
		if _falling():
			fell = true
			break
	_release_all()
	_expect("abismo: com as orelhas sozinhas, cai", flying and fell)
	await _frames(80)
	await _go(Vector2i(53, 40), Vector2.UP)
	var health := _player.health
	var gliding := await _glide()
	print("  voo planado: desce em %s" % _here())
	_expect(
		"voo planado: cruza a faixa de abismo para o norte",
		gliding and _here() == Vector2i(53, 37) and _player.health == health
	)
	await _go(Vector2i(53, 37), Vector2.DOWN)
	await _glide()
	_expect(
		"voo planado: volta para o sul sem cair",
		_here().x == 53 and _here().y >= 40 and not _falling() and _player.health == health
	)


## Os voos do castelo: de onde sai, para que lado e onde desce. A ponte quebrada, de
## pedaço em pedaço de piso, com o desvio do coração H e a volta dele. O fosso rente ao
## trono, que leva do norte ao terraço do rei. O coração D, no nicho da muralha do salão,
## e o cofre. No fim, o voo de dez casas da passarela, que pode descer adiante da beira.
func _check_bridges() -> void:
	var health := _player.health
	var flights := [
		["ponte: do cais para o norte", Vector2i(34, 27), Vector2.UP, Vector2i(34, 23)],
		["ponte: para o oeste", Vector2i(32, 20), Vector2.LEFT, Vector2i(28, 20)],
		["ponte: pela beira oeste", Vector2i(26, 18), Vector2.UP, Vector2i(26, 15)],
		["ponte: para o leste", Vector2i(27, 13), Vector2.RIGHT, Vector2i(36, 13)],
		["ponte: até o gelo eterno", Vector2i(37, 12), Vector2.UP, Vector2i(37, 9)],
		["ponte: o desvio do coração", Vector2i(35, 21), Vector2.RIGHT, Vector2i(39, 21)],
		["ponte: até a torrinha", Vector2i(41, 20), Vector2.UP, Vector2i(41, 17)],
		["ponte: a volta da torrinha", Vector2i(41, 17), Vector2.DOWN, Vector2i(41, 20)],
		["passarela: do sul à ilha", Vector2i(68, 32), Vector2.UP, Vector2i(68, 29)],
		["passarela: da ilha à placa", Vector2i(68, 27), Vector2.UP, Vector2i(68, 24)],
		["fosso: o primeiro voo", Vector2i(65, 19), Vector2.DOWN, Vector2i(65, 22)],
		["fosso: o segundo", Vector2i(65, 24), Vector2.DOWN, Vector2i(65, 27)],
		["fosso: até o terraço do rei", Vector2i(65, 29), Vector2.DOWN, Vector2i(65, 32)],
		["salão: até o coração da muralha", Vector2i(50, 52), Vector2.UP, Vector2i(50, 49)],
		["cofre: até a muralha de ferro", Vector2i(93, 5), Vector2.RIGHT, Vector2i(99, 5)],
	]
	for flight: Array in flights:
		await _go(flight[1], flight[2])
		await _glide()
		_expect("%s, desce em %s" % [flight[0], _here()], _here() == flight[3])
	await _go(Vector2i(69, 19), Vector2.RIGHT)
	await _glide()
	print("  passarela: o voo longo desce em %s" % _here())
	_expect(
		"passarela: o voo de dez casas chega ao outro lado",
		_here().y == 19 and _here().x >= 80 and _here().x <= 82
	)
	await _go(Vector2i(80, 19), Vector2.LEFT)
	await _glide()
	_expect("passarela: a volta chega ao cais da placa", _here().x in [68, 69] and _here().y == 19)
	_expect("pontes: nenhum voo custou vida", _player.health == health and not _falling())


## A torrinha do coração, na ponte quebrada: o foguete, da ilha ao sul, passa por cima do
## abismo e abre a muralha de ferro de longe, sem ferir quem atira.
func _check_far_rocket() -> void:
	Loadout.assign(&"item_y", Item.Id.FIRE)
	Loadout.assign(&"item_x", Item.Id.BOMB)
	var wall := _chapter.obstacle_at("7") as IronWall
	await _go(Vector2i(40, 20), Vector2.UP, RELOAD)
	var health := _player.health
	await _launch()
	await _frames(60)
	_expect(
		"bazuca: do outro lado do abismo, abre a torrinha",
		wall != null and wall.cleared and _player.health == health
	)


## As três tochas da porta do rei: do píer, em (47, 36), a bola de fogo não acende as três,
## e o cone do lança-chamas acende.
func _check_torches() -> void:
	Loadout.assign(&"item_y", Item.Id.FIRE)
	Loadout.assign(&"item_a", Item.Id.FAN)
	var torches := _in_chapter(TimedTorch)
	await _go(Vector2i(47, 36), Vector2.LEFT, RELOAD)
	await _tap([&"item_y"])
	await _frames(60)
	var lit := torches.filter(func(torch: TimedTorch) -> bool: return torch.lit)
	_expect("tochas: a chama do píer não acende as três", torches.size() == 3 and lit.size() < 3)
	await _go(Vector2i(47, 36), Vector2.LEFT, RELOAD + 60)
	await _tap([&"item_y", &"item_a"], 40)
	await _frames(20)
	_expect(
		"tochas: o lança-chamas acende as três juntas",
		torches.all(func(torch: TimedTorch) -> bool: return torch.held)
	)


## O Rei de Ferro, na sala do trono. De armadura, nada o fere.
## O foguete da bazuca, disparado pelos botões, parte a armadura, e só então
## a espada fere, até o limite da vez. Repete até vencer.
func _check_boss() -> void:
	Loadout.assign(&"item_y", Item.Id.FIRE)
	await _go(Vector2i(54, 26), Vector2.UP, 30)
	var king := _find(IronKing) as IronKing
	_expect("chefe: o Rei de Ferro está na sala do trono", king != null)
	if not king:
		return
	await _check_king_in_view(king)
	var cycles := 0
	var rage_seen := false
	while king.health > 0 and cycles < 6:
		cycles += 1
		await _go(Vector2i(48, 27), Vector2.UP, RELOAD)
		var before := king.health
		if cycles == 1:
			_expect("chefe: começa de armadura", king.is_armored())
			king.take_hit(3, Vector2.UP)
			king.take_hit(1, Vector2.UP, Hit.Kind.STRONG_FIRE)
			king.take_hit(1, Vector2.UP, Hit.Kind.STRONG_BLAST)
			_expect(
				"chefe: de armadura, espada, chama e bomba não ferem",
				king.health == before and king.is_armored()
			)
		# O foguete sai de cima ou de baixo dele, na mesma coluna.
		var broke := false
		for _try: int in 3:
			var side := _free_side(king)
			await _place(king.global_position + side * 110.0 + Vector2(0.0, -12.0), -side, 2)
			await _launch()
			for _i: int in 60:
				if not king.is_armored():
					break
				await _frames(1)
			if not king.is_armored():
				broke = true
				break
			await _go(Vector2i(48, 27), Vector2.UP, RELOAD)
		_expect("chefe: o foguete da bazuca parte a armadura", broke and king.is_staggered())
		if not broke:
			return
		_expect("chefe: o foguete sozinho não tira vida", king.health == before)
		if cycles == 1:
			king.take_hit(1, Vector2.UP, Hit.Kind.STRONG_FIRE)
			_expect("chefe: sem a armadura, a chama não fere", king.health == before)
			var room := _chapter.rooms.current
			await _place(_center(Vector2i(54, 28)), Vector2.UP, 2)
			_player.add_impact_velocity(Vector2.DOWN * BLAST_PUSH)
			await _frames(REST)
			_expect("chefe: a explosão não joga pela porta", _chapter.rooms.current == room)
		var near := _free_side(king)
		await _place(king.global_position + near * 30.0 + Vector2(0.0, -12.0), -near, 2)
		for _i: int in 14:
			if king.is_armored() or king.health <= 0:
				break
			await _hold(&"attack", 3)
			await _frames(9)
		print("  chefe: ciclo %d, vida %d" % [cycles, king.health])
		_expect("chefe: sem a armadura, a espada fere", king.health < before)
		if king.health > 0:
			_expect(
				"chefe: no limite de dano, a armadura se refaz",
				king.is_armored() and before - king.health == king.exposed_damage_cap
			)
			rage_seen = rage_seen or (king.is_enraged() and king.tall_waves)
		if cycles == 1:
			await _check_embers(king)
			await _check_throne_room(king)
	print("  chefe: vencido em %d ciclos" % cycles)
	_expect("chefe: com metade da vida, ele se enfurece", rage_seen)
	# 24 de vida e no máximo 6 por vez sem a armadura: 4 ciclos (balanceamento
	# de 2026-12-04; eram 18 de vida e 3 ciclos).
	var expected := ceili(float(king.max_health) / king.exposed_damage_cap)
	_expect("chefe: vencido em %d ciclos" % expected, king.health <= 0 and cycles == expected)


## Vindo da porta, ao sul, o Giorgino vê o rei inteiro três casas à frente, abaixo
## da barra do alto. Antes o primeiro golpe dele saía com meio corpo escondido.
func _check_king_in_view(king: IronKing) -> void:
	await _place(king.global_position + Vector2(0.0, 260.0), Vector2.UP, 2)
	await _place(king.global_position + Vector2(0.0, 104.0), Vector2.UP, 40)
	_expect(
		"chefe: a câmera mostra o rei inteiro",
		king.art.painted_area().position.y >= CameraFollow.ceiling(king)
	)


## A armadura refeita sai em brasa, e nem o foguete a parte até ela esfriar. Ele responde
## na hora com a pancada, e a onda corre até o canto mais longe da sala.
func _check_embers(king: IronKing) -> void:
	king.take_hit(1, Vector2.UP, Hit.Kind.HEAVY_BLAST)
	_expect(
		"chefe: em brasa, o foguete não parte a armadura", king.is_ember() and king.is_armored()
	)
	_expect("chefe: refeito, ele responde com a pancada", king._state == Boss.State.SLAM_WINDUP)
	await _frames(GameMath.ticks(king.slam_windup_time) + 2)
	var wave := _find(Shockwave) as Shockwave
	var reaches := wave != null
	for corner: Vector2 in [king.arena.position, king.arena.end]:
		reaches = reaches and wave.global_position.distance_to(corner) <= wave.max_radius + 1.0
	_expect("chefe: a onda alcança a sala inteira", reaches)
	await _frames(GameMath.ticks(king.ember_time))
	_expect("chefe: a armadura esfria", not king.is_ember())


## Com uma coluna entre os dois, ele dá a volta nela. Fora da tela, ele anda e não ataca.
func _check_throne_room(king: IronKing) -> void:
	await _place(_center(Vector2i(48, 22)))
	king.global_position = _center(Vector2i(48, 28))
	king._enter(Boss.State.APPROACH)
	for _i: int in GameMath.ticks(4.0):
		king._state_tick = Clock.tick
		await _frames(1)
	_expect(
		"chefe: ele dá a volta na coluna",
		king.global_position.distance_to(_player.global_position) < 80.0
	)
	await _place(_center(Vector2i(54, 29)))
	king.global_position = _center(Vector2i(54, 15))
	king._enter(Boss.State.APPROACH)
	var from := king.global_position.y
	await _frames(GameMath.ticks(king.approach_time) + 20)
	_expect(
		"chefe: fora da tela, ele se aproxima antes de atacar",
		king._state == Boss.State.APPROACH and king.global_position.y > from + 40.0
	)


## Lado do rei com mais sala livre, para cima ou para baixo: o teste nunca
## põe o Giorgino dentro de uma parede.
func _free_side(king: IronKing) -> Vector2:
	return Vector2.DOWN if king.global_position.y < king.arena.get_center().y else Vector2.UP
