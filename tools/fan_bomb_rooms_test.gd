extends PlayTest
## As três salas da bomba soprada no jogo de verdade (2027-01-01), pelos botões, como o jogador
## faria: o nicho do vento do moinho (V) e a ponte do vento e o gelo da coluna da torre (VI).
## Rodado pelo Godot sem tela, junto com o teste de fumaça (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/fan_bomb_rooms_test.tscn
##
## Em cada sala, a bomba solta ou chutada não abre a parede rachada, e a soprada da casa certa
## abre, com o tempo de um jogador entre soltar e soprar (HUMAN_DELAY). Depois ele chega ao baú
## do nicho e volta. A bancada tools/bomb_fan_test.gd mede a regra. Este confere o mapa: foi
## aqui que apareceu o gelo que abria sem a coluna, soprando de lado pelo vento, e a bomba que
## o vento levava antes de qualquer sopro humano (Bomb.WIND_GRACE). Não muda nada no projeto.

const BOMB_BUTTON := &"item_x"
const FAN_BUTTON := &"item_a"
## Quadros de espera que cobrem o descanso do sopro.
const RELOAD := 70
## Quadros entre soltar a bomba e apertar a ventarola: um jogador atento, não um robô.
const HUMAN_DELAY := 12
## Moinho: a casa de onde se sopra, a rachadura (vaga 5) fica 4 acima, e o baú, 6.
const NOOK := Vector2i(92, 9)
## Torre: as casas de onde se sopra na ponte e de costas na coluna, com as rachaduras 5 e 6 a 4
## casas, e o primeiro chão da plataforma do gelo.
const BRIDGE := Vector2i(89, 35)
const PILLAR := Vector2i(89, 49)
const LANDING := Vector2i(83, 47)

var _fell := false


func _run() -> void:
	await _open(5)
	await _check_nook()
	_chapter.queue_free()
	await _frames(5)
	await _open(6)
	await _check_bridge()
	await _check_pillar()
	await _finish_checks("SALAS DA BOMBA SOPRADA")


func _open(number: int) -> void:
	RunSettings.chapter = number
	await _open_chapter(ChapterData.load_number(number))
	_player.give_item(Item.Id.FAN)
	Loadout.assign(BOMB_BUTTON, Item.Id.BOMB)
	Loadout.assign(FAN_BUTTON, Item.Id.FAN)
	_player.invulnerable = true
	_player.belt.max_bombs = 1
	_remove_enemies()


## Põe o Giorgino na casa, solta a bomba e, com blow, sopra depois de HUMAN_DELAY quadros,
## com kick, chuta. Espera a bomba estourar e diz se a parede da vaga abriu. Em _fell fica se
## ele caiu no buraco nesse tempo.
func _bomb(cell: Vector2i, facing: Vector2, slot: String, blow := false, kick := false) -> bool:
	# No vento, ele é levado: só dois quadros antes de soltar.
	await _place(_center(cell), facing, 2 if _is_windy(cell) else RELOAD)
	while _player.belt.charges_left(Item.Id.BOMB) < 1:
		await _frames(1)
	await _hold(BOMB_BUTTON, 2)
	var bomb := get_tree().get_first_node_in_group("bombs") as Bomb
	_fell = false
	if kick:
		await _frames(6)
		await _hold(&"attack", 2)
	var blown := 0
	if blow:
		await _watch(HUMAN_DELAY)
		Input.action_press(FAN_BUTTON)
	# Quem sopra segura o botão até a bomba estourar, e pelo menos um segundo.
	while is_instance_valid(bomb) and bomb.is_in_group("bombs") or blow and blown < 60:
		await _watch(1)
		blown += 1
	_release_all()
	await _watch(40)
	return _chapter.block_cleared(slot)


func _watch(frames: int) -> void:
	for _i: int in frames:
		_fell = _fell or _falling()
		await _frames(1)


func _is_windy(cell: Vector2i) -> bool:
	for fan: Fan in _in_chapter(Fan):
		if fan.reaches(_center(cell)):
			return true
	return false


## Sobe até a casa segurando para cima e, contra o vento, para o lado de onde ele vem
## (against), como quem aprendeu a atravessar a ponte: de lado a lado, a força do andar vence
## o vento. Devolve se chegou sem cair.
func _climb(cell: Vector2i, against: Vector2) -> bool:
	var target := _center(cell)
	_fell = false
	var lean := &"move_left" if against.x < 0.0 else &"move_right"
	var away := &"move_right" if against.x < 0.0 else &"move_left"
	for _i: int in 600:
		if _here() == cell:
			break
		_release_all()
		Input.action_press(&"move_up")
		# Quanto ele está do lado de onde o vento vem.
		var upwind := (_player.global_position.x - target.x) * against.x
		if upwind < 4.0:
			Input.action_press(lean)
		elif upwind > 8.0:
			Input.action_press(away)
		await _watch(1)
	_release_all()
	await _frames(10)
	return _here() == cell and not _fell


## Abre com a espada o baú logo acima.
func _open_chest_above() -> bool:
	var above := _here() + Vector2i.UP
	_player.facing = Vector2.UP
	await _hold(&"attack", 3)
	await _frames(40)
	for chest: Chest in _chapter.chests():
		if ChapterMap.cell_of(chest.global_position) == above:
			return chest.is_open
	return false


## Volta em linha reta, pelos botões. Devolve se chegou sem cair.
func _walk(cell: Vector2i) -> bool:
	_fell = false
	for _i: int in 600:
		if _near(cell):
			break
		_head_to(_center(cell))
		await _watch(1)
	_release_all()
	return _near(cell) and not _fell


## V: o vento corre rente à parede rachada. A bomba solta nele vai com ele, e a soprada da
## fileira calma de baixo sobe contra ele até a parede.
func _check_nook() -> void:
	var slot := "5"
	for row: int in [6, 7, 8]:
		var cell := Vector2i(NOOK.x, row)
		_expect(
			"nicho: solta no vento, fileira %d, a parede não abre" % row,
			not await _bomb(cell, Vector2.UP, slot)
		)
	_expect("nicho: solta embaixo do vento, não alcança", not await _bomb(NOOK, Vector2.UP, slot))
	_expect("nicho: chutada, o vento a leva", not await _bomb(NOOK, Vector2.UP, slot, false, true))
	_expect("nicho: soprada, abre", await _bomb(NOOK, Vector2.UP, slot, true))
	_expect("nicho: chega ao baú", await _climb(Vector2i(NOOK.x, 4), Vector2.LEFT))
	_expect("nicho: abre o baú", await _open_chest_above())
	_expect("nicho: volta à sala", await _walk(NOOK + Vector2i.DOWN))


## VI: a ponte de uma casa, com o vento cruzando a ponta. Solta ou chutada, a bomba cai do céu.
func _check_bridge() -> void:
	var slot := "5"
	for row: int in [32, 33, 34]:
		var cell := Vector2i(BRIDGE.x, row)
		_expect(
			"ponte: solta no vento, fileira %d, a parede não abre" % row,
			not await _bomb(cell, Vector2.UP, slot)
		)
	_expect("ponte: chutada, cai no céu", not await _bomb(BRIDGE, Vector2.UP, slot, false, true))
	_expect("ponte: soprada da parte calma, abre", await _bomb(BRIDGE, Vector2.UP, slot, true))
	_expect(
		"ponte: sobe pela ponte no vento até o baú",
		await _climb(BRIDGE + Vector2i(0, -5), Vector2.LEFT)
	)
	_expect("ponte: abre o baú", await _open_chest_above())
	_expect("ponte: desce de volta", await _climb_down(BRIDGE + Vector2i(0, 2)))


## VI: o gelo de costas na coluna. Só ali a bomba soprada chega à parede: do resto do gelo,
## ele escorrega para trás e cai, e pela ponte ou de lado pelo vento, a bomba cai do céu.
func _check_pillar() -> void:
	var slot := "6"
	for row: int in [46, 47, 48]:
		var cell := Vector2i(PILLAR.x, row)
		_expect(
			"gelo: solta na ponte, fileira %d, a parede não abre" % row,
			not await _bomb(cell, Vector2.UP, slot)
		)
	_expect(
		"gelo: chutada do gelo, cai no céu", not await _bomb(PILLAR, Vector2.UP, slot, false, true)
	)
	_expect(
		"gelo: soprada de lado pelo vento, da plataforma, não abre",
		not await _bomb(LANDING + Vector2i.RIGHT, Vector2.RIGHT, slot, true)
	)
	for side: Vector2i in [Vector2i.LEFT, Vector2i.RIGHT]:
		var off_pillar := await _bomb(PILLAR + side, Vector2.UP, slot, true)
		_expect(
			"gelo: soprada sem a coluna atrás (%d), ele cai e a parede não abre" % side.x,
			_fell and not off_pillar
		)
	var opened := await _bomb(PILLAR, Vector2.UP, slot, true)
	_expect("gelo: de costas na coluna, não cai e abre", opened and not _fell)
	_expect(
		"gelo: sobe pela ponte no vento até o baú",
		await _climb(PILLAR + Vector2i(0, -5), Vector2.RIGHT)
	)
	_expect("gelo: abre o baú", await _open_chest_above())
	_expect("gelo: desce de volta ao gelo", await _climb_down(PILLAR))
	_expect("gelo: volta pelo gelo à plataforma", await _walk(Vector2i(LANDING.x, PILLAR.y)))
	_expect("gelo: sobe à plataforma", await _walk(LANDING))


## Desce até a casa segurando para baixo e, no vento, para o lado de volta.
func _climb_down(cell: Vector2i) -> bool:
	var target := _center(cell)
	_fell = false
	for _i: int in 600:
		if _near(cell):
			break
		_release_all()
		var off := _player.global_position.x - target.x
		if target.y - _player.global_position.y > SLACK:
			Input.action_press(&"move_down")
		if off < -3.0:
			Input.action_press(&"move_right")
		elif off > 3.0:
			Input.action_press(&"move_left")
		await _watch(1)
	_release_all()
	return _near(cell) and not _fell
