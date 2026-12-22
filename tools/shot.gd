extends Node
## Captura do jogo como o jogador vê, com o palco, em 960x540 ou na ampliação
## pedida. Roda com vídeo de mentira (xvfb), numa cópia do projeto:
##
##     xvfb-run -a godot --path . res://tools/shot.tscn -- saida.png chapter 1
##     ... -- saida.png chapter 1 casa=30,12 quadros=60 mapa=0
##     ... -- saida.png world casa=20,20
##     ... -- saida.png scene res://ui/title_screen.tscn
##
## casa= põe o Giorgino numa casa do mapa. quadros= espera antes da foto.
## itens=1 dá todos os itens, botoes=FAN,FIRE põe itens nos botões Y, X e A, e
## aperta=item_y,item_x segura esses botões. tira=N salva N fotos em sequência, uma por
## quadro de jogo a cada passo= quadros.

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
	for action: String in (_args.get("aperta", "") as String).split(",", false):
		Input.action_press(action)
	await _frames(int(_args.get("quadros", "90")))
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


func _frames(count: int) -> void:
	for _i: int in count:
		await get_tree().physics_frame
