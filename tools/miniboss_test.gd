extends PlayTest
## Teste do miniboss, o chefe que guarda uma sala no meio da dungeon (world/chapter/chapter.gd),
## rodado pelo Godot sem tela junto com o teste de fumaça (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/miniboss_test.tscn
##
## Na jaula do Castelo final, confere que as portas vermelhas se fecham atrás do Giorgino, que só
## abrem com o cão de três cabeças vencido e no fim da queda dele, que não sai relíquia e a
## dungeon não acaba, que a música da dungeon volta, e que ele não volta para quem sai e entra de
## novo, com a dungeon guardada. Quem foi derrotado por ele o encontra inteiro. Cada conferência
## imprime uma linha, e a última diz quantas falharam. Não muda nada no projeto.

const CHAPTER := 8
## Quadros que cobrem a troca de cena, com o escurecer da tela.
const CHANGE := 70
const SHUTTER := ChapterMap.Block.SHUTTER
const TREASURE := ["L", "G"]

var _lair := Rect2i()


func _run() -> void:
	# O teste fica de fora das trocas de cena.
	get_tree().current_scene = null
	Progress.start_new()
	await _enter()
	_lair = _chapter.rooms.home_of(_guard())
	_check_place()
	await _check_lock()
	await _check_return(false)
	await _check_lock()
	await _check_defeat()
	await _check_return(true)
	await _finish_checks("MINIBOSS")


func _enter() -> void:
	RunSettings.chapter = CHAPTER
	Flow.open(get_tree(), Flow.CHAPTER_SCENE)
	await _frames(CHANGE)
	_chapter = Chapter.find(get_tree())
	_player = _chapter.player()
	_player.invulnerable = true


## O chefe que não é o da dungeon, ou null.
func _guard() -> Boss:
	for boss: Boss in _in_chapter(Boss):
		if not boss is IronKing:
			return boss
	return null


## Ele guarda o tesouro: sem passar pela sala dele não se chega à chave grande nem à espada.
func _check_place() -> void:
	var data := _chapter.data
	var walled := data.rows.duplicate()
	for cell: Vector2i in ChapterMap.cells_in(_lair):
		walled[cell.y][cell.x] = "#"
	var bypass := ChapterData.load_number(CHAPTER)
	bypass.rows = walled
	var logic := ChapterLogic.new(bypass)
	var tools := Item.bits(data.starting_tools)
	_expect("sem a sala dele, o castelo não é vencível", not logic.is_beatable(data.items, tools))
	_expect("o rei e ele são dois", _find(IronKing) != null and _guard() != null)


## Pela porta do oeste, a do cofre.
func _check_lock() -> void:
	_expect("portas abertas antes", _doors_are(_lair, SHUTTER))
	await _go(_lair.position + Vector2i(-2, 6), Vector2.RIGHT)
	var guard := _guard()
	_expect("de fora, ele nem aparece", not guard.visible)
	await _run_through([Vector2(_lair.position) + Vector2(4.5, 6.0)])
	await _frames(4)
	_expect("ele acorda, com a música de chefe", guard.visible and _song() == guard.music)
	_expect("portas fechadas", _doors_are(_lair, SHUTTER, false))
	_expect("com a vida cheia", guard.health == guard.max_health)


func _song() -> StringName:
	return Music.get("_track")


func _check_defeat() -> void:
	var guard := _guard()
	await _beat(guard)
	_expect("ele cai", guard.is_dead())
	_expect("a porta espera a queda dele", _doors_are(_lair, SHUTTER, false))
	_expect("a música da dungeon volta", _song() != guard.music)
	await _frames(BossFall.LAST_BLAST + 90)
	_expect("portas abertas", _doors_are(_lair, SHUTTER))
	_expect("sem relíquia, e a dungeon continua", _find(Relic) == null and not _chapter.finished)
	_expect("o rei continua no trono", not (_find(IronKing) as IronKing).is_dead())
	var south := Vector2(_lair.position) + Vector2(10.0, 0.0)
	await _run_through([south + Vector2(0.0, 17.0), south + Vector2(0.0, 22.0)])
	_expect("a porta do tesouro deixa passar", not _lair.has_point(_here()))
	for location: String in TREASURE:
		_expect("o baú %s está no tesouro" % location, _chapter.map.find(location) in _treasure())


func _treasure() -> Array[Vector2i]:
	return ChapterMap.cells_in(_chapter.rooms.current)


## Sai da dungeon e volta, com ela guardada.
func _check_return(beaten: bool) -> void:
	Flow.leave_chapter(get_tree())
	await _frames(CHANGE)
	await _enter()
	if beaten:
		_expect("vencido, ele não volta", _guard() == null)
		_expect("e as portas ficam abertas", _doors_are(_lair, SHUTTER))
		await _go(_lair.position + Vector2i(6, 6))
		await _frames(30)
		_expect("também com o Giorgino lá dentro", _doors_are(_lair, SHUTTER))
	else:
		_expect("quem sai no meio da luta o encontra de novo", _guard() != null)
