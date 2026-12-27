extends PlayTest
## Teste das portas da sala do chefe (world/chapter/chapter.gd), rodado pelo Godot sem tela junto
## com o teste de fumaça (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/boss_doors_test.tscn
##
## Nas nove dungeons, confere que cada entrada da sala do chefe tem uma porta vermelha, que ela
## espera o Giorgino passar por inteiro, sem o prender no vão, que ela o segura lá dentro durante
## a luta e que só abre com o chefe vencido, no fim da queda dele. Quem é tirado da sala no meio
## da luta a encontra aberta, com o chefe inteiro. Cada conferência imprime uma linha, e a última
## diz quantas falharam. Não muda nada no projeto.

const CHAPTERS := 9
const SHUTTER := ChapterMap.Block.SHUTTER
## Quantas casas para fora e para dentro do vão ele anda.
const OUTSIDE := 2.0
const INSIDE := 3.0
## Ticks que ele empurra a porta fechada.
const PUSH := 45

var _lair := Rect2i()
var _name := ""


func _run() -> void:
	for number: int in CHAPTERS:
		RunSettings.chapter = number
		await _open_chapter(ChapterData.load_number(number))
		_name = ChapterData.name_of(number)
		_player.invulnerable = true
		# Quem não tem o que fere o chefe não fica preso com ele (tools/gorilla_test.gd).
		_player.restore(Item.bits(_chapter.data.goal_tools), _player.max_health_cap)
		_remove_enemies()
		_lair = _chapter.rooms.home_of(_dungeon_boss())
		var doorways := _chapter.rooms.doorways(_chapter.map, _lair)
		var doors := _chapter.mechanisms.doors_of(_lair, SHUTTER)
		_say("toda entrada tem porta", doorways.size() > 0 and doors.size() == doorways.size())
		for doorway: Rect2i in doorways:
			await _check_way(doorway)
		await _check_leaving(doorways[0])
		await _check_defeat(doorways[0])
		_chapter.queue_free()
		await _frames(4)
	await _finish_checks("PORTAS DO CHEFE")


func _say(what: String, passed: bool) -> void:
	_expect("%s: %s" % [_name, what], passed)


## O meio do vão, em casas.
func _middle(doorway: Rect2i) -> Vector2:
	return Vector2(doorway.position) + Vector2(doorway.size) / 2.0


## Para onde se anda ao entrar por ele.
func _inward(doorway: Rect2i) -> Vector2:
	if doorway.size.x > doorway.size.y:
		return Vector2.DOWN if doorway.position.y == _lair.position.y else Vector2.UP
	return Vector2.RIGHT if doorway.position.x == _lair.position.x else Vector2.LEFT


## Entra andando, para no vão, entra de vez e tenta sair.
func _check_way(doorway: Rect2i) -> void:
	var middle := _middle(doorway)
	var inward := _inward(doorway)
	await _place((middle - inward * OUTSIDE) * TILE, inward)
	_say("a porta espera aberta", _doors_are(_lair, SHUTTER))
	await _run_through([middle])
	await _frames(PUSH)
	_say("no vão, ela segue aberta", _doors_are(_lair, SHUTTER))
	var steps := await _run_through([middle + inward * INSIDE], 120)
	await _frames(4)
	_say("lá dentro, ela se fecha", steps < 120 and _doors_are(_lair, SHUTTER, false))
	_say("e a luta começou", _dungeon_boss().visible)
	await _run_through([middle - inward * OUTSIDE], PUSH)
	_say("ninguém sai durante a luta", _lair.grow(-1).has_point(_here()))


## Fora da sala, como quem volta ao mundo ou morre, a porta abre e o chefe se refaz.
func _check_leaving(doorway: Rect2i) -> void:
	var boss := _dungeon_boss()
	boss.health -= 1
	await _place((_middle(doorway) - _inward(doorway) * OUTSIDE) * TILE)
	_say("de fora, ela está aberta", _doors_are(_lair, SHUTTER))
	_say("e o chefe está inteiro", boss.health == boss.max_health)


func _check_defeat(doorway: Rect2i) -> void:
	var middle := _middle(doorway)
	var inward := _inward(doorway)
	await _run_through([middle + inward * INSIDE], 120)
	await _frames(4)
	_say("de volta, ela se fecha de novo", _doors_are(_lair, SHUTTER, false))
	await _beat(_dungeon_boss())
	await _frames(4)
	_say("ela espera a queda dele", _doors_are(_lair, SHUTTER, false))
	await _frames(GameMath.ticks(BossFall.TIME) + 4)
	_say("vencido ele, ela abre", _doors_are(_lair, SHUTTER))
	await _place((middle + inward * INSIDE) * TILE)
	await _run_through([middle - inward * OUTSIDE], 120)
	_say("e deixa passar", not _lair.has_point(_here()))
