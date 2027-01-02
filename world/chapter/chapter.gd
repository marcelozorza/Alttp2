class_name Chapter
extends Node2D
## Cena de qualquer capítulo. Lê os dados do capítulo escolhido no menu, monta
## o mapa, põe em cada baú o item dele, move a câmera de sala em sala e
## encerra o capítulo quando o personagem toca a relíquia que o chefe deixa.
## Os dados de cada capítulo ficam em world/<capítulo>/ (ver
## progression/chapter_data.gd).
##
## Esta cena monta o mapa e liga as partes. O resto fica em arquivos ao lado:
## - chapter_rooms.gd: as salas, a sala atual, as visitadas, as limpas e os
##   atores de cada uma.
## - stairwells.gd: a escada entre andares e a tela que escurece na troca.
## - gate_mechanism.gd: o bloco pesado, o interruptor, a grade e os trilhos.
## - dungeon_state.gd: o estado da dungeon guardado ao sair, na derrota e na
##   partida salva.
## - progression/map_legend.gd: a cena de cada inimigo e chefe, pelo caractere.
## - mechanics/: os mecanismos de sala. mechanism_builder.gd monta os objetos
##   e room_mechanisms.gd decide quando cada porta de mecanismo abre.
##
## O mapa é dividido em salas, de uma tela de 20 por 10 casas para cima (ROOMS nos
## dados). Na sala maior que a tela, a câmera segue o personagem, sem nunca mostrar
## nada fora dela, e todos os inimigos da sala agem juntos.
##
## Os inimigos só agem na sala em que o personagem está. Ao entrar ou sair de
## uma sala, os inimigos dela voltam ao ponto inicial, e as ondas do chefe que
## ainda correm pelo chão somem. Baús abertos e bloqueios removidos continuam
## assim até o fim do capítulo, mesmo que ele saia da dungeon e volte.
##
## No jogo contínuo (Progress.active), o personagem chega com as ferramentas
## e a vida máxima salvas, e tocar a relíquia grava o progresso. A dungeon já
## vencida fica como ele a deixou, sem o chefe, para ele buscar os baús que faltam.
## No treino, que é também o do tutorial, ele chega com as
## ferramentas dos dados do capítulo, e nada se grava.

const GROUP := &"chapter"
## Distância máxima, em casas, do início até a parede da porta de saída.
const EXIT_DOOR_REACH := 4
## Segundos até a música da luta sumir quando o chefe é vencido ou o
## personagem sai da sala. Quem é jogado para fora e volta logo ainda a ouve.
const BOSS_FADE_TIME := 1.2
## Casas em que nada nasce: o chão liso, a parede, os buracos e o lado de fora. As
## escadas são montadas à parte, em _add_stairs.
const BARE := ChapterMap.PLAIN + ChapterMap.UNFIRM + MapLegend.STAIRWAY + MapLegend.PERCH
const PLAYER_SCENE := preload("res://player/player.tscn")
const LEDGE := preload("res://obstacles/ledge.gd")
const LOCKED_DOOR := preload("res://obstacles/locked_door.gd")
const MECH_DOOR := preload("res://mechanics/mech_door.gd")
## Classe de cada tipo de bloqueio. O degrau duplo é a mesma face do degrau, com
## duas casas de altura.
const OBSTACLES: Dictionary[ChapterMap.Block, GDScript] = {
	ChapterMap.Block.CRACKED: preload("res://obstacles/cracked_wall.gd"),
	ChapterMap.Block.BOARDED: preload("res://obstacles/boarded_wall.gd"),
	ChapterMap.Block.ICE: preload("res://obstacles/ice_block.gd"),
	ChapterMap.Block.THICK_ICE: preload("res://obstacles/thick_ice.gd"),
	ChapterMap.Block.LEDGE: LEDGE,
	ChapterMap.Block.TALL_LEDGE: LEDGE,
	ChapterMap.Block.LOCKED: LOCKED_DOOR,
	ChapterMap.Block.BOSS_DOOR: LOCKED_DOOR,
	ChapterMap.Block.GATE: preload("res://obstacles/switch_door.gd"),
	ChapterMap.Block.SHUTTER: MECH_DOOR,
	ChapterMap.Block.BARRIER: MECH_DOOR,
	ChapterMap.Block.BARRIER_ALT: MECH_DOOR,
	ChapterMap.Block.TORCH_DOOR: MECH_DOOR,
	ChapterMap.Block.TIMED_GATE: MECH_DOOR,
	ChapterMap.Block.EYE_DOOR: MECH_DOOR,
	ChapterMap.Block.FIRE_WALL: preload("res://obstacles/fire_wall.gd"),
	ChapterMap.Block.PINWHEEL_DOOR: MECH_DOOR,
	ChapterMap.Block.IRON_WALL: preload("res://obstacles/iron_wall.gd"),
	ChapterMap.Block.ETERNAL_ICE: preload("res://obstacles/eternal_ice.gd"),
}
const HEAVY_BLOCK_SCENE := preload("res://objects/heavy_block.tscn")
const STAKE_SCENE := preload("res://objects/stake.tscn")
## Dano dos inimigos por dungeon: uma vez e meia na 2 e o dobro na 3, sempre
## arredondado para cima (pedido de Marcelo em 2026-11-13). Das dungeons 4 a 8
## (balanceamento de 2026-12-04): 2,5 no canil e no moinho, 3 na torre
## suspensa, na mina e no castelo final. A vida máxima bate no teto de 24
## pontos já na dungeon 3, então a escala não pode crescer meio ponto por
## dungeon, como na proposta anterior (até 4,5): com 3, um golpe de 1 ponto
## tira 3 e o Giorgino aguenta 7; com 4,5, tirava 5 e ele aguentava 4, e um
## golpe de 2 pontos o derrubava no terceiro. A dificuldade do fim do jogo
## vem dos chefes e das salas, não do dano. A tabela está em docs/design.md
## (Balanceamento das dungeons 4 a 8). A queda no buraco não usa a escala.
const DAMAGE_SCALE := {2: 1.5, 3: 2.0, 4: 2.5, 5: 2.5, 6: 3.0, 7: 3.0, 8: 3.0}

## Chance, em cem, de um inimigo morto deixar um ossinho que recupera vida
## (pedido de Marcelo em 2026-11-07, para a morte não ficar dura demais). É
## sorteio, e não a cada tantos inimigos, para às vezes surpreender e às vezes
## demorar, como ele pediu ao jogar. Zero desliga.
@export_range(0, 100, 1) var bone_drop_chance := 30
## Com esta vida ou menos, todo inimigo morto deixa um ossinho (pedido dele em
## 2026-11-07). Desde 2026-12-04 vale também o dano de um golpe de 2 pontos
## na escala da dungeon, se for maior: à beira de cair, sempre há ossinho.
@export_range(0, 40, 1) var bone_drop_sure_health := 3

## Ticks de jogo desde o início do capítulo, para o cronômetro.
var elapsed_ticks := 0
## Portões que o Giorgino já abriu com a chave, para o minimapa saber de cada um.
var doors_opened := 0
var finished := false
var data: ChapterData
var map: ChapterMap
## Casa da porta de saída na parede, para a tela de mapa.
var exit_cell := ChapterMap.NO_CELL

## Salas do capítulo e mecanismo das grades.
var rooms: ChapterRooms
var floors: ChapterFloors
var gates := GateMechanism.new()
## Mecanismos de sala (mechanics/room_mechanisms.gd).
var mechanisms: RoomMechanisms
## Por onde os inimigos chegam ao Giorgino na sala atual.
var paths := RoomPaths.new(self)

var _player: Player
var _chests: Array[Chest] = []
## Bloqueio de cada vaga do mapa, para a tela de mapa saber o que já saiu.
var _obstacle_by_slot := {}
## Nos tipos em que a mesma vaga serve a vários bloqueios (ChapterMap.SHARED),
## o bloqueio de cada casa.
var _obstacle_by_cell := {}
## Caixotes ainda inteiros, pela casa.
var _crates: Dictionary[Vector2i, BoneCrate] = {}
var _builder: MechanismBuilder
## Cenas de inimigo já lidas, pelo caminho.
var _scenes := {}
## Zerada: esta cena não guarda mais nada.
var _forgotten := false
## Buracos do mapa (world/hole_field.gd), ou nulo sem buraco nem gelo.
var _holes: HoleField
## Escadas entre andares.
var _stairwells: Stairwells
## A faixa da dungeon, uma só do começo ao fim: a do tema da sala em que se começa. A sala
## de outro tema, como a adega do castelo, não a troca.
var _music := Music.SILENCE

@onready var _map_view: MapView = $MapView
@onready var _walls: StaticBody2D = $Walls
@onready var _obstacles: Node2D = $Obstacles
@onready var _switches: Node2D = $Switches
@onready var _furniture: Node2D = $Furniture
@onready var _floor_effects: Node2D = $FloorEffects
@onready var _objects: Node2D = $Objects
@onready var _camera: Camera2D = $Camera
@onready var _lighting: Lighting = $Lighting
@onready var _end_screen: EndScreen = $EndScreen


## O capítulo da cena em curso, ou null fora dele.
static func find(tree: SceneTree) -> Chapter:
	return tree.get_first_node_in_group(GROUP) as Chapter


func _ready() -> void:
	add_to_group(GROUP)
	# Um teste pode entregar os dados antes de a cena entrar na árvore.
	if not data:
		data = ChapterData.load_number(RunSettings.chapter)
	if Progress.active:
		SaveGame.enter(data.number)
	map = ChapterMap.new(data.rows, data.blocks)
	map.goal = data.goal
	rooms = ChapterRooms.new(data.rooms)
	floors = ChapterFloors.new(rooms, data)
	paths.survey()
	mechanisms = RoomMechanisms.new(rooms, data.waves, _spawn_wave_enemy)
	mechanisms.one_crystal = data.one_crystal
	var views := [_map_view, $Mirror, $CastShadows, _lighting, $Air]
	mechanisms.reveal = DoorReveal.new(_camera, $HudLayer/Hud, rooms, views)
	gates.reveal = mechanisms.reveal
	add_child(mechanisms.reveal)
	_load_waves()
	_builder = MechanismBuilder.new(self, _switches, _objects)
	_map_view.map = ChapterMap.drawn_from(map)
	_map_view.rooms = rooms
	_map_view.theme = DungeonTheme.for_chapter(data.number)
	_map_view.room_themes = DungeonTheme.for_rooms(data.room_themes, _map_view.theme)
	_map_view.landings = rooms.drop_landings(map, data.drops)
	_map_view.build()
	# Só a barra é do HUD mesmo. As partes por cima dela ficam na cor delas.
	($HudLayer/Hud as Control).self_modulate = _map_view.theme.bar_tint
	($Air as Air).map_view = _map_view
	($Mirror as Mirror).on_floor(_map_view)
	($PawPrints as PawPrints).soil_at = _map_view.soil_at
	($Scars as Scars).map_view = _map_view
	($CastShadows as CastShadows).on_floor(_map_view)
	_map_view.furnish(_furniture, _objects)
	for light: Array in _map_view.lights:
		_lighting.add_at.callv(light)
	MapWalls.build(map.find_all("#"), _walls)
	_holes = HoleField.build(map, rooms, data.drops)
	if _holes:
		_switches.add_child(_holes)
		_holes.changed.connect(paths.recheck)
	for cell: Vector2i in map.railed:
		_objects.add_child(PitRailing.at(map, cell, theme_of(cell).railing))
	_build_cells()
	_map_view.show_chests(_chests)
	_add_stairs()
	_equip()
	_player.invulnerable = data.no_damage
	_player.damage_scale = DAMAGE_SCALE.get(RunSettings.chapter, 1.0)
	_camera.make_current()
	var entrance := rooms.of_point(_player.global_position)
	_music = StringName(_map_view.theme_at(entrance).name)
	_enter_room(entrance)
	_camera.reset_smoothing()


## Dá ao personagem o que ele traz e põe a dungeon como ele a deixou, se já esteve nela.
func _equip() -> void:
	var tools := Progress.tools
	var health := Progress.max_health
	if Progress.active:
		for chest: Chest in _chests:
			if Progress.was_opened(data.number, chest):
				chest.open_silently()
	else:
		# No treino, a vida com que se chega ao capítulo no jogo linear: a do
		# começo e os corações dos capítulos anteriores, até o teto. Até
		# 2026-12-04 todo capítulo começava com 6 pontos, e o castelo final
		# caía em dois golpes.
		var hearts := ChapterData.hearts_before(data.number)
		tools = Item.bits(data.starting_tools)
		health = mini(_player.max_health + hearts * _player.heart_bonus, _player.max_health_cap)
	# O que ele achou aqui vai junto com o que já trazia, de uma vez. Um depois do outro, o
	# item achado perderia o botão para um antigo.
	var kept := DungeonState.take(self)
	_player.restore(tools | kept.get("tools", 0), maxi(health, kept.get("max_health", 0)))
	if not kept.is_empty():
		DungeonState.apply(self, kept)
	elif stays_beaten():
		DungeonState.open_ways(self)


func _physics_process(_delta: float) -> void:
	if finished:
		return
	elapsed_ticks += 1
	if Progress.active:
		Progress.run_ticks += 1
	var landing := _stairwells.landing_for(_player)
	if landing != Vector2.INF:
		_take_stairs(landing)
		return
	var room := rooms.of_point(_player.global_position)
	if room != rooms.current:
		_enter_room(room)
	else:
		_move_camera()
	mechanisms.tick(_player.global_position)


## A câmera acompanha o Giorgino dentro da sala. Na do chefe, a folga dela também
## serve para mostrar o chefe inteiro.
func _move_camera() -> void:
	var area := rooms.pixels(rooms.current)
	var target := _player.global_position
	var boss := rooms.boss_in_view()
	if boss:
		var seen := boss.art.painted_area()
		_camera.position = CameraFollow.showing(
			_camera.position, target, seen, area, boss.view_edge
		)
	else:
		_camera.position = CameraFollow.pushed(_camera.position, target, area)


## Se a dungeon fica como o jogador a deixou ao sair e voltar: sempre, fora do treino. No
## modo mais duro (DungeonState.starts_over), só numa semente.
func keeps_dungeon() -> bool:
	return Progress.is_randomized() or (Progress.active and not DungeonState.starts_over)


## Se ele já venceu esta dungeon e ela fica como ele a deixou, sem o chefe.
func stays_beaten() -> bool:
	return keeps_dungeon() and Progress.is_done(data.number)


## Ao sair da cena, por qualquer caminho, guarda como a dungeon ficou. No modo mais duro, a
## derrota já levou a semente de volta ao último salvamento, e nada é guardado.
func _exit_tree() -> void:
	if _forgotten:
		return
	if _player and (_player.health > 0 or not DungeonState.starts_over):
		_remember()


## Zera a dungeon (ui/reset_button.gd). A cena que se abre em seguida começa como se ele nunca
## tivesse entrado aqui.
func forget() -> void:
	# O que ele achou numa partida salva por um jogo mais velho pode não estar anotado ainda.
	_remember()
	_forgotten = true
	Progress.forget_dungeon(data.number, _player)


## Guarda a dungeon como está, vencida ou não.
func _remember() -> void:
	if keeps_dungeon():
		Progress.record_dungeon(data.number, DungeonState.record(self), _player, _chests)


## Nome do capítulo, para o HUD e para o mapa, com o andar da sala atual, se ele os tem.
func mode_text() -> String:
	return (
		"  ".join([ChapterData.name_of(data.number), floors.name_of(rooms.current)]).strip_edges()
	)


## Cronômetro do capítulo no formato minutos:segundos.centésimos.
func time_text() -> String:
	return GameMath.time_text(elapsed_ticks)


## Visual da sala de uma casa.
func theme_of(cell: Vector2i) -> DungeonTheme:
	return _map_view.theme_of(cell)


## Tema do chão num ponto do mundo, para a poeira e o entulho que saem dele.
## Fora de um capítulo, o de pedra.
static func theme_under(near: Node, at: Vector2) -> DungeonTheme:
	var chapter := find(near.get_tree())
	return chapter.theme_of(ChapterMap.cell_of(at)) if chapter else DungeonTheme.stone()


func player() -> Player:
	return _player


func chests() -> Array[Chest]:
	return _chests


## Os buracos do mapa, ou null se ele não tem nenhum nem gelo que quebre.
func holes() -> HoleField:
	return _holes


## O chão destas casas, todas de uma sala, cai (gone) ou se refaz, no jogo e no desenho.
func reshape_floor(cells: Array[Vector2i], gone: bool) -> void:
	for cell: Vector2i in cells:
		_holes.reshape(cell, gone)
	_map_view.reshape(cells, gone)


## Caixotes ainda inteiros.
func crates() -> Array[BoneCrate]:
	return _crates.values()


## Vagas de bloqueio que existem no mapa.
func obstacle_slots() -> Array:
	return _obstacle_by_slot.keys()


## Bloqueio de uma vaga, ou null.
func obstacle_at(slot: String) -> Node:
	return _obstacle_by_slot.get(slot)


## Se o baú de um local já foi aberto, para a tela de mapa.
func chest_is_open(location: String) -> bool:
	for chest: Chest in _chests:
		if chest.location_id == location:
			return chest.is_open
	return false


## Se o bloqueio de uma vaga já saiu do caminho: parede quebrada, gelo
## derretido, porta destrancada ou grade aberta. Um degrau nunca sai. Com a
## casa, vale o bloqueio daquela casa, nos tipos em que a vaga é de vários.
func block_cleared(slot: String, cell := ChapterMap.NO_CELL) -> bool:
	var obstacle: Node = _obstacle_by_cell.get(cell, _obstacle_by_slot.get(slot))
	if obstacle is SwitchDoor:
		return (obstacle as SwitchDoor).open
	if obstacle is Obstacle:
		return (obstacle as Obstacle).cleared
	if obstacle is LockedDoor:
		return (obstacle as LockedDoor).opened
	return false


## Cria o personagem, os baús, os inimigos e os bloqueios de cada casa do mapa.
func _build_cells() -> void:
	var slots := {}
	for cell: Vector2i in map.cells:
		var character := map.tile(cell)
		if BARE.contains(character):
			continue
		if ChapterMap.is_slot(character):
			var area := Rect2i(cell, Vector2i.ONE)
			var known: Rect2i = slots.get(character, area)
			slots[character] = known.merge(area)
		elif ChapterMap.is_location(character):
			_add_chest(character, cell)
		else:
			_add_actor(character, cell)
	for slot: String in slots:
		if map.block_type(slot) in ChapterMap.SHARED:
			for area: Rect2i in map.slot_groups(slot):
				_add_obstacle(slot, area)
		else:
			_add_obstacle(slot, slots[slot])
	_add_exit_door()
	var rails := gates.build_rails(map, rooms)
	_switches.add_child(rails)
	_switches.move_child(rails, 0)


## Porta de saída na parede de baixo, diante do início do personagem. Só
## entra quando a parede está a até EXIT_DOOR_REACH casas do início, com chão
## livre no caminho, o que deixa a Galeria sem porta.
func _add_exit_door() -> void:
	var cell := map.find("@")
	if cell == ChapterMap.NO_CELL:
		return
	for step: int in EXIT_DOOR_REACH:
		cell += Vector2i.DOWN
		if map.tile(cell) == "#":
			break
		if map.tile(cell) != ".":
			return
	for side: int in range(-1, 2):
		if map.tile(cell + Vector2i(side, 0)) != "#":
			return
	var door := ExitDoor.new()
	var center_x := (cell.x + 0.5) * ChapterMap.TILE
	door.position = Vector2(center_x - ExitDoor.SIZE.x / 2.0, cell.y * ChapterMap.TILE)
	door.used.connect(_on_exit_door_used)
	_obstacles.add_child(door)
	exit_cell = cell


func _on_exit_door_used() -> void:
	if not finished:
		Flow.leave_chapter(get_tree())


## As escadarias, na face do chão alto, os pilares e as pontas das escadas entre andares.
func _add_stairs() -> void:
	for place: Rect2i in map.slot_groups(MapLegend.STAIRWAY):
		var steps := Stairway.new()
		steps.position = Vector2(place.position * ChapterMap.TILE)
		steps.size = Vector2(place.size * ChapterMap.TILE)
		steps.atlas = _map_view.theme_of(place.position).atlas
		_obstacles.add_child(steps)
	var perches := map.slot_groups(MapLegend.PERCH)
	for place: Rect2i in perches:
		var perch := Perch.new()
		# De quatro em cantos opostos, os iguais ficam na diagonal.
		var order := perches.find(place)
		perch.look = (order + order / 2) % 2
		perch.position = Vector2(place.position * ChapterMap.TILE)
		perch.size = Vector2(place.size * ChapterMap.TILE)
		_obstacles.add_child(perch)
	for character: String in MapLegend.STAIRWELLS:
		for place: Rect2i in map.slot_groups(character):
			var well := Stairwell.new()
			well.position = Vector2(place.get_center().x, place.end.y) * ChapterMap.TILE
			well.goes_up = place.position not in data.ways_down
			well.sheet = _map_view.theme_of(place.position).stairwell()
			_obstacles.add_child(well)
	_stairwells = Stairwells.new(map, data.ways_down)
	# Antes do HUD na cena, para o escuro ficar embaixo dele.
	add_child(_stairwells)
	move_child(_stairwells, ($HudLayer as Node).get_index())
	_player.fell_through.connect(_on_player_fell_through)


## Leva o Giorgino ao pé da outra ponta de uma escada.
func _take_stairs(landing: Vector2) -> void:
	Sfx.play(&"stairs_down" if _stairwells.goes_down(_player) else &"stairs_up")
	_stairwells.pass_through(_player, _step_out.bind(landing), _stairwells.way_in(_player))


func _step_out(landing: Vector2) -> void:
	var view := _camera.position - _player.global_position
	if _player.belt.is_flying():
		_player.belt.ears.land()
	_player.global_position = landing
	_player.velocity = Vector2.ZERO
	_player.facing = Vector2.DOWN
	_change_floor(view)


func _on_player_fell_through() -> void:
	_stairwells.pass_through(_player, _change_floor)


## A sala de um andar entra de uma vez, sem a câmera atravessar o mapa. O frisbee que voava
## no andar de antes já chega na mão, porque de lá ele não teria caminho de volta. view é onde a
## câmera estava, a partir dele: ele chega ao mesmo lugar da tela, até onde a sala deixa.
func _change_floor(view := Vector2.ZERO) -> void:
	var at := _player.global_position
	_enter_room(rooms.of_point(at))
	_camera.position = CameraFollow.pushed(at + view, at, rooms.pixels(rooms.current))
	get_tree().call_group(&"boomerangs", &"return_to_hand")
	get_tree().call_group(StillArt.GROUP, &"queue_free")
	_camera.reset_smoothing()


func _add_actor(character: String, cell: Vector2i) -> void:
	var center := ChapterMap.center_of(cell)
	if MapLegend.ENEMIES.has(character):
		_add_enemy(MapLegend.ENEMIES[character], cell)
	elif MapLegend.BOSSES.has(character):
		_add_wall_devices(character, rooms.of_cell(cell))
		_add_boss(MapLegend.BOSSES[character], cell)
	elif character == MapLegend.PLAYER:
		_player = PLAYER_SCENE.instantiate() as Player
		_player.position = center
		_objects.add_child(_player)
	elif character == MapLegend.HEAVY_BLOCK:
		var block := HEAVY_BLOCK_SCENE.instantiate() as HeavyBlock
		block.position = center + FloorSwitch.BLOCK_OFFSET
		_objects.add_child(block)
		rooms.register(block, cell)
		gates.add_block(block, cell)
	elif character == MapLegend.BONE_CRATE:
		_add_crate(cell)
	elif character == MapLegend.MESSAGE:
		if RunSettings.hints:
			_add_hint(cell, center)
	elif character == MapLegend.STAKE:
		var stake := STAKE_SCENE.instantiate() as Node2D
		stake.position = center + Stake.BASE_OFFSET
		_objects.add_child(stake)
	elif character == MapLegend.FLOOR_SWITCH:
		var switch := FloorSwitch.new()
		switch.position = center
		_switches.add_child(switch)
		gates.add_switch(switch, cell, rooms.of_cell(cell))
	elif not _builder.add(character, cell):
		push_error("Caractere %s sem legenda, na casa %s." % [character, cell])


func _add_crate(cell: Vector2i) -> void:
	var crate := BoneCrate.new()
	crate.position = ChapterMap.center_of(cell) + BoneCrate.BASE_OFFSET
	crate.broken.connect(_on_crate_broken)
	_objects.add_child(crate)
	_crates[cell] = crate


## A placa de dica. A caixa de texto fica presa à sala dela.
func _add_hint(cell: Vector2i, center: Vector2) -> void:
	var plate := MessagePlate.new()
	plate.position = center
	plate.text = data.messages.get(cell, "")
	plate.place = rooms.pixels(rooms.of_cell(cell))
	_switches.add_child(plate)


## Os encaixes do frisbee, na parede da sala da pantera, e as manivelas, na da toupeira.
## Ficam lá mesmo com ela vencida.
func _add_wall_devices(boss: String, room: Rect2i) -> void:
	var places := WallDevice.places_in(map, room)
	for side: Vector2i in places:
		var device: WallDevice
		if boss == MapLegend.PANTHER:
			device = DiscSocket.new()
		else:
			device = WallCrank.new()
		device.side = side
		device.position = ChapterMap.pixels_of(places[side]).get_center()
		_switches.add_child(device)


## O chefe nasce desligado, preso à sala dele, com uma porta vermelha em cada entrada: ela se
## fecha quando a luta começa e só abre quando ele cai (pedido de Marcelo em 2026-12-27). Já
## vencido, ele não volta. O que não é o da dungeon (GOAL, nos dados) é um miniboss, que só guarda
## as portas.
func _add_boss(path: String, cell: Vector2i) -> void:
	var room := rooms.of_cell(cell)
	for doorway: Rect2i in ChapterRooms.doorways(map, room):
		_build_obstacle(ChapterMap.Block.SHUTTER, doorway)
	if stays_beaten():
		return
	var boss := _scene(path).instantiate() as Boss
	boss.position = ChapterMap.center_of(cell) + Vector2(0.0, 12.0)
	boss.arena = rooms.interior(room)
	var on_defeat := _on_boss_defeated if map.tile(cell) == data.goal else _on_miniboss_defeated
	boss.defeated.connect(on_defeat.bind(boss, room))
	_objects.add_child(boss)
	# O chefe nunca entra num buraco: as casas dele são paredes para ele.
	boss.collision_mask |= Layers.HOLE
	boss.set_active(false)
	rooms.register(boss, cell)
	Music.prepare(boss.music)


## Os inimigos nascem desligados. Só a sala do personagem fica ligada.
func _add_enemy(path: String, cell: Vector2i) -> Enemy:
	var enemy := _scene(path).instantiate() as Enemy
	enemy.position = ChapterMap.center_of(cell) + Vector2(0.0, 8.0)
	enemy.respawn_time = 0.0
	enemy.died.connect(_on_enemy_died)
	_objects.add_child(enemy)
	enemy.set_active(false)
	rooms.register(enemy, cell)
	return enemy


## Cena de um inimigo, lida do disco uma vez só.
func _scene(path: String) -> PackedScene:
	if not _scenes.has(path):
		_scenes[path] = load(path)
	return _scenes[path]


## Lê já na entrada quem só aparece nas levas, para o jogo não engasgar no
## meio da luta.
func _load_waves() -> void:
	for waves: Array in data.waves.values():
		for wave: String in waves:
			for character: String in wave:
				if MapLegend.ENEMIES.has(character):
					_scene(MapLegend.ENEMIES[character])


## Inimigo de uma leva da arena: nasce ligado, no marcador da sala.
func _spawn_wave_enemy(character: String, point: Vector2, _room: Rect2i) -> void:
	if not MapLegend.ENEMIES.has(character):
		push_error("Leva com inimigo sem legenda: %s." % character)
		return
	var cell := ChapterMap.cell_of(point)
	var enemy := _add_enemy(MapLegend.ENEMIES[character], cell)
	enemy.set_active(true)
	enemy.appear()


func _add_chest(location: String, cell: Vector2i) -> void:
	var chest := Chest.new()
	chest.location_id = location
	chest.item = loot_at(location)
	chest.position = Vector2(cell * ChapterMap.TILE) + Vector2(16.0, 26.0)
	chest.opened.connect(_on_chest_opened)
	_objects.add_child(chest)
	_chests.append(chest)


## O item do baú de uma letra: o da tabela ou, numa semente, o que ela pôs ali.
func loot_at(location: String) -> Item.Id:
	var linear: Item.Id = data.items.get(location, Item.Id.NONE)
	return Progress.item_at(data.number, location, linear) as Item.Id


## O baú aberto fica gravado na hora.
func _on_chest_opened(chest: Chest) -> void:
	if keeps_dungeon():
		Progress.record_chest(data.number, chest, _player)


func _add_obstacle(slot: String, area: Rect2i) -> void:
	var kind := map.block_type(slot) as ChapterMap.Block
	if not OBSTACLES.has(kind):
		push_error("Vaga %s sem tipo de bloqueio." % slot)
		return
	var obstacle := _build_obstacle(kind, area)
	_obstacle_by_slot[slot] = obstacle
	if kind in ChapterMap.SHARED:
		for cell: Vector2i in ChapterMap.cells_in(area):
			_obstacle_by_cell[cell] = obstacle


func _build_obstacle(kind: ChapterMap.Block, area: Rect2i) -> Node2D:
	var obstacle: Node2D = OBSTACLES[kind].new()
	obstacle.position = Vector2(area.position * ChapterMap.TILE)
	# Todo bloqueio tem a propriedade size, mas não há uma classe mãe comum.
	obstacle.set("size", Vector2(area.size * ChapterMap.TILE))
	_dress(obstacle, kind, area)
	# A chama fica acima das sombras do chão, porque nenhuma a escurece.
	(_furniture if obstacle is FireWall else _obstacles).add_child(obstacle)
	if obstacle is SwitchDoor:
		(obstacle as SwitchDoor).plant(_objects)
	elif obstacle is LockedDoor:
		(obstacle as LockedDoor).plant(_objects)
		(obstacle as LockedDoor).unlocked.connect(func() -> void: doors_opened += 1)
	if obstacle is MechDoor:
		mechanisms.add_door(obstacle as MechDoor, rooms.of_cell(area.position))
	elif obstacle is SwitchDoor:
		gates.add_gate(obstacle as SwitchDoor, rooms.of_cell(area.position))
	return obstacle


## Diz ao bloqueio o que ele precisa saber da sala antes de entrar nela.
func _dress(obstacle: Node2D, kind: ChapterMap.Block, area: Rect2i) -> void:
	# As paredes que quebram e os degraus são feitos da parede do tema da sala.
	if obstacle is CrackedWall:
		var wall := obstacle as CrackedWall
		wall.sheet = _map_view.theme_of(area.position).breach
		wall.sideways = map.tile(area.position + Vector2i.UP) == "#"
		wall.railings = _map_view.railings_near(area)
		_map_view.seal(area, true)
		wall.fell.connect(_map_view.seal.bind(area, false))
	elif obstacle is Ledge:
		(obstacle as Ledge).atlas = _map_view.theme_of(area.position).atlas
	# A porta de mecanismo e a trancada servem a mais de um tipo, e o tipo decide.
	elif obstacle is MechDoor:
		(obstacle as MechDoor).kind = kind
	elif obstacle is LockedDoor:
		var door := obstacle as LockedDoor
		door.needs_boss_key = kind == ChapterMap.Block.BOSS_DOOR
		door.side = _wall_side(area)
		door.doorway = _map_view.theme_of(area.position).doorway()
	if obstacle is SwitchDoor:
		(obstacle as SwitchDoor).sideways = _runs_east(area)


## A parede da sala em que um portão está: a do norte, ou a do oeste ou a do leste quando o
## vão se atravessa de lado.
func _wall_side(area: Rect2i) -> StringName:
	if not _runs_east(area):
		return LockedDoor.FRONT
	var room := rooms.of_cell(area.position)
	var is_west := area.position.x - room.position.x < room.end.x - area.end.x
	return LockedDoor.WEST if is_west else LockedDoor.EAST


## Verdadeiro para o vão que se atravessa de leste a oeste. Quando ele tem uma casa só, a
## parede em cima dele é que diz.
func _runs_east(area: Rect2i) -> bool:
	if area.size.x != area.size.y:
		return area.size.y > area.size.x
	return map.tile(area.position + Vector2i.UP) == "#"


## Troca de sala: a câmera desliza até a nova sala, os inimigos da anterior
## voltam ao início e se desligam, com uma cópia parada de cada um no lugar
## até a sala sair da tela, e os da nova se ligam.
func _enter_room(room: Rect2i) -> void:
	var previous := rooms.current
	rooms.current = room
	rooms.visited[room] = true
	_lighting.room = rooms.pixels(room)
	mechanisms.room_entered(room, _can_win(room))
	var theme := _map_view.theme_at(room)
	_lighting.ambient = theme.ambient
	_lighting.clouds = theme.clouds
	var boss := rooms.boss_alive(room)
	if boss:
		Music.play(boss.music)
	else:
		var left_boss := rooms.boss_alive(previous) != null
		Music.play(_music, BOSS_FADE_TIME if left_boss else Music.FADE_TIME)
	_camera.position = CameraFollow.centered(_player.global_position, rooms.pixels(room))
	_clear_floor_effects()
	get_tree().call_group(StillArt.GROUP, &"queue_free")
	for art: CreatureArt in rooms.foe_arts(previous):
		StillArt.leave(art)
	rooms.activate.call_deferred(previous, false)
	rooms.activate.call_deferred(room, true)


## Falso na sala do chefe para quem não tem o que o fere, como nas sementes: essa não se tranca.
func _can_win(room: Rect2i) -> bool:
	var needed := Item.bits(data.goal_tools)
	return room != rooms.of_cell(map.find(data.goal)) or _player.tool_bits() & needed == needed


## Apaga as marcas no chão, como a área da granada.
func _clear_floor_effects() -> void:
	for effect: Node in _floor_effects.get_children():
		effect.queue_free()


## A música some com o chefe, e o silêncio dura até a relíquia.
func _on_boss_defeated(boss: Boss, room: Rect2i) -> void:
	Music.stop(BOSS_FADE_TIME)
	_spawn_relic.call_deferred(room, boss.global_position)
	await _end_of_fall()
	mechanisms.unlock(room)


## Sem relíquia: a sala fica limpa, a música da dungeon volta, e a câmera mostra as portas.
func _on_miniboss_defeated(boss: Boss, room: Rect2i) -> void:
	Music.play(_music, BOSS_FADE_TIME)
	if not rooms.mark_cleared(room):
		return
	var at := boss.global_position
	await _end_of_fall()
	mechanisms.room_cleared(room, at)


## As portas vermelhas esperam a queda do chefe acabar.
func _end_of_fall() -> void:
	await get_tree().create_timer(BossFall.TIME, false, true).timeout


## Sorteia um ossinho onde o inimigo caiu, sempre quando a vida está baixa. O
## ossinho fica com os efeitos do chão e some ao trocar de sala.
func _on_enemy_died(enemy: Enemy) -> void:
	var room := rooms.home_of(enemy)
	mechanisms.enemy_died(room)
	if rooms.mark_cleared(room):
		mechanisms.room_cleared(room, enemy.global_position)
	if not enemy.fell_in_hole and _drops_bone():
		_drop_bone(enemy.global_position)


## O osso do caixote salta de onde ele estava.
func _on_crate_broken(crate: BoneCrate) -> void:
	_crates.erase(crate.cell())
	_drop_bone(crate.global_position)


## Tira o caixote já quebrado de uma dungeon que volta como estava.
func remove_crate(crate: BoneCrate) -> void:
	_crates.erase(crate.cell())
	crate.queue_free()


func _drop_bone(at: Vector2) -> void:
	var bone := BoneDrop.new()
	bone.position = at
	# O ossinho cura na escala de dano da dungeon (2026-12-04): sempre o
	# mesmo que um golpe de 2 pontos tira. Com 2 pontos fixos, no fim do jogo
	# ele não pagava nem um golpe de 1 ponto.
	if _player:
		bone.heal_amount = ceili(bone.heal_amount * _player.damage_scale)
	_floor_effects.add_child(bone)


func _drops_bone() -> bool:
	if _player and _player.health <= _bone_sure_health():
		return true
	return randi_range(1, 100) <= bone_drop_chance


## Vida abaixo da qual todo inimigo morto deixa ossinho: bone_drop_sure_health
## ou um golpe de 2 pontos na escala da dungeon, o que for maior.
func _bone_sure_health() -> int:
	return maxi(bone_drop_sure_health, ceili(2.0 * _player.damage_scale))


## A relíquia salta de onde o chefe caiu até o lugar dela na sala.
func _spawn_relic(room: Rect2i, from: Vector2) -> void:
	var relic := Relic.new()
	relic.position = _relic_spot(room)
	relic.leap_from(from)
	relic.collected.connect(_finish, CONNECT_DEFERRED)
	_objects.add_child(relic)


## O meio da sala do chefe. Se o chão dali caiu, ou se a tela não o mostra agora, o lugar mais
## perto dele em que a relíquia aparece inteira, em chão firme, de preferência onde o Giorgino
## chega andando: numa sala mais alta que a tela, ela caía escondida atrás da barra do alto.
func _relic_spot(room: Rect2i) -> Vector2:
	var area := rooms.pixels(room)
	var middle := area.get_center()
	var camera := CameraFollow.pushed(_camera.position, _player.global_position, area)
	var seen := Rect2(camera - CameraFollow.HALF_SCREEN, Stage.SCREEN)
	seen = seen.grow_side(SIDE_TOP, -CameraFollow.HUD_HEIGHT)
	var shown := Rect2(seen.position - Relic.SPACE.position, seen.size - Relic.SPACE.size)
	if shown.has_point(middle) and not map.fallen.has(ChapterMap.cell_of(middle)):
		return middle
	var spots: Array = ChapterMap.cells_in(room).map(ChapterMap.center_of).filter(shown.has_point)
	spots.append(middle.clamp(shown.position, shown.end))
	spots = spots.filter(func(spot: Vector2) -> bool: return map.is_clear(ChapterMap.cell_of(spot)))
	spots.sort_custom(
		func(a: Vector2, b: Vector2) -> bool:
			return a.distance_squared_to(middle) < b.distance_squared_to(middle)
	)
	for spot: Vector2 in spots:
		if not paths.to_player(spot, RoomPaths.Gait.WALK).is_empty():
			return spot
	return _firm_near(room, middle) if spots.is_empty() else spots[0]


func _firm_near(room: Rect2i, point: Vector2) -> Vector2:
	var best := Vector2.INF
	for cell: Vector2i in ChapterMap.cells_in(room).filter(map.is_clear):
		var middle := ChapterMap.center_of(cell)
		if middle.distance_to(point) < best.distance_to(point):
			best = middle
	return best


func _finish() -> void:
	finished = true
	get_tree().paused = true
	if Progress.active:
		Progress.record_chapter(data.number, _player, _chests)
		_remember()
	var opened := _chests.filter(func(chest: Chest) -> bool: return chest.is_open)
	var chests_text := "%d/%d" % [opened.size(), _chests.size()]
	if Progress.active and Progress.all_done():
		_end_screen.show_victory(
			GameMath.time_text(Progress.run_ticks), time_text(), chests_text, Progress.seed
		)
	else:
		_end_screen.show_results(time_text(), chests_text)
