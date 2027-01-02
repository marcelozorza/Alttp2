extends PlayTest
## Teste do moinho dos ventos (world/windmill/windmill_data.gd, a dungeon 5) e
## do chefe dele, o espantalho de palha em chamas (enemies/scarecrow.gd),
## rodado pelo Godot sem tela, junto com o teste de fumaça
## (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/windmill_test.tscn
##
## Confere a lógica do jogo (vencível com o que o personagem traz, e não sem o
## baú da ventarola), abre a dungeon e, na sala do chefe, apaga o anel de fogo
## só pelo botão da ventarola, como o jogador faria, e vence o espantalho em
## ciclos de soprar e bater. No lago, atravessa as três faixas de vento de cada fileira, só
## segurando para o lado e compensando o empurrão. E um golpe na entrada de uma sala não o leva
## de volta à anterior. Cada conferência imprime uma linha, e a
## última diz quantas falharam. Não muda nada no projeto.

## O moinho é o capítulo 5 desde 2026-12-04 (era a dungeon de teste -9).
const NUMBER := 5
const FAN_BUTTON := &"item_a"
## Quadros de espera que cobrem o descanso do sopro.
const RELOAD := 70
## Primeira casa da sala do chefe.
const LAIR := Vector2i(56, 44)
## A primeira casa do lago depois da passagem para a mó, e a força do golpe na entrada.
const MILL_DOOR := Vector2i(56, 25)
const SHOVE := 600.0
## O lago: a primeira casa da sala, as fileiras de gelo por que se passa, a coluna de chão de
## cada lado e o mais que se cai e se espera numa travessia.
const LAKE := Vector2i(56, 16)
const LAKE_ROWS: Array[int] = [4, 5, 6]
const LAKE_WEST := 2
const LAKE_EAST := 16
const MOST_FALLS := 4
## A primeira sala: de um lado e do outro do vento que guarda o coração.
const HEART_WEST := Vector2i(43, 46)
const HEART_EAST := Vector2i(51, 46)
## O cata-vento do sudeste da mó, o canto em que a parede segura quem sopra e a casa ao lado
## dele em que nada segura.
const CORNER_PIN := Vector2i(50, 38)
const CORNER := Vector2i(53, 38)
const OPEN_SPOT := Vector2i(51, 38)
const CROSSING := 1500
## A sala grande da mó e as casas em que começa cada soleira dos dois vãos do sul dela.
const MILL := Vector2i(20, 16)
const WAYS_SOUTH: Array[Vector2i] = [Vector2i(22, 43), Vector2i(24, 43), Vector2i(37, 43)]
## Ticks de atraso de quem compensa o vento, e quanto ele deixa o empurrão levar.
const REACTION := 12
const DRIFT := 10.0


func _run() -> void:
	_check_logic()
	Loadout.assign(FAN_BUTTON, Item.Id.FAN)
	RunSettings.chapter = NUMBER
	await _open_chapter(ChapterData.load_number(NUMBER))
	_expect(
		"o moinho abre com o tema do moinho", _chapter.get("_map_view").theme.name == "windmill"
	)
	_expect("sem a ventarola no início", not _player.has_tool(Item.Id.FAN))
	_player.give_item(Item.Id.FAN)
	_player.invulnerable = true
	_check_ways_out()
	await _check_doorway()
	await _check_heart()
	await _check_lake()
	await _check_corner()
	await _check_boss()
	await _finish_checks("MOINHO")


## Os vãos sem porta têm a soleira deles, e o da porta trancada do oeste não.
func _check_ways_out() -> void:
	var map := ChapterMap.drawn_from(_chapter.map)
	var look := DungeonTheme.for_chapter(NUMBER)
	var shape := WallShape.new(map, _chapter.rooms)
	var decor := RoomDecor.new(map, _room_of(MILL), look, shape)
	var laid: Array = decor.ground.thresholds.map(func(one: Array) -> Vector2i: return one[1])
	_expect("a soleira marca os vãos do sul da mó", WAYS_SOUTH.all(laid.has))
	_expect("e não a porta trancada do oeste", Vector2i(20, 30) not in laid)


## A lógica do jogo vence o moinho com as ferramentas de chegada, e sem o baú
## da ventarola não vence.
func _check_logic() -> void:
	var data := ChapterData.load_number(NUMBER)
	var logic := ChapterLogic.new(data)
	var tools := Item.bits(data.starting_tools)
	var spheres: Array[String] = []
	for sphere: Array in logic.spheres(data.items, tools):
		spheres.append(",".join(PackedStringArray(sphere)))
	print("  esferas: %s" % " | ".join(spheres))
	_expect("vencível com as ferramentas de chegada", logic.is_beatable(data.items, tools))
	var without: Dictionary = data.items.duplicate()
	without.erase("F")
	_expect("sem o baú da ventarola não vence", not logic.is_beatable(without, tools))


## Marcelo entrou na mó segurando para o lado, bateu no fogo e voltou à sala do lago sem ver no
## que tinha batido (2026-12-26). O fogo agora fica longe da entrada, e o empurrão para na borda.
func _check_doorway() -> void:
	var lake := _room_of(LAKE)
	await _go(MILL_DOOR + Vector2i.RIGHT, Vector2.LEFT)
	_expect("entrada: ele sai da sala do lago", _chapter.rooms.current == lake)
	Input.action_press(&"move_left")
	while _chapter.rooms.current == lake:
		await _frames(1)
	_release_all()
	var mill := _chapter.rooms.current
	_player.add_impact_velocity(Vector2.RIGHT * SHOVE)
	_expect("entrada: o golpe o arremessa", _player.is_knocked_back())
	var stayed := true
	for _tick: int in REST:
		await _frames(1)
		stayed = stayed and _chapter.rooms.current == mill
	_expect("entrada: arremessado para trás, ele segue na sala", stayed)
	await _hold(&"move_right", REST)
	_expect("entrada: andando, ele volta à anterior", _chapter.rooms.current == lake)


## O lago pede que se escolha por onde passar (Marcelo, 2026-12-26: "o buraco tem que estar mais
## perto", "e o gelo empurre ela mesmo para cair"). Antes, o buraco ficava depois do fim do
## vento, e ninguém caía de jeito nenhum.
func _check_lake() -> void:
	for enemy: Enemy in _in_room(_room_of(LAKE), Enemy):
		_chapter.rooms.actors[_room_of(LAKE)].erase(enemy)
		enemy.queue_free()
	await _go(LAKE + Vector2i(LAKE_WEST, 9), Vector2.RIGHT)
	await _hold(&"move_right", 60)
	_expect("lago: quem entra segurando o botão para no gradil", not _falling())
	for way: Vector2i in [Vector2i.RIGHT, Vector2i.LEFT]:
		var side := "ida" if way == Vector2i.RIGHT else "volta"
		for row: int in LAKE_ROWS:
			var ends := [LAKE + Vector2i(LAKE_WEST, row), LAKE + Vector2i(LAKE_EAST, row)]
			if way == Vector2i.LEFT:
				ends.reverse()
			var careless := await _cross(ends[0], ends[1], false)
			var careful := await _cross(ends[0], ends[1], true)
			print("  lago, %s, fileira %d: %d e %d quedas" % [side, row, careless, careful])
			_expect("lago: só segurando para o lado, cai", careless > 0)
			_expect("lago: compensando o vento, passa sem cair", careful == 0)


## O vento guarda o coração da primeira sala, escolha de Marcelo em 2026-12-26: ele sopra do alto
## para um buraco. Quem só anda cai, e quem segura contra ele passa, na ida e na volta.
func _check_heart() -> void:
	for ends: Array in [[HEART_WEST, HEART_EAST], [HEART_EAST, HEART_WEST]]:
		var careless := await _cross(ends[0], ends[1], false)
		var careful := await _cross(ends[0], ends[1], true)
		print("  coração, de %s: %d e %d quedas" % [ends[0], careless, careful])
		_expect("coração: só segurando para o lado, cai", careless > 0)
		_expect("coração: segurando contra o vento, passa sem cair", careful == 0)


## O ventilador desta salinha sopra de cima, ao lado do cata-vento (2026-12-26). Ele atrapalha, e
## não impede: até a v0.13.7 eram dois, e Marcelo não conseguiu (2027-01-02). Agora o leque aciona o
## cata-vento tanto do meio do vento quanto da casa calma.
func _check_corner() -> void:
	var pin := _pinwheel_at(CORNER_PIN)
	for fan: Fan in _in_room(_room_of(CORNER_PIN), Fan):
		_expect("cata-vento: nenhum ventilador sopra nele", not fan.reaches(pin.global_position))
		_expect("cata-vento: a casa do lado é calma", not fan.reaches(_center(CORNER)))
	for spot: Vector2i in [OPEN_SPOT, CORNER]:
		pin.held = false
		await _go(spot, Vector2.LEFT, RELOAD)
		await _go(spot, Vector2.LEFT, 0)
		await _blow(110)
		_expect("cata-vento: o leque o aciona de %s" % spot, pin.held)


func _pinwheel_at(cell: Vector2i) -> Pinwheel:
	for pin: Pinwheel in _in_room(_room_of(cell), Pinwheel):
		if ChapterMap.cell_of(pin.global_position) == cell:
			return pin
	return null


## As quedas de uma travessia. Quem cai volta à fileira dele antes de seguir, e antes disso fica
## parado, para o lugar da volta não o derrubar sozinho.
func _cross(from: Vector2i, to: Vector2i, careful: bool) -> int:
	await _go(from)
	var way := signf(to.x - from.x)
	var goal := _center(to).x
	var line := _player.global_position.y
	var ahead: StringName = &"move_right" if way > 0.0 else &"move_left"
	var falls := 0
	var seen: Array[float] = []
	for _tick: int in CROSSING:
		if (_player.global_position.x - goal) * way >= 0.0 or falls > MOST_FALLS:
			break
		_release_all()
		if _falling():
			falls += 1
			await _come_back(line)
			seen.clear()
			continue
		seen.append(_player.global_position.y)
		Input.action_press(ahead)
		if careful and seen[maxi(seen.size() - REACTION, 0)] > line + DRIFT:
			Input.action_press(&"move_up")
		await _frames(1)
	_release_all()
	return falls


func _come_back(line: float) -> void:
	while _falling():
		await _frames(1)
	await _frames(REST)
	_expect("vento: quem volta da queda não cai de novo parado", not _falling())
	while _player.global_position.y > line and not _falling():
		Input.action_press(&"move_up")
		await _frames(1)
	_release_all()


## O espantalho, parado para o teste: nada o fere com o anel aceso, o sopro
## apaga o anel, a espada fere até o fim do ciclo e ele ateia fogo de novo, a
## chama acende o anel na hora, o anel volta sozinho e queima quem entra.
func _check_boss() -> void:
	var found := _in_room(_room_of(LAIR), Scarecrow)
	_expect("o espantalho está na sala do chefe", not found.is_empty())
	if found.is_empty():
		return
	var boss: Scarecrow = found[0]
	boss.walk_speed = 0.0
	boss.approach_time = 5.0
	boss.charge_speed = 0.0
	var start := boss.global_position
	await _place(start + Vector2(0.0, 3.0 * TILE), Vector2.UP, RELOAD)
	_expect("o espantalho acordou com o anel aceso", boss.visible and boss.ring_lit())
	boss.take_hit(1, Vector2.UP, Hit.Kind.SWORD)
	_expect("com o anel aceso a espada não fere", boss.health == boss.max_health)
	await _blow(20)
	_expect("um sopro curto não apaga o anel", boss.ring_lit())
	await _frames(40)
	await _blow(50)
	_expect("meio segundo de sopro apaga o anel", not boss.ring_lit())
	boss.take_hit(1, Vector2.UP, Hit.Kind.FIRE)
	_expect("a chama acende o anel de novo", boss.ring_lit() and boss.health == boss.max_health)
	await _frames(70)
	await _blow(50)
	_expect("apagado de novo", not boss.ring_lit())
	await _frames(GameMath.ticks(boss.shell_regrow_time) + 2)
	_expect("o anel volta sozinho", boss.ring_lit())
	_player.invulnerable = false
	_player.global_position = boss.global_position + Vector2(0.0, 10.0)
	var before := _player.health
	await _frames(20)
	_expect("o anel que reacende dá tempo de sair", _player.health == before)
	await _frames(Scarecrow.RELIGHT_TICKS - 20)
	_expect("crescido, o anel queima quem ficou", _player.health < before)
	await _check_cornered(boss)
	boss.global_position = start
	# Sem atacar, para a onda não jogar o Giorgino para longe no meio do sopro.
	boss.approach_time = 600.0
	var cycles := 0
	while boss.health > 0 and cycles < 8:
		await _place(start + Vector2(0.0, 3.0 * TILE), Vector2.UP, RELOAD)
		if cycles == 1:
			await _blow(45)
			_expect("no segundo ciclo, o sopro do primeiro já não basta", boss.ring_lit())
			await _frames(40)
		await _blow(80)
		if boss.ring_lit():
			break
		cycles += 1
		while not boss.ring_lit() and boss.health > 0:
			boss.take_hit(1, Vector2.UP, Hit.Kind.SWORD)
			await _frames(4)
	print("  ciclos: %d" % cycles)
	_expect("vencido em 3 ou 4 ciclos de soprar e bater", boss.health <= 0 and cycles in [3, 4])
	await _frames(10)
	_expect("vencido, ele some", not boss.visible)


## Encurralado entre o anel e a parede de baixo, o Giorgino se queima, mas sai andando.
## Antes o anel o jogava contra ela a cada quadro, e ele não tinha controle.
func _check_cornered(boss: Scarecrow) -> void:
	var foot := float(ChapterMap.TILE * (LAIR.y + 9))
	await _place(Vector2((LAIR.x + 4.5) * TILE, foot - 8.5), Vector2.UP)
	boss.global_position = _player.global_position + Vector2(0.0, -9.0)
	await _frames(4)
	var from := _player.global_position
	await _hold(&"move_left", 30)
	var walked := from.x - _player.global_position.x
	print("  encurralado: anda %.1f px em 30 ticks" % walked)
	_expect("encurralado pelo anel, ele sai andando", walked > 60.0)


func _blow(frames: int) -> void:
	await _hold(FAN_BUTTON, frames)
	await _frames(2)
