extends "res://tools/return_test.gd"
## O botão da pausa que zera a dungeon (ui/reset_button.gd), nas oito, rodado pelo Godot sem
## tela junto com o teste de fumaça (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/reset_test.tscn
##
## Cada dungeon é aberta numa partida com todas as anteriores vencidas. Zerada pela metade, e
## outra vez já vencida e com a seguinte resolvida, ela volta a ser a que ele achou da primeira
## vez, com o Giorgino na porta e só com o que veio das outras, também depois de salvar, fechar o
## jogo e continuar, e se resolve outra vez igual. Nenhuma entrada do mundo se fecha.

## A vida de cada coração e o teto dela (player/player.gd).
const HEART := 2
const MOST_HEALTH := 24


func _run() -> void:
	get_tree().current_scene = null
	for number: int in range(1, ChapterData.count() + 1):
		await _check_reset(number)
	await _check_seed_reset()
	await _check_outside()
	await _finish_checks("RESET")


func _check_reset(number: int) -> void:
	await _leave()
	Progress.start_new()
	for other: int in range(1, number):
		await _visit(other)
	await _enter(number)
	var what := "%s, zerada" % _name()
	var start := _player.global_position
	var fresh := _portrait()
	var had := _baggage()
	await _solve(2)
	await _reset()
	_compare("%s pela metade" % what, fresh)
	_expect("%s pela metade: com o que ele tinha" % what, _baggage() == had)
	await _solve(1)
	var solved := _portrait()
	Progress.record_chapter(number, _player, _chapter.chests())
	await _leave()
	if number < ChapterData.count():
		await _visit(number + 1)
		_add_finds(number + 1, [fresh, had, solved])
		had["baús das outras"][number + 1] = Progress.opened[number + 1].duplicate()
		had["dungeons"][number + 1] = Progress.dungeons[number + 1].duplicate(true)
	var doors := _open_doors()
	await _enter(number)
	await _reset()
	_compare("%s depois de vencida" % what, fresh)
	_expect("%s: com o que veio das outras" % what, _baggage() == had)
	_expect("%s: ele está na porta" % what, _player.global_position.distance_to(start) < 2.0)
	_expect("%s: não conta mais como vencida" % what, not Progress.is_done(number))
	_expect("%s: o chefe está lá" % what, _dungeon_boss() != null)
	_expect("%s: nenhuma entrada do mundo se fecha" % what, _open_doors() == doors)
	await _save_and_resume()
	_compare("%s, salva e retomada" % what, fresh)
	_expect("%s, salva e retomada: com o que veio das outras" % what, _baggage() == had)
	_expect("%s, salva e retomada: as mesmas entradas" % what, _open_doors() == doors)
	await _solve(1)
	_compare("%s e resolvida outra vez" % what, solved)


## Resolve e vence outra dungeon.
func _visit(number: int) -> void:
	await _enter(number)
	await _solve(1)
	Progress.record_chapter(number, _player, _chapter.chests())
	await _leave()


## Soma ao que se espera os itens e os corações achados numa dungeon.
func _add_finds(number: int, expected: Array[Dictionary]) -> void:
	var finds: Array = Progress.opened[number].values()
	var tools := finds.filter(func(item: int) -> bool: return item != Item.Id.HEART)
	for shot: Dictionary in expected:
		shot["itens"] |= Item.bits(tools)
		shot["vida máxima"] += finds.count(Item.Id.HEART) * HEART
		shot["vida máxima"] = mini(shot["vida máxima"], MOST_HEALTH)


## O que ele leva, fora o que está dentro da dungeon.
func _baggage() -> Dictionary:
	return {
		"itens": Progress.tools,
		"vida máxima": Progress.max_health,
		"baús das outras": Progress.opened.duplicate(true),
		"dungeons": Progress.dungeons.duplicate(true),
	}


func _open_doors() -> Array:
	return range(1, ChapterData.count() + 1).filter(Progress.is_open)


## Abre a pausa, aperta o botão, que pergunta, e aperta outra vez.
func _reset() -> void:
	await _settle()
	var what := _name()
	await _key(KEY_ESCAPE)
	await _frames(2)
	var name_of := ChapterData.name_of(_chapter_number())
	var numeral := name_of.get_slice(" ", 0)
	var button: Button = null
	for found: Button in get_tree().root.find_children("*", "Button", true, false):
		if found.text in ["Resetar " + name_of, "Resetar " + numeral]:
			button = found
	_expect("%s: a pausa oferece zerar" % what, button != null and button.is_visible_in_tree())
	button.grab_focus()
	button.pressed.emit()
	await _frames(2)
	_expect("%s: antes, pergunta" % what, button.text == ResetButton.ASKING)
	button.release_focus()
	_expect("%s: sair do botão desiste" % what, button.text != ResetButton.ASKING)
	button.pressed.emit()
	button.pressed.emit()
	await _frames(CHANGE)
	_expect("%s: o jogo segue" % what, not get_tree().paused)
	_chapter = Chapter.find(get_tree())
	_player = _chapter.player()
	_player.invulnerable = true


## Numa semente, o par de ferramenta e melhoria se conta como ao abrir os baús.
func _check_seed_reset() -> void:
	await _begin(SEED)
	await _enter(1)
	await _solve(1)
	await _leave()
	await _enter(2)
	var fresh := _portrait()
	var had := _baggage()
	await _solve(1)
	await _reset()
	_compare("semente zerada", fresh)
	_expect("semente zerada: com o que ele tinha", _baggage() == had)


## No mundo e no treino não há o que zerar.
func _check_outside() -> void:
	await _leave()
	await _key(KEY_ESCAPE)
	_expect("no mundo, a pausa não oferece zerar", not _offers_reset())
	await _key(KEY_ESCAPE)
	Progress.active = false
	await _enter(1)
	await _key(KEY_ESCAPE)
	_expect("no treino, também não", not _offers_reset())
	await _key(KEY_ESCAPE)


func _offers_reset() -> bool:
	return get_tree().root.find_children("*", "Button", true, false).any(
		func(button: Button) -> bool: return button.text.begins_with("Resetar")
	)
