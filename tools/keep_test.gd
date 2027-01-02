extends PlayTest
## Teste do Castelo final, a dungeon 8 (world/keep/keep_data.gd), rodado pelo
## Godot sem tela junto com o teste de fumaça (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/keep_test.tscn
##
## Abre o capítulo 8 com as três melhorias já ganhas e confere, pelos botões, como o jogador
## faria: o pátio das estacas da primeira metade (a guia cruza o poço contra o vento), a
## calma da cela das Orelhas x2, o gelo eterno que só o Fogo x3 derrete, cada buraco negro do
## castelo, em que as orelhas comuns caem, a corrida da placa à grade verde por cima do maior
## deles, a muralha de ferro da torrinha, que o foguete abre sem ferir quem atira, e o Rei de
## Ferro: de armadura nada o fere, o foguete da Bomba x3 parte a armadura e só então a espada
## fere. Refeita, ela sai em brasa e ele responde com a pancada. A onda dele cobre a sala, ele
## dá a volta nas colunas e só ataca à vista.
## Confere também a lógica do jogo (progression/chapter_logic.gd): sem qualquer uma das
## três, o castelo não é vencível. Cada conferência imprime uma linha, e a última diz quantas
## falharam. Não muda nada no projeto.

const CHAPTER := 8
## Quadros de espera que cobrem a recarga da chama e da bomba.
const RELOAD := 200
const UPGRADES := [Item.Id.STRONG_EARS, Item.Id.FIERCE_FIRE, Item.Id.HEAVY_BOMB]
## Ticks em que um voo tem de chegar.
const FLIGHT_LIMIT := 260
## O atirador e o morcego, no mapa. A pedra vai a 340 pixels.
const SLINGER := "s"
const BAT := "y"
const CALM_REACH := 340.0
const PLATE := Vector2i(70, 19)
const LEASH_LIMIT := 240
## Empurrão do foguete em quem está perto (items/rocket_bomb.gd).
const BLAST_PUSH := 960.0


func _run() -> void:
	RunSettings.chapter = CHAPTER
	var data := ChapterData.load_number(CHAPTER)
	_check_logic(data)
	data.starting_tools = data.starting_tools + UPGRADES
	await _open_chapter(data)
	_expect("o castelo abre com as três melhorias", UPGRADES.all(_player.has_tool))
	_expect("tema do castelo final", _chapter.get("_map_view").theme.name == "keep")
	_expect("o tema vale para o capítulo 8", DungeonTheme.for_chapter(8).name == "keep")
	_player.invulnerable = true
	_check_calm()
	_remove_enemies()
	await _check_exits()
	await _check_stakes()
	await _check_ice()
	await _check_black_holes()
	await _check_race()
	await _check_rocket()
	await _check_boss()
	await _finish_checks("CASTELO")


func _check_logic(data: ChapterData) -> void:
	var tools := Item.bits(data.starting_tools)
	var logic := ChapterLogic.new(data)
	_expect("lógica do jogo: com as três nos baús, vence", logic.is_beatable(data.items, tools))
	for location: String in ["F", "I", "J"]:
		var without: Dictionary = data.items.duplicate()
		without[location] = Item.Id.HEART
		_expect(
			"lógica do jogo: sem o baú %s, o castelo não é vencível" % location,
			not logic.is_beatable(without, tools)
		)
	var no_leash := tools & ~Item.bit(Item.Id.LEASH)
	_expect(
		"lógica do jogo: sem a guia, a primeira metade fecha",
		not logic.is_beatable(data.items, no_leash)
	)


## No corredor alto das torres, depois da chave, a única saída é a do sul, embaixo do minimapa ou
## dos botões. O painel que a cobre fica transparente.
func _check_exits() -> void:
	var hud := _chapter.get_node("HudLayer/Hud")
	for place: Array in [
		[Vector2i(86, 33), "_map", "torre leste: o minimapa deixa ver a saída"],
		[Vector2i(20, 33), "_buttons", "torre oeste: os botões deixam ver a saída"],
	]:
		await _go(place[0], Vector2.DOWN, 60)
		_expect(place[2], (hud.get(place[1]) as HudPanel).modulate.a < 1.0)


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


## Quem abre o baú de um dos três itens tem tempo de o pôr no botão: nem pedra de atirador nem
## morcego, que passam por cima de tudo, chegam a ele.
func _check_calm() -> void:
	for location: String in ["F", "I", "J"]:
		var cell := _chapter.map.find(location)
		var room := _chapter.rooms.of_cell(cell)
		var reaching := func(foe: Vector2i) -> bool:
			return room.has_point(foe) and cell.distance_to(foe) * TILE < CALM_REACH
		var foes := _chapter.map.find_all(SLINGER) + _chapter.map.find_all(BAT)
		_expect("baú %s: em lugar calmo" % location, not foes.any(reaching))


## O gelo eterno da cela, de (60, 40) a (61, 41): a chama forte não derrete, e o Fogo x3, sim.
func _check_ice() -> void:
	Loadout.assign(&"item_y", Item.Id.FIRE)
	var ice := _chapter.obstacle_at("4") as EternalIce
	ice.take_hit(1, Vector2.RIGHT, Hit.Kind.STRONG_FIRE)
	_expect("gelo eterno: a chama forte não derrete", not ice.cleared)
	await _go(Vector2i(57, 40), Vector2.RIGHT, RELOAD)
	await _tap([&"item_y"])
	await _frames(40 + EternalIce.HEAT_TICKS + EternalIce.ETERNAL_MELT_TICKS)
	_expect("gelo eterno: o Fogo x3 derrete", ice.cleared)


## Voa em linha reta até o centro da casa e pousa. Devolve falso se ele cair.
func _fly(target: Vector2i) -> bool:
	await _tap([&"item_a"])
	for _i: int in FLIGHT_LIMIT:
		if _falling() or _near(target):
			break
		_head_to(_center(target))
		await _frames(1)
	_release_all()
	if _player.belt.is_flying():
		await _tap([&"item_a"])
	await _frames(REST)
	return not _falling() and _here() == target


## Cada buraco negro do castelo, nos dois sentidos, e a queda de quem só tem as orelhas comuns
## no primeiro do caminho, o do coração da muralha do salão.
func _check_black_holes() -> void:
	Loadout.assign(&"item_a", Item.Id.EARS)
	var health := _player.max_health
	var tools := _player.tool_bits()
	_player._tools &= ~Item.bit(Item.Id.STRONG_EARS)
	await _go(Vector2i(49, 54), Vector2.UP)
	_expect("salão: com as orelhas comuns, é sugado", not await _fly(Vector2i(49, 49)))
	_player._tools = tools
	await _frames(80)
	var flights := [
		["salão: até o coração da muralha", Vector2i(49, 54), Vector2i(49, 49)],
		["cela: até a porta do rei", Vector2i(53, 42), Vector2i(53, 37)],
		["cela: até a ponte quebrada", Vector2i(28, 40), Vector2i(28, 35)],
		["ponte: do cais do sul à ilha", Vector2i(38, 27), Vector2i(38, 22)],
		["ponte: da ilha ao cais do norte", Vector2i(28, 19), Vector2i(28, 12)],
		["ponte: da ilha à torrinha", Vector2i(38, 19), Vector2i(38, 14)],
		["passarela: do cais à ilha da Bomba x3", Vector2i(75, 29), Vector2i(75, 24)],
		["passarela: da placa à grade verde", Vector2i(71, 19), Vector2i(80, 19)],
		["fosso do trono: o primeiro", Vector2i(66, 19), Vector2i(66, 24)],
		["fosso do trono: o segundo", Vector2i(66, 26), Vector2i(66, 31)],
		["cofre: até a muralha de ferro", Vector2i(91, 5), Vector2i(97, 5)],
	]
	for flight: Array in flights:
		await _go(flight[1])
		var there := await _fly(flight[2])
		var back := there and await _fly(flight[1])
		_expect("%s, ida e volta" % flight[0], back and _player.health == health)


## Da placa, em (70, 19), à grade verde, em (80, 16), com o maior voo do castelo no meio.
func _check_race() -> void:
	var is_it := func(node: Node2D) -> bool:
		return ChapterMap.cell_of(node.global_position) == PLATE
	var plate := _in_chapter(TimedPlate).filter(is_it)[0] as TimedPlate
	await _go(PLATE, Vector2.RIGHT, 12)
	Input.action_press(&"move_right")
	while _player.global_position.x < _center(PLATE + Vector2i.RIGHT).x:
		await _frames(1)
	await _tap([&"item_a"])
	for point: Vector2i in [Vector2i(80, 19), Vector2i(80, 15)]:
		for _i: int in FLIGHT_LIMIT:
			if _falling() or _near(point):
				break
			_head_to(_center(point))
			await _frames(1)
	var spent: float = (Clock.tick - int(plate.get("_press_tick"))) / 60.0
	_release_all()
	print("  passarela: da placa à grade em %.1f s, de %.1f" % [spent, plate.hold_time])
	_expect("passarela: a grade verde espera o voo", _near(Vector2i(80, 15)))


## A torrinha do coração, na ponte quebrada: do meio do cais dela, o foguete abre a muralha de
## ferro sem ferir quem atira.
func _check_rocket() -> void:
	Loadout.assign(&"item_x", Item.Id.BOMB)
	var wall := _chapter.obstacle_at("7") as IronWall
	wall.take_hit(1, Vector2.UP, Hit.Kind.STRONG_BLAST)
	_expect("muralha de ferro: a bomba forte não abre", not wall.cleared)
	await _go(Vector2i(38, 14), Vector2.UP, RELOAD)
	_player.invulnerable = false
	var health := _player.health
	await _tap([&"item_x"])
	await _frames(60)
	_player.invulnerable = true
	_expect("muralha de ferro: o foguete abre", wall.cleared and _player.health == health)


## O Rei de Ferro, na sala do trono. De armadura, nada o fere.
## O foguete da Bomba x3, disparado pelo botão, parte a armadura, e só então
## a espada fere, até o limite da vez. Repete até vencer.
func _check_boss() -> void:
	await _go(Vector2i(54, 26), Vector2.UP, 30)
	var king := _find(IronKing) as IronKing
	_expect("chefe: o Rei de Ferro está na sala do trono", king != null)
	if not king:
		return
	await _check_king_in_view(king)
	var cycles := 0
	var rage_seen := false
	while king.health > 0 and cycles < 12:
		cycles += 1
		_player.health = _player.max_health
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
		for _try: int in 8:
			var side := _free_side(king)
			await _place(king.global_position + side * 110.0 + Vector2(0.0, -12.0), -side, 2)
			await _tap([&"item_x"])
			for _i: int in 60:
				if not king.is_armored():
					break
				await _frames(1)
			if not king.is_armored():
				broke = true
				break
			await _go(Vector2i(48, 27), Vector2.UP, RELOAD)
		_expect("chefe: o foguete parte a armadura", broke and king.is_staggered())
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
	# 64 de vida e no máximo 8 por vez sem a armadura: 8 ciclos. Eram 24, 6 e 4 até Marcelo pedir
	# o dobro de golpes, com a Espada x3 na mão (2026-12-27).
	var expected := ceili(float(king.max_health) / king.exposed_damage_cap)
	_expect("chefe: vencido em %d ciclos" % expected, king.health <= 0 and cycles == expected)
	await _check_relic()


## A sala do trono é mais alta que a tela: com o Giorgino rente à parede do norte ou à do sul, o
## meio dela sai da vista, e a relíquia cai onde ele a vê inteira e chega andando.
func _check_relic() -> void:
	var room := _chapter.rooms.current
	for row: int in [room.position.y + 2, room.end.y - 3]:
		await _go(Vector2i(room.get_center().x, row))
		var spot: Vector2 = _chapter.call("_relic_spot", room)
		var seen := Stage.view_of(_player).grow_side(SIDE_TOP, -CameraFollow.HUD_HEIGHT)
		var shown := seen.encloses(Rect2(spot + Relic.SPACE.position, Relic.SPACE.size))
		var way := _chapter.paths.to_player(spot, RoomPaths.Gait.WALK)
		_expect("chefe: a relíquia cai à vista da linha %d" % row, shown and not way.is_empty())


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
