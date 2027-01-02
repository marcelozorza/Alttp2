extends PlayTest
## Quantos lugares da placa de vídeo cada tela ocupa (tools/slots.gd), rodado pelo Godot sem
## tela junto com o teste de fumaça (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/slots_test.tscn
##
## No décimo primeiro exe, o canil parado ocupava 208 dos 256, e uma bomba, a gosma ou a
## dungeon que recomeça depois da morte passavam da conta: o Giorgino, os inimigos, os guizos e
## as cercas ficavam só com o contorno. Aqui se conta cada tela parada, com todas as cercas da
## dungeon clareando de uma vez, e na troca de uma tela por outra.

const STAGE := "res://stage/stage.tscn"
## Ticks do clarão da cerca em que se conta.
const GLOW := 3

var _stage: Stage


func _run() -> void:
	_check_reader()
	_stage = (load(STAGE) as PackedScene).instantiate() as Stage
	get_tree().root.add_child(_stage)
	await _frames(REST)
	Progress.start_new()
	for scene: String in [Flow.OVERWORLD_SCENE, Flow.HOME_SCENE]:
		await _enter(scene)
		_expect_room("%s parado" % scene.get_file(), Slots.AT_REST)
	for number: int in ChapterData.SOURCES.size() + 1:
		RunSettings.chapter = number
		await _enter(Flow.CHAPTER_SCENE)
		_expect_room("dungeon %d parada" % number, Slots.AT_REST)
		await _check_fences(number)
	await _finish_checks("LUGARES")


## O próprio contador, com os dois jeitos do mesmo corpo.
func _check_reader() -> void:
	_expect("o corpo que pisca ocupa lugar", Slots.takes(Lighting.BODY.shader))
	_expect("a estaca parada não ocupa lugar", not Slots.takes(Lighting.STILL.shader))
	_expect("a folha da porta não ocupa lugar", not Slots.takes(Lighting.BUILT.shader))


## Abre outra tela. A velha tem de sair da memória antes de a nova entrar: juntas, as duas
## ocupam o dobro.
func _enter(scene: String) -> void:
	var old := _stage.scene().get_instance_id()
	var together := [false]
	var look := func(_new: Node) -> void: together[0] = together[0] or is_instance_id_valid(old)
	_stage._viewport.child_entered_tree.connect(look)
	Flow.open(get_tree(), scene)
	while _stage._switching:
		await _frames(1)
	_stage._viewport.child_entered_tree.disconnect(look)
	_expect("%s entra depois de a outra tela sair da memória" % scene.get_file(), not together[0])
	await _frames(REST)
	_chapter = Chapter.find(get_tree())


## Um guizo muda as cercas da dungeon inteira. Só as da tela clareiam.
func _check_fences(number: int) -> void:
	var doors := _in_chapter(SwitchDoor)
	if doors.is_empty():
		return
	for door: SwitchDoor in doors:
		door.set_open(not door.open)
	await _frames(GLOW)
	_expect_room("dungeon %d com todas as cercas andando" % number, Slots.AT_REST)


func _expect_room(what: String, most: int) -> void:
	var used := Slots.used(get_tree().root)
	_expect("%s, %d lugares de %d" % [what, used, most], used <= most)
