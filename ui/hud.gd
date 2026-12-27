extends Control
## HUD. No alto, numa barra, a vida e, no capítulo, o nome do capítulo e, na ponta
## direita, o contador de chaves pequenas, sempre à vista, mesmo em zero, com a chave
## grande depois de encontrada. No modo randomizado, o cronômetro entra à esquerda das
## chaves, que ficam no mesmo lugar (pedidos de Marcelo em 2026-12-26). No canto
## inferior direito, os quatro botões de face do controle num losango, cada um
## na posição do botão, com o ícone do que ele faz, e o L e o R nos cantos de
## cima, na forma dos botões de ombro. No canto inferior esquerdo, no capítulo, o minimapa das
## salas já visitadas (ui/minimap.gd).
##
## A espada fica sempre no seu botão, com a lâmina magenta enquanto está
## travada. O botão de uma ferramenta que o personagem ainda não tem aparece
## apagado, e uma melhoria ganha o selo x2. Do lado de fora do botão de uma
## ferramenta com cargas, uma fila de tachas mostra as cargas, que se apagam uma
## a uma, e o botão escurece quando elas acabam. As cargas que voltam acendem em
## branco, e o botão apertado afunda.
##
## O cronômetro mostra o tempo da partida inteira. Fora do modo randomizado, esse
## tempo só aparece na pausa.
##
## Cada parte é um HudPanel. Aqui se junta o que ela mostra (as funções que
## terminam em _state) e se desenha isso (as funções _draw_).

const BAR := preload("res://art/ui_bar.res")
const CHARGES := preload("res://art/charges.res")
const SELECT_TAB := preload("res://art/select_tab.res")
## Chave e número apagados, quando não há nenhuma.
const NO_KEY_TINT := Color(0.62, 0.62, 0.68, 1.0)
## Do meio do ícone de uma chave ganha à cintilação dela.
const GLINT_AT := Vector2(6.0, -6.0)
## Do meio do botão ao da fila de cargas, a distância entre duas cargas, meia carga e os
## ticks em que as que voltam ficam brancas.
const CHARGES_REACH := 32.5 * ArtTexture.PIXEL
const SHOULDER_CHARGES_REACH := 21.5 * ArtTexture.PIXEL
const CHARGE_STEP := 6.0
const HALF_CHARGE := Vector2(4.5, 4.5) * ArtTexture.PIXEL
const FRESH_TICKS := 14
## Quanto o ícone desce com o botão apertado.
const HELD_DROP := Vector2(0.0, 2.0 * ArtTexture.PIXEL)
## Faísca da coleira de fusão entre dois botões que combinam.
const SPARK_COLOR := Color("fff4b8")
const SPARK_CORE := Color("ffffff")
## Faísca de uma combinação sem carga para sair agora.
const SPARK_SPENT := Color("5b688b")
## Até que distância dois botões são vizinhos e, nos outros pares, do meio de um botão à
## faísca na beira dele.
const NEIGHBORS := 50.0
const SPARK_REACH := 19.0
## Meia largura e meia altura do L e do R, com a mesma folga até a faísca.
const SHOULDER_REACH := Vector2(21.0, 13.0)
## Tamanho da barra do capítulo, a largura toda da tela.
const BAR_SIZE := Vector2(Stage.SCREEN.x, CameraFollow.HUD_HEIGHT)
## Centro do losango dos botões, relativo ao HUD: canto inferior direito da
## tela, com espaço à direita para a coluna de cargas do R. Marcelo trocou o
## losango e o minimapa de lado em 2026-11-13.
const BUTTONS_CENTER := Vector2(562.0, 304.0)
## De cada botão, pelo índice do Godot, que segue a posição física dele no controle: o
## lugar a partir do centro do losango, o lado em que ficam as cargas e a letra. Só o L e o
## R têm letra (pedido de Marcelo em 2026-12-26). Os do losango se reconhecem pelo lugar.
const BUTTONS := {
	JOY_BUTTON_A: [Vector2(0.0, 24.0), Vector2.DOWN, ""],
	JOY_BUTTON_B: [Vector2(24.0, 0.0), Vector2.RIGHT, ""],
	JOY_BUTTON_X: [Vector2(-24.0, 0.0), Vector2.LEFT, ""],
	JOY_BUTTON_Y: [Vector2(0.0, -24.0), Vector2.UP, ""],
	JOY_BUTTON_LEFT_SHOULDER: [Vector2(-40.0, -40.0), Vector2.DOWN, "L"],
	JOY_BUTTON_RIGHT_SHOULDER: [Vector2(40.0, -40.0), Vector2.DOWN, "R"],
}
## Canto inferior esquerdo do minimapa, relativo ao HUD.
const MINIMAP_CORNER := Vector2(0.0, 344.0)
## Lembrete do Select, uma aba apoiada no L e no R: o texto, o lugar dela e, a partir do
## canto dele, o meio do ícone e o começo do texto.
const SELECT_HINT := "SELECT"
const HINT_AREA := Rect2(BUTTONS_CENTER + Vector2(-38.0, -70.0), Vector2(76.0, 20.0))
const HINT_ICON := Vector2(15.0, 15.0) * ArtTexture.PIXEL
const HINT_TEXT := Vector2(37.0, 21.0) * ArtTexture.PIXEL
## O que cada botão cobre, a partir do meio dele, com as cargas, primeiro os do losango e
## depois o L e o R, e a folga em volta de quem passa por baixo de um painel.
const BUTTON_AREA := Rect2(-22.0, -22.0, 44.0, 44.0)
const SHOULDER_AREA := Rect2(-20.0, -12.0, 40.0, 30.0)
const BODY_MARGIN := 8.0
## Os mecanismos do mapa em que se mexe (MapLegend.MECHANISMS), que nenhum painel pode
## esconder, como as placas e os baús. De cada um conta o miolo, em volta do meio da casa: o
## que só encosta num painel se vê bem.
const TOUCHED: Array[StringName] = [&"crystal", &"plate", &"torch", &"eye", &"pinwheel"]
const TOUCHED_CORE := Rect2(-8.0, -12.0, 16.0, 16.0)
## Fim do que se escreve na barra e a linha dele, a folga que há em volta do texto num
## rebaixo dela e a que há entre dois rebaixos.
const BAR_END := Vector2(624.0 - ArtTexture.PIXEL, 17.0 - 2.0 * ArtTexture.PIXEL)
const SLOT_MARGIN := 6.0
const SLOT_GAP := 4.0
## A largura do ícone de uma chave, com a folga até o que vem depois dele.
const KEY_WIDTH := 22.0
const BOSS_KEY_WIDTH := 26.0
## Metade do ícone de uma chave.
const KEY_HALF := 8.0
## A largura dos centésimos do cronômetro, em que os algarismos têm todos a mesma, e a folga
## dele até o nome da dungeon.
const HUNDREDTHS_WIDTH := 16.0
const CLOCK_GAP := 16.0
## No lugar dos segundos, fora do modo randomizado: só o nome da dungeon.
const NO_CLOCK := -1

## Ligado, desenha a barra de fundo do capítulo, que esconde a sala vizinha.
@export var show_bar := false

## O botão de cada ação, pelo índice do Godot, lido do mapa de entrada do projeto.
## Assim o HUD acompanha uma troca de botões feita no editor, em Configurações do
## Projeto, aba Mapa de Entrada. Uma ação sem um dos botões de BUTTONS fica de fora.
var _buttons_of := {}
## Último passo de física conferido. Tudo o que o HUD mostra muda no passo de
## física, então conferir mais de uma vez por passo, num monitor acima de 60 Hz,
## é trabalho à toa (lag no PC, 2026-11-20).
var _drawn_frame := -1
## Os botões são conferidos num passo, e o resto, no outro.
var _is_buttons_turn := false
var _health := LifePanel.new()
var _keys := HudPanel.new(_draw_keys)
var _hint := HudPanel.new(_draw_select_hint)
var _buttons := HudPanel.new(_draw_buttons)
var _map := HudPanel.new(_draw_map)
var _clock := HudPanel.new(_draw_clock)
var _hundredths := HudPanel.new(_draw_hundredths)
## Quantas chaves pequenas e quantas do chefe ele tem, e as cargas de cada item.
var _small_keys := HudCount.new()
var _boss_keys := HudCount.new()
var _charges := {}
var _minimap: Minimap
## O que o minimapa mostrava quando foi pintado.
var _mapped := []
## O miolo do que se aciona na sala atual e os baús dela. Só são relidos na troca de sala.
var _things: Array[Rect2] = []
var _chests: Array[Chest] = []
var _crates: Array[BoneCrate] = []
var _things_room := Rect2i()


func _ready() -> void:
	for panel: HudPanel in [_health, _keys, _buttons, _map, _clock, _hundredths]:
		add_child(panel)
	# A aba do Select é parte do losango, por trás do botão a que se prende, e some com ele.
	_hint.show_behind_parent = true
	_buttons.add_child(_hint)
	_find_button(&"attack")
	for action: StringName in Loadout.SLOTS:
		_find_button(action)


func _process(_delta: float) -> void:
	var frame := Engine.get_physics_frames()
	if frame != _drawn_frame:
		_drawn_frame = frame
		_refresh()


func _draw() -> void:
	if show_bar:
		draw_texture(BAR, -position)


## Entrega às partes desta vez o que elas mostram agora.
func _refresh() -> void:
	var player := Player.find(get_tree())
	_is_buttons_turn = not _is_buttons_turn
	if _is_buttons_turn:
		if player:
			_buttons.show_values(_buttons_state(player))
			_hint.show_values(_hint_state(player))
		return
	var chapter := Chapter.find(get_tree())
	if player:
		_health.show_life(player.health, player.max_health)
		if chapter:
			_small_keys.follow(player.keys)
			_boss_keys.follow(int(player.has_tool(Item.Id.BOSS_KEY)))
			_keys.show_values([_key_state(_small_keys), _key_state(_boss_keys)])
		_show_clock(player, chapter)
		_clear_view(player, chapter)
	if chapter:
		var room := chapter.rooms.current if Minimap.blink_on() else Rect2i()
		var safe := chapter.safe_rooms().size()
		_map.show_values([chapter, chapter.rooms.visited.size(), safe, chapter.doors_opened, room])


## As partes de baixo não escondem quem age na sala nem o que a câmera mostra.
func _clear_view(player: Player, chapter: Chapter) -> void:
	if chapter and chapter.mechanisms.reveal.is_showing():
		for panel: HudPanel in _low_panels():
			panel.step_aside()
		return
	var bodies := _bodies_on_screen(player, chapter)
	for panel: HudPanel in _low_panels():
		panel.make_way(bodies)


## As partes de baixo, que ficam por cima da sala.
func _low_panels() -> Array[HudPanel]:
	return [_buttons, _map]


## Os lugares da tela que as partes de baixo cobrem.
func covers() -> Array[Rect2]:
	var places: Array[Rect2] = []
	for panel: HudPanel in _low_panels():
		for cover: Rect2 in panel.covers:
			places.append(Rect2(cover.position + position, cover.size))
	return places


## Lugar na tela do Giorgino, dos inimigos e do que se aciona na sala dele.
func _bodies_on_screen(player: Player, chapter: Chapter) -> Array[Rect2]:
	var bodies: Array[Rect2] = [player.area()]
	if chapter:
		bodies.append_array(chapter.rooms.foe_areas())
	for i: int in bodies.size():
		bodies[i] = bodies[i].grow(BODY_MARGIN)
	bodies.append_array(_things_around(chapter))
	var view := Transform2D(0.0, -position) * player.get_canvas_transform()
	for i: int in bodies.size():
		bodies[i] = view * bodies[i]
	return bodies


## O miolo do que se aciona na sala atual, ou no mundo de chegada, que é uma sala só. O baú
## sai da lista depois de entregar o item, e o caixote, quebrado.
func _things_around(chapter: Chapter) -> Array[Rect2]:
	var room := chapter.rooms.current if chapter else Rect2i(Vector2i.ZERO, Vector2i.ONE)
	if room != _things_room:
		_things_room = room
		_list_things(chapter)
	var things: Array[Rect2] = _things.duplicate()
	for chest: Chest in _chests:
		if not chest.is_spent():
			things.append(chest.area())
	for crate: BoneCrate in _crates:
		if is_instance_valid(crate):
			things.append(crate.area())
	return things


func _list_things(chapter: Chapter) -> void:
	_things.clear()
	_chests.clear()
	_crates.clear()
	var spots: Array[Vector2] = []
	if chapter:
		for cell: Vector2i in ChapterMap.cells_in(_things_room):
			var character := chapter.map.tile(cell)
			var kind: Array = MapLegend.MECHANISMS.get(character, [&""])
			if character in [MapLegend.MESSAGE, MapLegend.FLOOR_SWITCH] or kind[0] in TOUCHED:
				spots.append(ChapterMap.center_of(cell))
		for chest: Chest in chapter.chests():
			if chapter.rooms.of_point(chest.position) == _things_room:
				_chests.append(chest)
		for crate: BoneCrate in chapter.crates():
			if chapter.rooms.of_point(crate.position) == _things_room:
				_crates.append(crate)
	elif Progress.active:
		for entry: Array in OverworldData.MESSAGES:
			spots.append(entry[0] * ChapterMap.TILE)
	for spot: Vector2 in spots:
		_things.append(Rect2(spot + TOUCHED_CORE.position, TOUCHED_CORE.size))


func _find_button(action: StringName) -> void:
	for event: InputEvent in InputMap.action_get_events(action):
		var button := event as InputEventJoypadButton
		if button and BUTTONS.has(button.button_index):
			_buttons_of[action] = button.button_index
			return


func _center_of(action: StringName) -> Vector2:
	return BUTTONS_CENTER + BUTTONS[_buttons_of[action]][0]


## L ou R, ou nada nos botões do losango.
func _letter_of(action: StringName) -> String:
	return BUTTONS[_buttons_of[action]][2]


## O nome da dungeon e, no modo randomizado, o cronômetro, à esquerda das chaves. No
## mundo, que não tem chaves, eles vão até a ponta da barra, e o nome é o da entrada de
## que o Giorgino está perto.
func _show_clock(player: Player, chapter: Chapter) -> void:
	var place := chapter.mode_text() if chapter else DungeonEntrance.name_near(player)
	var right := BAR_END.x
	if chapter:
		right -= _keys_width(_small_keys.value, _boss_keys.value) + 2.0 * SLOT_MARGIN + SLOT_GAP
	if Progress.is_randomized():
		var ticks := Progress.run_ticks
		_clock.show_values([place, right, ticks / Engine.physics_ticks_per_second])
		_hundredths.show_values([right, GameMath.hundredths(ticks)])
	elif place:
		_clock.show_values([place, right, NO_CLOCK])


## O nome da dungeon e o tempo até os segundos, num rebaixo da barra da largura
## deles, que acaba em right. Os centésimos, que mudam sempre, são outra parte, para
## o resto do texto não ser montado de novo.
func _draw_clock(panel: HudPanel, place: String, right: float, seconds: int) -> void:
	var time := ""
	var time_end := right
	if seconds != NO_CLOCK:
		time = GameMath.seconds_text(seconds * Engine.physics_ticks_per_second)
		# O alinhamento conta a largura do texto em pixels inteiros, para cima, e a
		# dos dois pontos tem fração.
		time_end += ArtTexture.PIXEL - HUNDREDTHS_WIDTH
	var left := time_end - Fonts.width_of(Fonts.SMALL, time)
	var place_end := left - CLOCK_GAP if time else left
	if place:
		left = place_end - Fonts.width_of(Fonts.SMALL, place)
	panel.draw_slot(left - SLOT_MARGIN, right + SLOT_MARGIN)
	_write(panel, place, place_end)
	_write(panel, time, time_end)


func _draw_hundredths(panel: HudPanel, right: float, hundredths: int) -> void:
	_write(panel, "%02d" % hundredths, right)


## Escreve na linha da barra um texto que acaba em right.
func _write(panel: HudPanel, text: String, right: float, color := MenuKit.TEXT) -> void:
	panel.draw_string(
		Fonts.SMALL,
		Vector2(0.0, BAR_END.y),
		text,
		HORIZONTAL_ALIGNMENT_RIGHT,
		right,
		Fonts.SMALL_SIZE,
		color
	)


## Quantas chaves há, quanto o ícone delas sai do lugar e a cintilação dele.
func _key_state(count: HudCount) -> Array:
	return [count.value, count.jolt(), count.glint()]


## Largura do ícone da chave com o número e, quando há, da chave grande.
static func _keys_width(small: int, boss: int) -> float:
	var width := KEY_WIDTH + ceilf(Fonts.width_of(Fonts.SMALL, "x%d" % small))
	return width + BOSS_KEY_WIDTH if boss else width


## O ícone da chave com o número de chaves ao lado, apagado quando é zero, e a
## chave grande depois, quando o personagem a tem. Ficam num rebaixo na ponta direita
## da barra, no mesmo lugar nos dois modos de jogo (pedido de Marcelo em 2026-12-26).
func _draw_keys(panel: HudPanel, small: Array, boss: Array) -> void:
	var tint := Color.WHITE if small[0] > 0 else NO_KEY_TINT
	var middle := HudPanel.SLOT_TOP + HudPanel.SLOT_HEIGHT / 2.0
	var left := BAR_END.x - _keys_width(small[0], boss[0])
	panel.draw_slot(left - SLOT_MARGIN, BAR_END.x + SLOT_MARGIN)
	_draw_key(panel, Item.Id.KEY, Vector2(left + KEY_HALF, middle), small, tint)
	_write(panel, "x%d" % small[0], BAR_END.x - (BOSS_KEY_WIDTH if boss[0] else 0.0), tint)
	if boss[0]:
		_draw_key(panel, Item.Id.BOSS_KEY, Vector2(BAR_END.x - KEY_HALF, middle), boss, Color.WHITE)


## O ícone de uma chave, com o que _key_state disse dela.
func _draw_key(panel: HudPanel, id: int, middle: Vector2, state: Array, tint: Color) -> void:
	var center: Vector2 = middle + state[1]
	ToolIcons.draw(panel, id, center, tint)
	if state[2] >= 0:
		HudCount.TWINKLE.draw(panel, state[2], ArtTexture.pixel(center + GLINT_AT))


## O que os botões mostram: a espada, os itens e as faíscas.
func _buttons_state(player: Player) -> Array:
	var slots: Array[Array] = []
	for action: StringName in Loadout.SLOTS:
		if _buttons_of.has(action):
			slots.append(_slot_state(player, action))
	return [
		Input.is_action_pressed(&"attack"),
		player.sword.is_locked(),
		player.has_tool(Item.Id.STRONG_SWORD),
		slots,
		_sparks_state(player),
	]


## Botão de item: a ação dele, quanto ele treme quando a ferramenta é negada, se
## está apertado, o item que o menu pôs nele, as cargas que restam, o máximo delas
## e quantas acabaram de voltar.
func _slot_state(player: Player, action: StringName) -> Array:
	var id := Loadout.item_for(action)
	if id == Item.Id.NONE or not player.has_tool(id):
		return [action, Vector2.ZERO, false, Item.Id.NONE, 0, 0, 0]
	var shake := Vector2.ZERO
	if id == player.belt.denied_item:
		shake = BlockArt.shake_offset(player.belt.denied_tick)
	if not _charges.has(id):
		_charges[id] = HudCount.new()
	var charges: HudCount = _charges[id]
	charges.follow(player.belt.charges_left(id))
	return [
		action,
		shake,
		Input.is_action_pressed(action),
		Item.shown(player.tool_bits(), id),
		charges.value,
		player.belt.max_charges(id),
		charges.value - charges.before if charges.since_rise() < FRESH_TICKS else 0,
	]


func _draw_buttons(
	panel: HudPanel, held: bool, locked: bool, strong: bool, slots: Array, sparks: Array
) -> void:
	if _buttons_of.has(&"attack"):
		var sword_center := _draw_button(panel, "", _center_of(&"attack"), held)
		ToolIcons.draw_sword(panel, sword_center, locked)
		# A espada forte mostra o selo x2, como as outras melhorias.
		if strong and not locked:
			ToolIcons.draw(panel, Item.Id.STRONG_SWORD, sword_center)
	for slot: Array in slots:
		_draw_slot.callv([panel] + slot)
	for spark: Array in sparks:
		_draw_spark(panel, spark[0], spark[1], spark[2])


## O botão, em cima ou apertado, e devolve o meio dele, que desce quando apertado.
func _draw_button(panel: HudPanel, letter: String, center: Vector2, held: bool) -> Vector2:
	ToolIcons.draw_button(panel, letter, &"held" if held else &"ready", center)
	return center + HELD_DROP if held else center


func _draw_slot(
	panel: HudPanel,
	action: StringName,
	shake: Vector2,
	held: bool,
	id: int,
	left: int,
	maximum: int,
	fresh: int
) -> void:
	var center := _center_of(action) + shake
	var letter := _letter_of(action)
	if id == Item.Id.NONE:
		ToolIcons.draw_button(panel, letter, &"empty", center)
		return
	ToolIcons.draw_on_button(panel, letter, id, _draw_button(panel, letter, center, held))
	if left == 0:
		ToolIcons.draw_button(panel, letter, &"spent", center)
	_draw_charges(panel, center, action, left, maximum, fresh)


## Item novo fora dos botões, ainda não visto no menu, e o quadro da luz que pulsa
## atrás dele. Some quando o jogador abre o menu.
func _hint_state(player: Player) -> Array:
	var id := Loadout.unseen_item(player.has_tool)
	return [id, SELECT_TAB.frame(&"pulse", Clock.tick) if id != Item.Id.NONE else -1]


## Acima dos botões, o lembrete de que o Select abre o menu de itens, com o
## ícone do item novo.
func _draw_select_hint(panel: HudPanel, id: int, glow: int) -> void:
	_buttons.covers.clear()
	for action: StringName in _buttons_of:
		var area := SHOULDER_AREA if _letter_of(action) else BUTTON_AREA
		_buttons.covers.append(Rect2(_center_of(action) + area.position, area.size))
	if id == Item.Id.NONE:
		return
	_buttons.covers.append(HINT_AREA)
	var corner := HINT_AREA.position
	SELECT_TAB.draw(panel, glow, corner)
	ToolIcons.draw(panel, id, corner + HINT_ICON)
	panel.draw_string(
		Fonts.SMALL,
		corner + HINT_TEXT,
		SELECT_HINT,
		HORIZONTAL_ALIGNMENT_LEFT,
		-1,
		Fonts.SMALL_SIZE,
		MenuKit.TEXT
	)


## Com a coleira de fusão, uma pequena faísca entre cada dois botões cujos
## itens combinam (items/fusion.gd): o meio, o tamanho e se há carga. Pisca
## devagar, para não chamar demais. Sem carga para a combinação (a bazuca pede
## 3 chamas e 1 bomba), a faísca fica apagada e parada.
func _sparks_state(player: Player) -> Array[Array]:
	var sparks: Array[Array] = []
	for pair: Array in Fusion.slot_combos(player):
		if _buttons_of.has(pair[0]) and _buttons_of.has(pair[1]):
			var charged := Fusion.combo_ready(player, pair[2])
			var arm := 3.0 if charged and posmod(Clock.tick, 40) < 20 else 2.0
			for middle: Vector2 in _spark_places(pair[0], pair[1]):
				sparks.append([middle.floor(), arm, charged])
	return sparks


## No meio de dois botões vizinhos. Entre dois que têm outro no caminho, uma na beira de
## cada um, do lado do par.
func _spark_places(one: StringName, other: StringName) -> Array[Vector2]:
	var here := _center_of(one)
	var there := _center_of(other)
	if here.distance_to(there) < NEIGHBORS:
		return [(here + there) / 2.0]
	var way := here.direction_to(there)
	return [here + way * _rim_of(one, way), there - way * _rim_of(other, way)]


## Do meio do botão à faísca na beira dele, para o lado de way.
func _rim_of(action: StringName, way: Vector2) -> float:
	if _letter_of(action).is_empty():
		return SPARK_REACH
	var reach := SHOULDER_REACH / way.abs()
	return minf(reach.x, reach.y)


func _draw_spark(panel: HudPanel, middle: Vector2, arm: float, charged: bool) -> void:
	var color := SPARK_COLOR if charged else SPARK_SPENT
	panel.draw_rect(Rect2(middle - Vector2(arm, 0.0), Vector2(arm * 2.0 + 1.0, 1.0)), color)
	panel.draw_rect(Rect2(middle - Vector2(0.0, arm), Vector2(1.0, arm * 2.0 + 1.0)), color)
	panel.draw_rect(Rect2(middle, Vector2.ONE), SPARK_CORE if charged else color)


## As cargas, do lado de fora do botão: de pé nos lados, e deitadas em cima e embaixo. As
## gastas ficam no alto da coluna ou à direita da fila, e as que acabaram de voltar, junto
## delas, em branco.
func _draw_charges(
	panel: HudPanel, center: Vector2, action: StringName, left: int, maximum: int, fresh: int
) -> void:
	var outward: Vector2 = BUTTONS[_buttons_of[action]][1]
	var reach := SHOULDER_CHARGES_REACH if _letter_of(action) else CHARGES_REACH
	var step := Vector2(0.0, CHARGE_STEP) if outward.x else Vector2(-CHARGE_STEP, 0.0)
	var first := outward * reach - step * (maximum - 1) / 2.0
	for i: int in maximum:
		var clip := &"full"
		if i < maximum - left:
			clip = &"spent"
		elif i < maximum - left + fresh:
			clip = &"fresh"
		var corner := ArtTexture.pixel(center + first + step * i - HALF_CHARGE)
		CHARGES.draw(panel, CHARGES.frame(clip, 0), corner)


## Minimapa das salas já visitadas, no canto inferior esquerdo. O papel com elas é
## pintado de novo quando aparece uma sala, uma fica limpa ou se abre uma porta.
func _draw_map(
	panel: HudPanel, chapter: Chapter, visited: int, safe: int, doors: int, lit: Rect2i
) -> void:
	if _mapped != [chapter, visited, safe, doors]:
		_mapped = [chapter, visited, safe, doors]
		_minimap = Minimap.new(chapter)
	var area := Rect2(MINIMAP_CORNER - Vector2(0.0, _minimap.size.y), _minimap.size)
	panel.covers = [area]
	_minimap.draw(panel, area.position, lit)
