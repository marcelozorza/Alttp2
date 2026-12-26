extends PlayTest
## O caixote com osso (objects/bone_crate.gd) nas nove dungeons, rodado pelo Godot sem tela
## junto com o teste de fumaça (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/crate_test.tscn
##
## Em cada um: não sai do lugar com empurrão, um golpe de espada o quebra, há sempre um osso
## dentro, e o osso cura. Qualquer outro golpe também o quebra, e o frisbee traz o osso. Que
## ele fica quebrado depois da derrota e da saída de uma semente é com tools/return_test.gd.

## Quantas salas, em cem, têm um: perto de três em dez, o pedido de Marcelo.
const LEAST := 25
const MOST := 40
## Ticks até o osso cair no chão, e os do empurrão.
const LANDS := 40
const PUSH := 45
## Quanto ele pode sair do lugar do caixote sem que algo o tenha empurrado dali.
const NEAR := 16.0
const KINDS: Array[Hit.Kind] = [Hit.Kind.FIRE, Hit.Kind.BLAST, Hit.Kind.SHOCKWAVE]

var _broken := 0


func _run() -> void:
	for number: int in range(0, ChapterData.count() + 1):
		RunSettings.chapter = number
		await _open_chapter(ChapterData.load_number(number))
		await _check_dungeon("dungeon %d" % number)
		_chapter.queue_free()
		await _frames(2)
	_expect("caixotes quebrados: %d" % _broken, _broken > 0)
	await _finish_checks("CAIXOTES")


func _check_dungeon(what: String) -> void:
	_remove_enemies()
	_player.invulnerable = true
	var crates := _chapter.crates()
	var rooms := _chapter.rooms.all_of(_chapter.map).size()
	var share := crates.size() * 100 / rooms
	_expect(
		"%s: %d caixotes em %d salas" % [what, crates.size(), rooms],
		share >= LEAST and share <= MOST
	)
	for index: int in crates.size():
		var cell := crates[index].cell()
		var side := (
			Vector2i.RIGHT if _chapter.map.is_clear(cell + Vector2i.RIGHT) else Vector2i.LEFT
		)
		await _go(cell + side, Vector2(-side))
		if index == 0:
			await _check_push("%s, %s" % [what, cell], crates[0], side)
		if index == 1:
			await _check_frisbee("%s, %s" % [what, cell], crates[index])
		else:
			await _check_hit("%s, %s" % [what, cell], crates[index], index)


func _check_push(what: String, crate: BoneCrate, side: Vector2i) -> void:
	var before := crate.global_position
	await _hold(&"move_left" if side == Vector2i.RIGHT else &"move_right", PUSH)
	_expect("%s: não sai do lugar" % what, crate.global_position == before)
	_expect("%s: não deixa passar" % what, _here() != crate.cell())


## O primeiro de cada dungeon cai com a espada, pelo botão, e os outros, com cada golpe.
func _check_hit(what: String, crate: BoneCrate, index: int) -> void:
	var cell := crate.cell()
	var at := crate.global_position
	_player.health = 1
	if index == 0:
		await _hold(&"attack", 2)
		await _frames(12)
	else:
		crate.take_hit(1, Vector2.UP, KINDS[index % KINDS.size()])
		await _frames(1)
	_expect("%s: um golpe quebra" % what, not is_instance_valid(crate))
	_expect("%s: não conta mais" % what, not _chapter.crates().any(_is_at.bind(cell)))
	var bones := _in_chapter(BoneDrop)
	_expect("%s: há um osso dentro" % what, bones.size() == 1)
	if bones.is_empty():
		return
	var heals: int = (bones[0] as BoneDrop).heal_amount
	_expect("%s: o osso cai no lugar dele" % what, (bones[0] as BoneDrop).position == at)
	await _frames(LANDS)
	_player.health = 1
	_player.global_position = at
	await _frames(4)
	_expect("%s: o osso cura %d" % [what, heals], _player.health == 1 + heals)
	_expect("%s: a casa fica livre" % what, _player.global_position.distance_to(at) < NEAR)
	_broken += 1


## O frisbee quebra o caixote e volta com o osso.
func _check_frisbee(what: String, crate: BoneCrate) -> void:
	var stand := _player.global_position
	_player.health = 1
	Boomerang.throw_from(_player)
	await _frames(LANDS)
	_expect("%s: o frisbee quebra" % what, not is_instance_valid(crate))
	_expect("%s: e traz o osso" % what, _player.health > 1 and _in_chapter(BoneDrop).is_empty())
	_expect("%s: sem ele sair do lugar" % what, _player.global_position.distance_to(stand) < 1.0)
	_broken += 1


func _is_at(crate: BoneCrate, cell: Vector2i) -> bool:
	return crate.cell() == cell
