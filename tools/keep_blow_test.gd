extends PlayTest
## A sala do sopro do Castelo final (VIII): a parede rachada no fim de uma ponte cruzada pelo
## vento. Rodado pelo Godot sem tela:
##
##     godot --headless --fixed-fps 60 --path . res://tools/keep_blow_test.tscn
##
## Joga só pelos botões: a bomba no X e a ventarola no A. Solta ou chutada, o vento a leva
## para o buraco. De costas na escora, no gelo, o sopro a leva reta até a parede. A última
## linha diz quantas conferências falharam. Não muda nada no projeto.

const BOMB_BUTTON := &"item_x"
const FAN_BUTTON := &"item_a"
## Quadros de espera que cobrem o descanso do sopro mais longo.
const RELOAD := 70
## A vaga da parede rachada e a casa de gelo em linha com a ponte, de costas na escora.
const SLOT := "3"
const ICE_SPOT := Vector2i(14, 63)
## A primeira casa da ponte, já no vento.
const BRIDGE := Vector2i(14, 64)


func _run() -> void:
	Loadout.assign(BOMB_BUTTON, Item.Id.BOMB)
	Loadout.assign(FAN_BUTTON, Item.Id.FAN)
	await _open_chapter(ChapterData.load_number(8))
	_remove_enemies()
	_player.invulnerable = true
	_player.belt.max_bombs = 1
	_expect("a vaga da sala do sopro existe", _chapter.obstacle_at(SLOT) != null)
	await _stand(BRIDGE, Vector2.DOWN)
	await _follow(await _drop())
	_expect("solta na ponte: o vento leva a bomba, a parede não abre", _closed())
	await _stand(ICE_SPOT, Vector2.DOWN)
	var bomb := await _drop()
	await _frames(6)
	await _hold(&"attack", 2)
	await _follow(bomb)
	_expect("chutada do gelo: o vento leva a bomba, a parede não abre", _closed())
	await _stand(ICE_SPOT, Vector2.DOWN)
	var from := _player.global_position
	await _follow(await _drop(), [FAN_BUTTON])
	_expect("soprada de costas na escora: a parede abre", not _closed())
	_expect("de costas na escora, o Giorgino não cai", not _falling())
	print("  o Giorgino recuou %.1f px" % from.distance_to(_player.global_position))
	await _finish_checks("SALA DO SOPRO")


func _closed() -> bool:
	return not _chapter.block_cleared(SLOT)


## Põe o personagem no meio de uma casa, virado para facing, com o sopro descansado.
func _stand(cell: Vector2i, facing: Vector2) -> void:
	await _place(_center(cell), facing, RELOAD)


## Solta a bomba e devolve ela.
func _drop() -> Bomb:
	while _player.belt.charges_left(Item.Id.BOMB) < 1:
		await _frames(1)
	await _hold(BOMB_BUTTON, 2)
	return get_tree().get_first_node_in_group("bombs") as Bomb


## Acompanha a bomba até ela sumir, com os botões de held apertados.
func _follow(bomb: Bomb, held: Array[StringName] = []) -> void:
	for action: StringName in held:
		Input.action_press(action)
	while is_instance_valid(bomb) and bomb.is_in_group("bombs"):
		await _frames(1)
	_release_all()
	await _frames(30)
