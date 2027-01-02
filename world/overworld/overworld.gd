extends Node2D
## O mundo de chegada, que liga os capítulos: a baixada do início, com as
## placas de mensagem no chão e a casa do Giorgino, e o planalto, com a
## maioria das entradas das dungeons. O mapa fica em
## world_layout.gd, gerado com o desenho, e a câmera segue o personagem pelo
## mapa inteiro, presa às bordas dele. Desde 2026-12-09 o mundo não tem
## inimigos, mas uma letra de inimigo no mapa ainda põe um, que não volta
## depois de derrotado até o personagem sair e voltar ao mundo.
##
## Cada entrada abre quando o capítulo anterior foi vencido, e a de um capítulo
## vencido fica com o número em ouro e a luz acesa. Ao voltar de um capítulo, o
## personagem aparece na entrada dele, e ao continuar uma partida salva, onde
## estava ao salvar.

## O que barra no mapa. A casa com moita ou trigo, não: o Giorgino passa por dentro dela.
const SOLID := "#o"
## A água, em que ele entra e anda (player/wading.gd), e a ponte, com a mureta, que cobre metade
## da casa de água do lado dela.
const WATER := "~"
const BRIDGE := ","
const RAIL := 16.0
## Até onde a borda do mapa barra quem está no rio.
const BANK := 6.0
## Onde a relva é livre, para quem volta de uma partida salva numa casa que passou a barrar.
const LAND := ".,@"
## Meia largura e meia altura dos pés do Giorgino (player/player.tscn).
const FEET := Vector2(12.0, 8.0)
## Quanto a área que lê a placa de madeira passa da casa dela, de cada lado.
const SIGN_REACH := 6.0
## O barranco no mapa, com esta altura em casas.
const CLIFF := "^"
const CLIFF_HEIGHT := 2
## A porta da casa do Giorgino no mapa.
const HOME := "h"
const PLAYER_SCENE := preload("res://player/player.tscn")

var map: ChapterMap

var _player: Player
var _entrances: Array[DungeonEntrance] = []
var _home: HomeEntrance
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
	var soft := Scenery.soft_cells()
	var bars := func(cell: Vector2i) -> bool:
		return (SOLID.contains(map.tile(cell)) and not soft.has(cell)) or cell in WorldLayout.SHUT
	MapWalls.build(map.cells.filter(bars), _walls)
	_build_cliff()
	_build_rails()
	_build_cells()
	_build_plates()
	_player.restore(Progress.tools, Progress.max_health)
	_place_player()
	_player.wading.begin(_scenery.is_water)
	_camera.make_current()
	_camera.position = CameraFollow.centered(_player.global_position, map.area())
	_camera.reset_smoothing()


func _physics_process(_delta: float) -> void:
	if Progress.active:
		Progress.run_ticks += 1
	_camera.position = CameraFollow.pushed(_camera.position, _player.global_position, map.area())
	for bomb: Bomb in get_tree().get_nodes_in_group("bombs"):
		if _scenery.is_water(bomb.global_position):
			bomb.sink()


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


## O que barra quem está na água: a mureta da ponte, dos dois lados, e a borda do mapa.
func _build_rails() -> void:
	for cell: Vector2i in map.find_all(WATER):
		var place := ChapterMap.pixels_of(Rect2i(cell, Vector2i.ONE))
		var rail := Vector2(RAIL, place.size.y)
		if map.tile(cell + Vector2i.LEFT) == BRIDGE:
			_walls.add_child(BoxShape.make(rail, place.position + rail / 2.0))
		if map.tile(cell + Vector2i.RIGHT) == BRIDGE:
			_walls.add_child(BoxShape.make(rail, place.end - rail / 2.0))
		if cell.x == 0:
			var edge := Vector2(BANK - rail.x / 2.0, place.get_center().y)
			_walls.add_child(BoxShape.make(rail, edge))


func _build_cells() -> void:
	var entrances := {}
	for cell: Vector2i in map.cells:
		var character := map.tile(cell)
		if character == "@":
			_player = PLAYER_SCENE.instantiate() as Player
			_player.position = ChapterMap.center_of(cell)
			_objects.add_child(_player)
		elif character == HOME and _home == null:
			_home = HomeEntrance.new()
			_home.entered.connect(_on_home_entered)
			_set_door(_home, cell)
		elif character.is_valid_int() and not entrances.has(character):
			entrances[character] = cell
		elif MapLegend.ENEMIES.has(character):
			_add_enemy(MapLegend.ENEMIES[character], cell)
	for character: String in entrances:
		_add_entrance(int(character), entrances[character])


## Placas de mensagem, numa camada abaixo dos objetos. A caixa de texto de
## cada uma fica presa ao mapa inteiro, porque o mundo não se divide em salas.
## As placas de madeira com seta falam com ou sem as dicas.
func _build_plates() -> void:
	for entry: Array in OverworldData.SIGNS:
		var sign_text := MessagePlate.new()
		sign_text.bare = true
		sign_text.reach = Vector2.ONE * (ChapterMap.TILE + SIGN_REACH * 2.0)
		sign_text.position = (entry[0] as Vector2) * ChapterMap.TILE
		sign_text.text = entry[1]
		sign_text.place = map.area()
		_plate_layer.add_child(sign_text)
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
	if Progress.is_done(chapter):
		entrance.mode = DungeonEntrance.Mode.DONE
	elif Progress.is_open(chapter):
		entrance.mode = DungeonEntrance.Mode.OPEN
	else:
		entrance.mode = DungeonEntrance.Mode.LOCKED
	entrance.just_left = chapter == Progress.return_entrance
	entrance.entered.connect(_on_entrance_entered)
	_set_door(entrance, cell)
	_entrances.append(entrance)


## Põe uma porta do mundo na primeira das duas casas dela.
func _set_door(door: WorldDoor, cell: Vector2i) -> void:
	door.position = Vector2(cell + Vector2i.ONE) * ChapterMap.TILE
	_objects.add_child(door)


## Ao voltar de um capítulo ou de casa, o personagem aparece diante da porta, e ao continuar
## uma partida salva no mundo, onde estava. Num jogo novo, fica no início, na clareira do sul.
func _place_player() -> void:
	if Progress.return_spot != Progress.NO_SPOT:
		_player.global_position = _free_spot(Progress.return_spot)
	for entrance: DungeonEntrance in _entrances:
		if entrance.chapter == Progress.return_entrance:
			_player.global_position = entrance.exit_position()
	if _home and Progress.return_entrance == Progress.HOME:
		_player.global_position = _home.exit_position()
	_player.waits_release = Progress.return_entrance != Progress.NO_ENTRANCE
	Progress.return_entrance = Progress.NO_ENTRANCE
	Progress.return_spot = Progress.NO_SPOT


## O ponto salvo ou, se os pés dele caíram numa casa que barra desde então (WorldLayout.SHUT),
## o meio da casa de relva livre mais perto, para a partida não abrir com o Giorgino preso.
func _free_spot(spot: Vector2) -> Vector2:
	var caught := false
	for corner: Vector2 in [-FEET, FEET, Vector2(FEET.x, -FEET.y), Vector2(-FEET.x, FEET.y)]:
		caught = caught or ChapterMap.cell_of(spot + corner) in WorldLayout.SHUT
	if not caught:
		return spot
	var best := spot
	var nearest := INF
	for cell: Vector2i in map.cells:
		var center := ChapterMap.center_of(cell)
		var free := LAND.contains(map.tile(cell)) and not cell in WorldLayout.SHUT
		if free and center.distance_to(spot) < nearest:
			nearest = center.distance_to(spot)
			best = center
	return best


func _on_home_entered() -> void:
	Flow.open.call_deferred(get_tree(), Flow.HOME_SCENE)


func _on_entrance_entered(chapter: int) -> void:
	RunSettings.chapter = chapter
	Flow.open.call_deferred(get_tree(), Flow.CHAPTER_SCENE)
