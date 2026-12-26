extends Node2D
## O mundo de chegada, que liga os capítulos: a baixada do início, com as
## placas de mensagem no chão e a colina da dungeon de teste, e o planalto,
## com a entrada de cada dungeon. O mapa fica em
## world_layout.gd, gerado com o desenho, e a câmera segue o personagem pelo
## mapa inteiro, presa às bordas dele. Desde 2026-12-09 o mundo não tem
## inimigos, mas uma letra de inimigo no mapa ainda põe um, que não volta
## depois de derrotado até o personagem sair e voltar ao mundo.
##
## Cada entrada abre quando o capítulo anterior foi vencido, e a de um capítulo
## vencido fica com o medalhão de ouro e a luz acesa. Ao voltar de um capítulo, o
## personagem aparece na entrada dele, e ao continuar uma partida salva, onde
## estava ao salvar.

const SOLID := "#~o"
## O barranco no mapa, com esta altura em casas.
const CLIFF := "^"
const CLIFF_HEIGHT := 2
const PLAYER_SCENE := preload("res://player/player.tscn")

var map: ChapterMap

var _player: Player
var _entrances: Array[DungeonEntrance] = []
var _plates: Array[MessagePlate] = []

@onready var _plate_layer: Node2D = $Plates
@onready var _walls: StaticBody2D = $Walls
@onready var _objects: Node2D = $Objects
@onready var _camera: Camera2D = $Camera
@onready var _scenery: Scenery = $Scenery


func _ready() -> void:
	Music.play(&"overworld")
	map = ChapterMap.new(WorldLayout.MAP, {})
	_scenery.plant(_objects)
	($CastShadows as CastShadows).on_land(Scenery.SHADE, map.area())
	Progress.practice = false
	MapWalls.build(
		map.cells.filter(func(cell: Vector2i) -> bool: return SOLID.contains(map.tile(cell))),
		_walls
	)
	_build_cliff()
	_build_cells()
	_build_plates()
	_player.restore(Progress.tools, Progress.max_health)
	_place_player()
	_camera.make_current()
	_camera.position = CameraFollow.centered(_player.global_position, map.area())
	_camera.reset_smoothing()


func _physics_process(_delta: float) -> void:
	if Progress.active:
		Progress.run_ticks += 1
	_camera.position = CameraFollow.pushed(_camera.position, _player.global_position, map.area())


## O barranco é um degrau de cada lado da escada: desce-se dele em qualquer casa, e com a
## mola forte se sobe.
func _build_cliff() -> void:
	var brink := map.find_all(CLIFF).filter(
		func(cell: Vector2i) -> bool: return map.tile(cell + Vector2i.UP) != CLIFF
	)
	for run: Rect2i in ChapterMap.runs_of(brink):
		var cliff := Cliff.new()
		run.size.y = CLIFF_HEIGHT
		cliff.position = ChapterMap.pixels_of(run).position
		cliff.size = ChapterMap.pixels_of(run).size
		add_child(cliff)


func _build_cells() -> void:
	var entrances := {}
	for cell: Vector2i in map.cells:
		var character := map.tile(cell)
		if character == "@":
			_player = PLAYER_SCENE.instantiate() as Player
			_player.position = ChapterMap.center_of(cell)
			_objects.add_child(_player)
		elif character.is_valid_int() and not entrances.has(character):
			entrances[character] = cell
		elif MapLegend.ENEMIES.has(character):
			_add_enemy(MapLegend.ENEMIES[character], cell)
	for character: String in entrances:
		_add_entrance(int(character), entrances[character])


## Placas de mensagem, numa camada abaixo dos objetos. A caixa de texto de
## cada uma fica presa ao mapa inteiro, porque o mundo não se divide em salas.
func _build_plates() -> void:
	if not RunSettings.hints:
		return
	for entry: Array in OverworldData.MESSAGES:
		var plate := MessagePlate.new()
		plate.position = (entry[0] as Vector2) * ChapterMap.TILE
		plate.text = entry[1]
		plate.place = map.area()
		_plate_layer.add_child(plate)
		_plates.append(plate)


func _add_enemy(path: String, cell: Vector2i) -> void:
	var enemy := (load(path) as PackedScene).instantiate() as Enemy
	enemy.position = ChapterMap.center_of(cell) + Vector2(0.0, 8.0)
	enemy.respawn_time = 0.0
	_objects.add_child(enemy)


func _add_entrance(chapter: int, cell: Vector2i) -> void:
	var entrance := DungeonEntrance.new()
	entrance.chapter = chapter
	entrance.position = Vector2(cell + Vector2i.ONE) * ChapterMap.TILE
	if Progress.is_done(chapter):
		entrance.mode = DungeonEntrance.Mode.DONE
	elif Progress.is_open(chapter):
		entrance.mode = DungeonEntrance.Mode.OPEN
	else:
		entrance.mode = DungeonEntrance.Mode.LOCKED
	entrance.just_left = chapter == Progress.return_entrance
	entrance.entered.connect(_on_entrance_entered)
	_objects.add_child(entrance)
	_entrances.append(entrance)


## Ao voltar de um capítulo, o personagem aparece na entrada dele, e ao continuar uma
## partida salva no mundo, onde estava. Num jogo novo, fica no início, na clareira do sul.
func _place_player() -> void:
	if Progress.return_spot != Progress.NO_SPOT:
		_player.global_position = Progress.return_spot
	for entrance: DungeonEntrance in _entrances:
		if entrance.chapter == Progress.return_entrance:
			_player.global_position = entrance.exit_position()
	Progress.return_entrance = Progress.NO_ENTRANCE
	Progress.return_spot = Progress.NO_SPOT


func _on_entrance_entered(chapter: int) -> void:
	RunSettings.chapter = chapter
	Flow.open.call_deferred(get_tree(), Flow.CHAPTER_SCENE)
