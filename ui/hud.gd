extends Control
## HUD. No alto, numa barra, a vida e, no capítulo, o número do capítulo e o
## cronômetro. Sob a barra, numa aba, o contador de chaves pequenas, sempre à
## vista, mesmo em zero, e a chave grande depois de encontrada. No canto
## inferior direito, os quatro botões de face do controle num losango, cada um
## na posição do botão, com o ícone do que ele faz. No canto inferior esquerdo,
## no capítulo, o minimapa das salas já visitadas (ui/minimap.gd).
##
## A espada fica sempre no seu botão, com a lâmina magenta enquanto está
## travada. O botão de uma ferramenta que o personagem ainda não tem aparece
## apagado, e uma melhoria ganha o selo x2. Ao lado do botão de uma ferramenta
## com cargas, do lado de fora do losango, uma coluna de pontos mostra as
## cargas, que se apagam de cima para baixo, e o botão escurece quando elas
## acabam. As cargas que voltam acendem em branco, e o botão apertado afunda.
##
## O cronômetro mostra, no jogo contínuo, o tempo do jogo inteiro desde o Novo
## jogo, e no treino o do capítulo (pedidos de Marcelo em 2026-11-07).
##
## Cada parte é um HudPanel. Aqui se junta o que ela mostra (as funções que
## terminam em _state) e se desenha isso (as funções _draw_).

const BAR := preload("res://art/ui_bar.res")
## Altura da aba das chaves, pendurada sob a barra, embaixo dos corações.
const KEYS_TAB_HEIGHT := 30.0
## Chave e número apagados, quando não há nenhuma.
const NO_KEY_TINT := Color(0.62, 0.62, 0.68, 1.0)
## Do meio do ícone de uma chave ganha à cintilação dela.
const GLINT_AT := Vector2(6.0, -6.0)
const BUTTON_RADIUS := 16.0
const CHARGE_COLOR := Color("fbd45e")
const SPENT_CHARGE_COLOR := Color("403f54")
const CHARGE_EDGE := Color("120d18")
const CHARGE_SIZE := Vector2(4.0, 4.0)
## Distância vertical entre duas cargas e os ticks em que as que voltam ficam brancas.
const CHARGE_STEP := 6.0
const FRESH_TICKS := 14
const FRESH_COLOR := Color("fffdf6")
## Quanto o ícone desce com o botão apertado.
const HELD_DROP := Vector2(0.0, 2.0 * ArtTexture.PIXEL)
## Faísca da coleira de fusão entre dois botões que combinam.
const SPARK_COLOR := Color("fff4b8")
const SPARK_CORE := Color("ffffff")
## Faísca de uma combinação sem carga para sair agora.
const SPARK_SPENT := Color("5b688b")
## Tamanho da barra do capítulo, a largura toda da tela.
const BAR_SIZE := Vector2(Stage.SCREEN.x, CameraFollow.HUD_HEIGHT)
## Centro do losango dos botões, relativo ao HUD: canto inferior direito da
## tela, com espaço à direita para a coluna de cargas do botão da direita.
## Marcelo trocou o losango e o minimapa de lado em 2026-11-13.
const BUTTONS_CENTER := Vector2(572.0, 304.0)
## Posição de cada botão de face a partir do centro do losango, pelo índice do
## Godot, que segue a posição física do botão: 0 embaixo, 1 à direita, 2 à
## esquerda e 3 em cima.
const FACE_BUTTON_OFFSETS := [
	Vector2(0.0, 24.0), Vector2(24.0, 0.0), Vector2(-24.0, 0.0), Vector2(0.0, -24.0)
]
## Canto inferior esquerdo do minimapa, relativo ao HUD.
const MINIMAP_CORNER := Vector2(0.0, 344.0)
## Lembrete do Select, acima do losango dos botões: o texto, o canto direito e
## a altura do meio, a partir do centro do losango, e o ciclo do pisca.
const SELECT_HINT := "SELECT"
const HINT_RIGHT := 48.0
const HINT_TOP := -64.0
const HINT_BLINK_TICKS := 60
## Lugar do losango na tela e a folga em volta de quem passa por baixo de um
## painel.
const BUTTONS_AREA := Rect2(BUTTONS_CENTER - Vector2(46.0, 46.0), Vector2(92.0, 92.0))
const BODY_MARGIN := 8.0
## Fim e linha do cronômetro, a largura dos centésimos dele, em que os
## algarismos têm todos a mesma, a folga até o nome da dungeon e a que há em volta do
## texto, no rebaixo da barra.
const CLOCK_AT := Vector2(624.0 - ArtTexture.PIXEL, 17.0 - 2.0 * ArtTexture.PIXEL)
const HUNDREDTHS_WIDTH := 16.0
const CLOCK_GAP := 16.0
const CLOCK_MARGIN := 6.0

## Ligado, desenha a barra de fundo do capítulo, que esconde a sala vizinha.
@export var show_bar := false

## Centro do botão de cada ação, lido do mapa de entrada do projeto. Assim o
## HUD acompanha uma troca de botões feita no editor, em Configurações do
## Projeto, aba Mapa de Entrada. Uma ação sem botão de face fica de fora.
var _button_centers := {}
## Último passo de física conferido. Tudo o que o HUD mostra muda no passo de
## física, então conferir mais de uma vez por passo, num monitor acima de 60 Hz,
## é trabalho à toa (lag no PC, 2026-11-20).
var _drawn_frame := -1
## Os botões são conferidos num passo, e o resto, no outro.
var _is_buttons_turn := false
var _health := LifePanel.new()
var _keys := HudPanel.new(_draw_keys)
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


func _ready() -> void:
	for panel: HudPanel in [_health, _keys, _buttons, _map, _clock, _hundredths]:
		add_child(panel)
	_find_button_center(&"attack")
	for action: StringName in Loadout.SLOTS:
		_find_button_center(action)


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
		return
	var chapter := Chapter.find(get_tree())
	if chapter or Progress.active:
		var ticks := Progress.run_ticks if Progress.active else chapter.elapsed_ticks
		_clock.show_values([chapter, ticks / Engine.physics_ticks_per_second])
		_hundredths.show_values([GameMath.hundredths(ticks)])
	if player:
		_health.show_life(player.health, player.max_health)
		if chapter:
			_small_keys.follow(player.keys)
			_boss_keys.follow(int(player.has_tool(Item.Id.BOSS_KEY)))
			_keys.show_values([_key_state(_small_keys), _key_state(_boss_keys)])
		var bodies := _bodies_on_screen(player, chapter)
		for panel: HudPanel in [_keys, _buttons, _map]:
			panel.make_way(bodies)
	if chapter:
		var room := chapter.rooms.current if Minimap.blink_on() else Rect2i()
		# Uma chave a menos é uma porta que se abriu.
		_map.show_values(
			[chapter, chapter.rooms.visited.size(), player.keys if player else 0, room]
		)


## Lugar na tela do Giorgino e dos inimigos da sala dele.
func _bodies_on_screen(player: Player, chapter: Chapter) -> Array[Rect2]:
	var bodies: Array[Rect2] = [player.area()]
	if chapter:
		bodies.append_array(chapter.rooms.foe_areas())
	var view := Transform2D(0.0, -position) * player.get_canvas_transform()
	for i: int in bodies.size():
		bodies[i] = view * bodies[i].grow(BODY_MARGIN)
	return bodies


func _find_button_center(action: StringName) -> void:
	for event: InputEvent in InputMap.action_get_events(action):
		var button := event as InputEventJoypadButton
		if not button:
			continue
		var index: int = button.button_index
		if index >= 0 and index < FACE_BUTTON_OFFSETS.size():
			var offset: Vector2 = FACE_BUTTON_OFFSETS[index]
			_button_centers[action] = BUTTONS_CENTER + offset
			return


## O nome da dungeon e o tempo até os segundos, num rebaixo da barra da largura
## deles. Os centésimos, que mudam sempre, são outra parte, para o resto do texto
## não ser montado de novo.
func _draw_clock(panel: HudPanel, chapter: Chapter, seconds: int) -> void:
	var time := GameMath.seconds_text(seconds * Engine.physics_ticks_per_second)
	var place := chapter.mode_text() if chapter else ""
	# O alinhamento conta a largura do texto em pixels inteiros, para cima, e a
	# dos dois pontos tem fração.
	var right := CLOCK_AT.x - HUNDREDTHS_WIDTH + ArtTexture.PIXEL
	var left := right - _text_width(time)
	if place:
		left -= CLOCK_GAP
		panel.draw_slot(left - _text_width(place) - CLOCK_MARGIN, CLOCK_AT.x + CLOCK_MARGIN)
		_write_clock(panel, place, left)
	else:
		panel.draw_slot(left - CLOCK_MARGIN, CLOCK_AT.x + CLOCK_MARGIN)
	_write_clock(panel, time, right)


static func _text_width(text: String) -> float:
	return Fonts.SMALL.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, Fonts.SMALL_SIZE).x


func _draw_hundredths(panel: HudPanel, hundredths: int) -> void:
	_write_clock(panel, "%02d" % hundredths, CLOCK_AT.x)


func _write_clock(panel: HudPanel, text: String, right: float) -> void:
	panel.draw_string(
		Fonts.SMALL,
		Vector2(0.0, CLOCK_AT.y),
		text,
		HORIZONTAL_ALIGNMENT_RIGHT,
		right,
		Fonts.SMALL_SIZE,
		MenuKit.TEXT
	)


## Quantas chaves há, quanto o ícone delas sai do lugar e a cintilação dele.
func _key_state(count: HudCount) -> Array:
	return [count.value, count.jolt(), count.glint()]


## O ícone da chave com o número de chaves ao lado, apagado quando é zero, e a
## chave grande depois, quando o personagem a tem. Fica numa aba escura
## pendurada sob a barra do alto, da mesma madeira, embaixo dos corações, para
## ler bem sobre qualquer chão (pedido de Marcelo em 2026-11-13, depois de uma
## passagem pela aba acima do minimapa no mesmo dia).
func _draw_keys(panel: HudPanel, small: Array, boss: Array) -> void:
	var tint := Color.WHITE if small[0] > 0 else NO_KEY_TINT
	var font := Fonts.SMALL
	var text := "x%d" % small[0]
	var text_width := _text_width(text)
	var width := ceilf((36.0 + text_width + (28.0 if boss[0] else 8.0)) / 2.0) * 2.0
	panel.area = Rect2(0.0, BAR_SIZE.y - position.y - 2.0, width, KEYS_TAB_HEIGHT)
	Frames.draw(panel, &"tab", panel.area)
	var middle := panel.area.get_center().y
	_draw_key(panel, Item.Id.KEY, Vector2(18.0, middle), small, tint)
	panel.draw_string(
		font,
		Vector2(32.0, middle + 5.0),
		text,
		HORIZONTAL_ALIGNMENT_LEFT,
		-1,
		Fonts.SMALL_SIZE,
		tint
	)
	if boss[0]:
		_draw_key(panel, Item.Id.BOSS_KEY, Vector2(46.0 + text_width, middle), boss, Color.WHITE)


## O ícone de uma chave, com o que _key_state disse dela.
func _draw_key(panel: HudPanel, id: int, middle: Vector2, state: Array, tint: Color) -> void:
	var center: Vector2 = middle + state[1]
	ToolIcons.draw(panel, id, center, tint)
	if state[2] >= 0:
		HudCount.TWINKLE.draw(panel, state[2], ArtTexture.pixel(center + GLINT_AT))


## O que os quatro botões mostram: a espada, os itens, as faíscas e o lembrete.
func _buttons_state(player: Player) -> Array:
	var slots: Array[Array] = []
	for action: StringName in Loadout.SLOTS:
		if _button_centers.has(action):
			slots.append(_slot_state(player, action))
	return [
		Input.is_action_pressed(&"attack"),
		player.sword.is_locked(),
		player.has_tool(Item.Id.STRONG_SWORD),
		slots,
		_sparks_state(player),
		_hint_state(player),
	]


## Botão de item: onde ele está, já com o tremor de quando a ferramenta é
## negada, se está apertado, o item que o menu pôs nele, as cargas que restam, o
## máximo delas e quantas acabaram de voltar.
func _slot_state(player: Player, action: StringName) -> Array:
	var center: Vector2 = _button_centers[action]
	var id := Loadout.item_for(action)
	if id != Item.Id.NONE and id == player.belt.denied_item:
		center += BlockArt.shake_offset(player.belt.denied_tick)
	if id == Item.Id.NONE or not player.has_tool(id):
		return [center, false, Item.Id.NONE, 0, 0, 0]
	if not _charges.has(id):
		_charges[id] = HudCount.new()
	var charges: HudCount = _charges[id]
	charges.follow(player.belt.charges_left(id))
	return [
		center,
		Input.is_action_pressed(action),
		Item.shown(player.tool_bits(), id),
		charges.value,
		player.belt.max_charges(id),
		charges.value - charges.before if charges.since_rise() < FRESH_TICKS else 0,
	]


func _draw_buttons(
	panel: HudPanel, held: bool, locked: bool, strong: bool, slots: Array, sparks: Array, hint: int
) -> void:
	panel.area = BUTTONS_AREA
	if _button_centers.has(&"attack"):
		var sword_center := _draw_pad(panel, _button_centers[&"attack"], held)
		ToolIcons.draw_sword(panel, sword_center, locked)
		# A espada forte mostra o selo x2, como as outras melhorias.
		if strong and not locked:
			ToolIcons.draw(panel, Item.Id.STRONG_SWORD, sword_center)
	for slot: Array in slots:
		_draw_slot.callv([panel] + slot)
	for spark: Array in sparks:
		_draw_spark(panel, spark[0], spark[1], spark[2])
	if hint != Item.Id.NONE:
		_draw_select_hint(panel, hint)


## O botão, em cima ou apertado, e devolve o meio do ícone dele.
func _draw_pad(panel: HudPanel, center: Vector2, held: bool) -> Vector2:
	ToolIcons.draw_pad(panel, &"held" if held else &"ready", center)
	return center + HELD_DROP if held else center


func _draw_slot(
	panel: HudPanel, center: Vector2, held: bool, id: int, left: int, maximum: int, fresh: int
) -> void:
	if id == Item.Id.NONE:
		ToolIcons.draw_pad(panel, &"empty", center)
		return
	ToolIcons.draw(panel, id, _draw_pad(panel, center, held))
	if left == 0:
		ToolIcons.draw_pad(panel, &"spent", center)
	_draw_charges(panel, center, left, maximum, fresh)


## Item novo fora dos botões, ainda não visto no menu, na metade acesa do
## pisca. Some quando o jogador abre o menu.
func _hint_state(player: Player) -> int:
	if posmod(Clock.tick, HINT_BLINK_TICKS) >= HINT_BLINK_TICKS * 2 / 3:
		return Item.Id.NONE
	return Loadout.unseen_item(player.has_tool)


## Acima do losango, o lembrete de que o Select abre o menu de itens, com o
## ícone do item novo.
func _draw_select_hint(panel: HudPanel, id: int) -> void:
	var font := Fonts.SMALL
	var width := (
		font.get_string_size(SELECT_HINT, HORIZONTAL_ALIGNMENT_LEFT, -1, Fonts.SMALL_SIZE).x
	)
	var right := BUTTONS_CENTER.x + HINT_RIGHT
	var top := BUTTONS_CENTER.y + HINT_TOP
	var left := floorf((right - width - 46.0) / 2.0) * 2.0
	Frames.draw(panel, &"panel", Rect2(left, top - 18.0, right + 10.0 - left, 36.0))
	ToolIcons.draw(panel, id, Vector2(left + 22.0, top))
	panel.draw_string(
		font,
		Vector2(right - width, top + 5.0),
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
		if _button_centers.has(pair[0]) and _button_centers.has(pair[1]):
			var middle: Vector2 = (_button_centers[pair[0]] + _button_centers[pair[1]]) / 2.0
			var charged := Fusion.combo_ready(player, pair[2])
			var arm := 3.0 if charged and posmod(Clock.tick, 40) < 20 else 2.0
			sparks.append([middle.floor(), arm, charged])
	return sparks


func _draw_spark(panel: HudPanel, middle: Vector2, arm: float, charged: bool) -> void:
	var color := SPARK_COLOR if charged else SPARK_SPENT
	panel.draw_rect(Rect2(middle - Vector2(arm, 0.0), Vector2(arm * 2.0 + 1.0, 1.0)), color)
	panel.draw_rect(Rect2(middle - Vector2(0.0, arm), Vector2(1.0, arm * 2.0 + 1.0)), color)
	panel.draw_rect(Rect2(middle, Vector2.ONE), SPARK_CORE if charged else color)


## Coluna de cargas ao lado do botão, do lado de fora do losango. Os botões do
## meio, de cima e de baixo, usam o lado direito. As cargas gastas ficam no
## alto da coluna, e as que acabaram de voltar, logo abaixo, em branco.
func _draw_charges(panel: HudPanel, center: Vector2, left: int, maximum: int, fresh: int) -> void:
	if maximum <= 0:
		return
	var x := center.x + BUTTON_RADIUS + 4.0
	if center.x < BUTTONS_CENTER.x:
		x = center.x - BUTTON_RADIUS - 4.0 - CHARGE_SIZE.x
	var top := floorf(center.y - ((maximum - 1) * CHARGE_STEP + CHARGE_SIZE.y) / 2.0)
	for i: int in maximum:
		var color := CHARGE_COLOR
		if i < maximum - left:
			color = SPENT_CHARGE_COLOR
		elif i < maximum - left + fresh:
			color = FRESH_COLOR
		var spot := Rect2(Vector2(x, top + i * CHARGE_STEP), CHARGE_SIZE)
		panel.draw_rect(spot.grow(ArtTexture.PIXEL), CHARGE_EDGE)
		panel.draw_rect(spot, color)


## Minimapa das salas já visitadas, no canto inferior esquerdo. O papel com elas é
## pintado de novo quando aparece uma sala ou se abre uma porta.
func _draw_map(panel: HudPanel, chapter: Chapter, visited: int, keys: int, lit: Rect2i) -> void:
	if _mapped != [chapter, visited, keys]:
		_mapped = [chapter, visited, keys]
		_minimap = Minimap.new(chapter)
	panel.area = Rect2(MINIMAP_CORNER - Vector2(0.0, _minimap.size.y), _minimap.size)
	_minimap.draw(panel, panel.area.position, lit)
