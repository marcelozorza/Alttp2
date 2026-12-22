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
## vencidos=N abre o mundo com a dungeon de teste e os N primeiros capítulos
## vencidos. casa= põe o Giorgino numa casa do mapa. quadros= espera antes da
## foto. itens=1 dá todos os itens, botoes=FAN,FIRE põe itens nos botões Y, X
## e A, aperta=item_y,item_x segura esses botões depois de antes= quadros, e
## toca=pause,ui_down aperta e solta um de cada vez antes da foto. golpe=BLAST
## acerta com esse tipo de golpe (combat/hit.gd) tudo o que está a até
## alcance= casas do Giorgino. vida=0.4 deixa os chefes com essa fração da vida,
## para ver a fúria deles. tira=N salva N fotos em sequência, uma a cada
## passo= quadros de jogo.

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
	if _args.has("inteiro"):
		await _whole_map(path)
		return
	get_window().size = Stage.RENDER * int(_args.get("escala", "1"))
	var stage := (load("res://stage/stage.tscn") as PackedScene).instantiate() as Stage
	stage.first_scene = path
	get_tree().root.add_child(stage)
	await _frames(4)
	var player := get_tree().get_first_node_in_group("player") as Player
	if player and _args.has("itens"):
		player.restore(0x7ffffff, 12)
	if player and _args.has("casa"):
		var parts: PackedStringArray = (_args["casa"] as String).split(",")
		var cell := Vector2(float(parts[0]), float(parts[1]))
		player.global_position = (cell + Vector2(0.5, 0.75)) * ChapterMap.TILE
	if player and _args.has("olhar"):
		var sides := {"cima": Vector2.UP, "baixo": Vector2.DOWN, "lado": Vector2.RIGHT}
		player.facing = sides[_args["olhar"]]
	var tools: PackedStringArray = (_args.get("botoes", "") as String).split(",", false)
	for i: int in tools.size():
		Loadout.slots[Loadout.SLOTS[i]] = Item.Id[tools[i]]
	await _frames(int(_args.get("antes", "0")))
	if _args.has("vida"):
		for node: Node in stage.scene().find_children("*", "CharacterBody2D", true, false):
			if node is Boss:
				(node as Boss).health = ceili((node as Boss).max_health * float(_args["vida"]))
	for action: String in (_args.get("aperta", "") as String).split(",", false):
		Input.action_press(action)
	await _frames(int(_args.get("quadros", "90")))
	for action: String in (_args.get("toca", "") as String).split(",", false):
		for pressed: bool in [true, false]:
			var event := InputEventAction.new()
			event.action = action
			event.pressed = pressed
			Input.parse_input_event(event)
			await _frames(6)
	if player and _args.has("golpe"):
		_strike(stage.scene(), player, Hit.Kind[_args["golpe"]])
	if _args.has("tela"):
		_open_screen(stage.scene(), _args["tela"])
		await _frames(100)
	var count := int(_args.get("tira", "1"))
	for i: int in count:
		await RenderingServer.frame_post_draw
		var file := output if count == 1 else output.replace(".png", "_%02d.png" % i)
		get_window().get_texture().get_image().save_png(file)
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


func _strike(scene: Node, player: Player, kind: Hit.Kind) -> void:
	var reach := float(_args.get("alcance", "5")) * ChapterMap.TILE
	for target: Node in scene.find_children("*", "Node2D", true, false):
		var place: Vector2 = (target as Node2D).global_position
		if target == player or not target.has_method("take_hit"):
			continue
		if place.distance_to(player.global_position) <= reach:
			target.call("take_hit", 1, player.global_position.direction_to(place), kind)


func _open_screen(scene: Node, kind: String) -> void:
	var ending: EndScreen = scene.get_node("EndScreen")
	match kind:
		"fim":
			ending.show_results("12:34.56", "Cap. 1", "5 de 7")
		"vitoria":
			ending.show_victory("1:02:03", "12:34.56", "5 de 7", 0)
		"derrota":
			(scene.get("_player") as Player).died.emit()


## O mapa todo, sem palco, com a janela do tamanho dele.
func _whole_map(path: String) -> void:
	var scene: Node = (load(path) as PackedScene).instantiate()
	get_tree().root.add_child(scene)
	await _frames(3)
	var map: ChapterMap = scene.get("map")
	var size := Vector2(map.width, map.height) * ChapterMap.TILE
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
