extends PlayTest
## Teste do chão que machuca (mechanics/hurt_floor.gd), rodado pelo Godot sem tela, junto com o
## teste de fumaça (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/hurt_floor_test.tscn
##
## Abre a bancada tools/bench/hurt_bench_data.gd, que não faz parte do jogo, e anda pelos botões,
## como o jogador faria. Cada conferência imprime uma linha, as linhas com dois espaços são
## medidas, e a última linha diz quantas falharam. Não muda nada no projeto.

const BENCH := "res://tools/bench/hurt_bench_data.gd"
const SPRING_BUTTON := &"item_a"

## Os sons que começaram a tocar, pela ordem.
var _heard: Array[StringName] = []


func _physics_process(_delta: float) -> void:
	for voice: Node in Sfx.get_children():
		if voice.get("tick") == Engine.get_physics_frames() - 1:
			_heard.append(voice.get("sound"))


func _run() -> void:
	Loadout.assign(SPRING_BUTTON, Item.Id.SPRING)
	await _open_bench(BENCH)
	var hurt := _find(HurtFloor) as HurtFloor
	_expect("a bancada abre com o chão que machuca", hurt != null)
	if not hurt:
		await _finish_checks("CHÃO QUE MACHUCA")
		return
	_expect("pregos na pedra e espinheiro nas ruínas", _kinds(hurt))
	await _check_walk()
	await _check_jump()
	await _check_wind()
	await _check_fall()
	await _finish_checks("CHÃO QUE MACHUCA")


## Os desenhos de cada trecho, pelo tipo do tema.
func _kinds(hurt: HurtFloor) -> bool:
	var briar := HurtFloor.kind_of(_chapter.theme_of(Vector2i(25, 4)).name)
	var nails := HurtFloor.kind_of(_chapter.theme_of(Vector2i(8, 4)).name)
	return briar == &"briar" and nails == &"nails" and hurt.hurts(Vector2i(25, 4))


## Atravessar as quatro casas andando tira vida, mas não toda: a invencibilidade dá o passo.
func _check_walk() -> void:
	await _go(Vector2i(6, 5), Vector2.RIGHT)
	var health := _player.health
	_heard.clear()
	await _hold(&"move_right", 60)
	var lost := health - _player.health
	print("  pregos: %d de vida a atravessar 4 casas andando" % lost)
	_expect("pregos: atravessa-se andando", _here().x >= 12)
	_expect("pregos: quem atravessa perde vida", lost >= 1)
	_expect("pregos: mas não morre de uma vez", lost <= 3)
	_expect("pregos: cada pisada que fere tine", _heard.count(&"nail_prick") == lost)
	await _go(Vector2i(22, 4), Vector2.RIGHT)
	health = _player.health
	_heard.clear()
	await _hold(&"move_right", 30)
	_expect("espinheiro: quem atravessa perde vida", _player.health < health)
	_expect(
		"espinheiro: estala, e não tine",
		_heard.has(&"thorn_prick") and not _heard.has(&"nail_prick")
	)


## No ar não fere.
func _check_jump() -> void:
	await _go(Vector2i(7, 3), Vector2.RIGHT)
	var health := _player.health
	_player.take_hit(0, Vector2.ZERO)
	await _frames(1)
	_tap([SPRING_BUTTON, &"move_right"])
	await _hold(&"move_right", 8)
	_expect(
		"pregos: no meio do pulo, por cima deles, não fere",
		_player.is_floating() and _player.health == health
	)
	await _frames(60)


## O vento do ventilador joga o Giorgino em cima dos pregos.
func _check_wind() -> void:
	await _go(Vector2i(3, 7))
	var health := _player.health
	await _frames(90)
	_expect("vento: leva o Giorgino aos pregos e fere", _player.health < health)


## Quem cai no buraco logo depois dos pregos não volta em cima deles.
func _check_fall() -> void:
	await _go(Vector2i(7, 4), Vector2.RIGHT)
	await _hold(&"move_right", 60)
	var fell := false
	var back := false
	for i: int in 180:
		await _frames(1)
		fell = fell or _falling()
		if fell and not _falling():
			back = true
			break
	await _frames(30)
	print("  buraco: voltou à casa %s" % _here())
	_expect("buraco: volta fora dos pregos", back and _here().x == 7)
