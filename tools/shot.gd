extends Node
## Captura do jogo como o jogador vê, com o palco, em 960x540 ou na ampliação
## pedida. Roda com vídeo de mentira (xvfb), numa cópia do projeto:
##
##     xvfb-run -a godot --path . res://tools/shot.tscn -- saida.png chapter 1
##     ... -- saida.png chapter 1 casa=30,12 quadros=60 mapa=0
##     ... -- saida.png world casa=20,20
##     ... -- saida.png scene res://ui/title_screen.tscn
##     ... -- saida.png chapter 2 inteiro=1
##
## inteiro=1 mostra o mapa todo numa imagem só, sem o HUD (a tela do xvfb tem
## de ser maior que o mapa). tela=fim, vitoria ou derrota abre essa tela.
## vencidos=N abre o mundo com os N primeiros capítulos vencidos, e semente=N, uma
## partida do modo randomizado. casa= põe o Giorgino numa casa do mapa. quadros= espera
## antes da foto. itens=1 dá todos os itens, chaves=1 dá chaves pequenas, visitadas=8
## conta como vistas as oito primeiras salas da dungeon, para a tela de mapa,
## botoes=FAN,FIRE põe itens nos botões Y, X, A, L e R, aperta=item_y,item_x segura
## esses botões depois de antes= quadros e, com solta=, só por esse tanto, e
## toca=pause,ui_down aperta e solta um de cada vez antes da foto.
## golpe=BLAST,FIRE acerta em ordem com esses tipos de golpe (combat/hit.gd) tudo
## o que está a até alcance= casas do Giorgino. vida=0.4 deixa os chefes com essa fração da
## vida, para ver a fúria deles, e vida=0 vence chefes e inimigos, os dois
## também depois de antes=. so=armadillo manda para longe os inimigos que não
## são dessa cena, e perto=-1.5,0 põe o Giorgino a essa distância, em casas,
## do mais próximo que ficou.
## recorte=200,160 guarda só essa área da foto, em volta do inimigo ou chefe
## de so= mais perto do Giorgino, ou do próprio Giorgino sem so=.
## tira=N salva N fotos em sequência, uma a cada passo= quadros de jogo. Com
## golpe=, elas começam no tick do último golpe.

const FAR_AWAY := Vector2(-9000.0, -9000.0)
## Ticks até uma tela de fim terminar de chegar.
const SCREEN_WAIT := 240
## Ticks para um golpe passar antes do seguinte.
const BETWEEN_STRIKES := 24

var _args := {}


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_run.call_deferred()


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	for argument: String in args:
		if argument.contains("="):
			_args[argument.get_slice("=", 0)] = argument.get_slice("=", 1)
	var output: String = args[0]
	var path := Flow.OVERWORLD_SCENE
	match args[1]:
		"chapter":
			RunSettings.chapter = int(args[2])
			path = Flow.CHAPTER_SCENE
		"scene":
			path = args[2]
	if _args.has("vencidos"):
		Progress.start_new()
		Progress.chapters_done = (2 << int(_args["vencidos"])) - 1
	if _args.has("semente"):
		Progress.start_seed(int(_args["semente"]))
	if _args.has("inteiro"):
		await _whole_map(path)
		return
	get_window().size = Stage.RENDER * int(_args.get("escala", "1"))
	var stage := (load("res://stage/stage.tscn") as PackedScene).instantiate() as Stage
	stage.first_scene = path
	get_tree().root.add_child(stage)
	await _frames(4)
	var player := Player.find(get_tree())
	if player and _args.has("itens"):
		player.restore(0x7ffffff, 12)
	if player:
		player.keys = int(_args.get("chaves", "0"))
	if _args.has("visitadas"):
		_visit(stage.scene() as Chapter, int(_args["visitadas"]))
	if player and _args.has("casa"):
		player.global_position = (_pair("casa") + Vector2(0.5, 0.75)) * ChapterMap.TILE
	if player and _args.has("olhar"):
		var sides := {"cima": Vector2.UP, "baixo": Vector2.DOWN, "lado": Vector2.RIGHT}
		player.facing = sides[_args["olhar"]]
	if _args.has("so"):
		for node: Node in stage.scene().find_children("*", "CharacterBody2D", true, false):
			if node is Enemy and not node.scene_file_path.contains(_args["so"]):
				node.set("_home", FAR_AWAY)
				(node as Enemy).global_position = FAR_AWAY
	if player and _args.has("perto"):
		var subject_place := _subject(stage.scene(), player).global_position
		player.global_position = subject_place + _pair("perto") * ChapterMap.TILE
	var tools: PackedStringArray = (_args.get("botoes", "") as String).split(",", false)
	for i: int in tools.size():
		Loadout.slots[Loadout.SLOTS[i]] = Item.Id[tools[i]]
	await _frames(int(_args.get("antes", "0")))
	if _args.has("vida"):
		for node: Node in stage.scene().find_children("*", "CharacterBody2D", true, false):
			if node is Boss:
				(node as Boss).health = ceili((node as Boss).max_health * float(_args["vida"]))
				if (node as Boss).health == 0:
					node.call("_die")
			elif node is Enemy and float(_args["vida"]) == 0.0:
				var foe := node as Enemy
				node.call("_die", foe.global_position - player.global_position)
	for action: String in (_args.get("aperta", "") as String).split(",", false):
		Input.action_press(action)
	if _args.has("solta"):
		await _frames(int(_args["solta"]))
		for action: String in (_args.get("aperta", "") as String).split(",", false):
			Input.action_release(action)
	await _frames(int(_args.get("quadros", "90")))
	for action: String in (_args.get("toca", "") as String).split(",", false):
		for pressed: bool in [true, false]:
			var event := InputEventAction.new()
			event.action = action
			event.pressed = pressed
			Input.parse_input_event(event)
			await _frames(6)
	var count := int(_args.get("tira", "1"))
	var blows: PackedStringArray = (_args.get("golpe", "") as String).split(",", false)
	for index: int in blows.size():
		_strike(stage.scene(), player, Hit.Kind[blows[index]])
		# Numa tira, a primeira foto é a do tick do último golpe.
		if count == 1 or index < blows.size() - 1:
			await _frames(BETWEEN_STRIKES)
	if _args.has("tela"):
		_open_screen(stage.scene(), _args["tela"])
	if _args.has("tela") and count == 1:
		await _frames(SCREEN_WAIT)
	var subject: Node2D = null
	for i: int in count:
		await RenderingServer.frame_post_draw
		var file := output if count == 1 else output.replace(".png", "_%02d.png" % i)
		var photo := get_window().get_texture().get_image()
		if _args.has("recorte"):
			# Na troca de tela no meio da tira, o Giorgino de antes já saiu.
			if not is_instance_valid(subject):
				subject = _subject(stage.scene(), Player.find(get_tree()))
			photo = photo.get_region(_around(subject))
		photo.save_png(file)
		await _frames(int(_args.get("passo", "4")))
	print("FOTO: ", output)
	print(
		"PEDIDOS: ",
		RenderingServer.get_rendering_info(
			RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME
		),
		" TEXTURAS MB: ",
		(
			RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TEXTURE_MEM_USED)
			/ 1048576
		)
	)
	get_tree().quit()


func _visit(chapter: Chapter, amount: int) -> void:
	var rooms := chapter.rooms.all_of(chapter.map)
	rooms.reverse()
	for room: Rect2i in rooms:
		var middle := room.get_center()
		if chapter.rooms.visited.size() < amount and chapter.map.tile(middle) != " ":
			chapter.rooms.visited[room] = true


## Os dois números de uma opção, separados por vírgula.
func _pair(option: String) -> Vector2:
	var parts: PackedStringArray = (_args[option] as String).split(",")
	return Vector2(float(parts[0]), float(parts[1]))


## Quem fica no meio da foto recortada: o inimigo de so= mais perto do
## Giorgino, ou ele mesmo.
func _subject(scene: Node, player: Player) -> Node2D:
	var chosen: Node2D = player
	var nearest := INF
	for node: Node in scene.find_children("*", "CharacterBody2D", true, false):
		if not (_args.has("so") and node is Creature):
			continue
		var distance := (node as Node2D).global_position.distance_to(player.global_position)
		if distance < nearest and node.scene_file_path.contains(_args["so"]):
			nearest = distance
			chosen = node
	return chosen


## A área recortada, com os pés de quem está no meio dela a três quartos da
## altura.
func _around(subject: Node2D) -> Rect2i:
	var size := Vector2i(_pair("recorte"))
	var feet := subject.get_global_transform_with_canvas().origin * ArtTexture.DENSITY
	var corner := Vector2i(feet) - Vector2i(size.x / 2, size.y * 3 / 4)
	return Rect2i(corner.clamp(Vector2i.ZERO, Stage.RENDER - size), size)


func _strike(scene: Node, player: Player, kind: Hit.Kind) -> void:
	var reach := float(_args.get("alcance", "5")) * ChapterMap.TILE
	for target: Variant in scene.find_children("*", "Node2D", true, false):
		# Um golpe pode tirar da cena alguém que ainda está na lista.
		if not is_instance_valid(target) or target == player or not target.has_method("take_hit"):
			continue
		var place: Vector2 = (target as Node2D).global_position
		if place.distance_to(player.global_position) <= reach:
			target.call("take_hit", 1, player.global_position.direction_to(place), kind)


func _open_screen(scene: Node, kind: String) -> void:
	var ending: EndScreen = scene.get_node("EndScreen")
	match kind:
		"fim":
			ending.show_results("12:34.56", "5/7")
		"vitoria":
			ending.show_victory("1:02:03", "12:34.56", "5/7", 0)
		"derrota":
			(scene.get("_player") as Player).take_hit(99, Vector2.ZERO)


## O mapa todo, sem palco, com a janela do tamanho dele.
func _whole_map(path: String) -> void:
	var scene: Node = (load(path) as PackedScene).instantiate()
	get_tree().root.add_child(scene)
	await _frames(3)
	var map: ChapterMap = scene.get("map")
	var size := map.area().size
	var window := get_window()
	window.content_scale_mode = Window.CONTENT_SCALE_MODE_DISABLED
	window.size = Vector2i(size * ArtTexture.DENSITY)
	var camera := Camera2D.new()
	camera.position = size / 2.0
	camera.zoom = Vector2.ONE * ArtTexture.DENSITY
	scene.add_child(camera)
	camera.make_current()
	for child: Node in scene.get_children():
		if child is CanvasLayer:
			(child as CanvasLayer).visible = false
	await _frames(20)
	await RenderingServer.frame_post_draw
	window.get_texture().get_image().save_png(OS.get_cmdline_user_args()[0])
	print("FOTO: ", OS.get_cmdline_user_args()[0])
	get_tree().quit()


func _frames(count: int) -> void:
	for _i: int in count:
		await get_tree().physics_frame
