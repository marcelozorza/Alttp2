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
## acabam.
##
## A vida são corações de dois pontos, cheios, pela metade ou vazios, e com
## mais de HEALTH_ROW corações passa a ocupar duas linhas (pedido de Marcelo
## em 2026-11-07: "corações na barra lá em cima, mas ossos que dão a energia").
##
## O cronômetro mostra, no jogo contínuo, o tempo do jogo inteiro desde o Novo
## jogo, e no treino o do capítulo (pedidos de Marcelo em 2026-11-07).

const HEARTS := preload("res://art/hearts.res")
const BAR := preload("res://art/ui_bar.res")
## Passo entre dois corações na linha e entre as duas linhas.
const HEART_STEP := Vector2(18.0, 16.0)
const HEART_CLIPS: Array[StringName] = [&"empty", &"half", &"full"]
## Canto do primeiro coração, com uma linha só e com duas.
const HEARTS_TOP := Vector2(0.0, 2.0)
const HEARTS_TOP_TWO_ROWS := Vector2(0.0, -6.0)
## Corações que cabem numa linha, antes do cronômetro.
const HEALTH_ROW := 12
## Altura da aba das chaves, pendurada sob a barra, embaixo dos corações.
const KEYS_TAB_HEIGHT := 30.0
## Chave e número apagados, quando não há nenhuma.
const NO_KEY_TINT := Color(0.62, 0.62, 0.68, 1.0)
const TEXT_COLOR := Color("f4f1ea")
const BUTTON_RADIUS := 16.0
const CHARGE_COLOR := Color("fbd45e")
const SPENT_CHARGE_COLOR := Color("403f54")
const CHARGE_EDGE := Color("120d18")
const CHARGE_SIZE := Vector2(4.0, 4.0)
## Um pixel de arte.
const PIXEL := 1.0 / ArtTexture.DENSITY
## Distância vertical entre duas cargas.
const CHARGE_STEP := 6.0
## Faísca da coleira de fusão entre dois botões que combinam.
const SPARK_COLOR := Color("fff4b8")
const SPARK_CORE := Color("ffffff")
## Faísca de uma combinação sem carga para sair agora.
const SPARK_SPENT := Color("5b688b")
## Tamanho da barra do capítulo, a largura toda da tela.
const BAR_SIZE := Vector2(640.0, 40.0)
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
## Canto inferior esquerdo do minimapa, relativo ao HUD, e a moldura em volta.
const MINIMAP_CORNER := Vector2(6.0, 338.0)
const MINIMAP_FRAME := 6.0
## Lembrete do Select, acima do losango dos botões: o texto, o canto direito e
## a altura do meio, a partir do centro do losango, e o ciclo do pisca.
const SELECT_HINT := "SELECT"
const HINT_RIGHT := 48.0
const HINT_TOP := -64.0
const HINT_BLINK_TICKS := 60

## Ligado, desenha a barra de fundo do capítulo, que esconde a sala vizinha.
@export var show_bar := false

## Centro do botão de cada ação, lido do mapa de entrada do projeto. Assim o
## HUD acompanha uma troca de botões feita no editor, em Configurações do
## Projeto, aba Mapa de Entrada. Uma ação sem botão de face fica de fora.
var _button_centers := {}
## Passo de física do último redesenho. Tudo o que o HUD mostra muda no passo
## de física, então redesenhar mais de uma vez por passo, num monitor acima de
## 60 Hz, é trabalho à toa (lag no PC, 2026-11-20). O contador do Godot segue
## com o jogo parado, para o pisca do minimapa continuar na pausa.
var _drawn_frame := -1


func _ready() -> void:
	_find_button_center(&"attack")
	for action: StringName in Loadout.SLOTS:
		_find_button_center(action)


func _process(_delta: float) -> void:
	var frame := Engine.get_physics_frames()
	if frame != _drawn_frame:
		_drawn_frame = frame
		queue_redraw()


func _draw() -> void:
	if show_bar:
		draw_texture(BAR, -position)
	var player := get_tree().get_first_node_in_group("player") as Player
	var chapter := get_tree().get_first_node_in_group("chapter") as Chapter
	if player:
		_draw_health(player)
		_draw_buttons(player)
		if chapter:
			_draw_keys(player)
	var text := ""
	if chapter:
		var time: String = chapter.time_text()
		if Progress.active:
			time = GameMath.time_text(Progress.run_ticks)
		text = "%s   %s" % [chapter.mode_text(), time]
		_draw_minimap(chapter)
	elif Progress.active:
		text = GameMath.time_text(Progress.run_ticks)
	if not text.is_empty():
		draw_string(
			Fonts.SMALL,
			Vector2(300.0, 17.0),
			text,
			HORIZONTAL_ALIGNMENT_RIGHT,
			324.0,
			Fonts.SMALL_SIZE,
			TEXT_COLOR
		)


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


## Um coração a cada dois pontos de vida máxima, cheio, pela metade ou vazio.
func _draw_health(player: Player) -> void:
	var hearts := ceili(player.max_health / 2.0)
	var top := HEARTS_TOP if hearts <= HEALTH_ROW else HEARTS_TOP_TWO_ROWS
	for i: int in hearts:
		var points := clampi(player.health - i * 2, 0, 2)
		var cell := Vector2(i % HEALTH_ROW, floori(float(i) / HEALTH_ROW))
		HEARTS.draw(self, HEARTS.frame(HEART_CLIPS[points], 0), top + cell * HEART_STEP)


## O ícone da chave com o número de chaves ao lado, apagado quando é zero, e a
## chave grande depois, quando o personagem a tem. Fica numa aba escura
## pendurada sob a barra do alto, embaixo dos corações, para ler bem sobre
## qualquer chão (pedido de Marcelo em 2026-11-13, depois de uma passagem
## pela aba acima do minimapa no mesmo dia).
func _draw_keys(player: Player) -> void:
	var tint := Color.WHITE if player.keys > 0 else NO_KEY_TINT
	var font := Fonts.SMALL
	var text := "x%d" % player.keys
	var text_width := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, Fonts.SMALL_SIZE).x
	var boss_key := player.has_tool(Item.Id.BOSS_KEY)
	var width := ceilf((36.0 + text_width + (28.0 if boss_key else 8.0)) / 2.0) * 2.0
	var tab := Rect2(0.0, BAR_SIZE.y - position.y - 2.0, width, KEYS_TAB_HEIGHT)
	Frames.draw(self, &"tab", tab)
	var middle := tab.position.y + KEYS_TAB_HEIGHT / 2.0
	ToolIcons.draw(self, Item.Id.KEY, Vector2(18.0, middle), tint)
	draw_string(
		font,
		Vector2(32.0, middle + 5.0),
		text,
		HORIZONTAL_ALIGNMENT_LEFT,
		-1,
		Fonts.SMALL_SIZE,
		tint
	)
	if boss_key:
		ToolIcons.draw(self, Item.Id.BOSS_KEY, Vector2(46.0 + text_width, middle))


func _draw_buttons(player: Player) -> void:
	if _button_centers.has(&"attack"):
		var sword_center: Vector2 = _button_centers[&"attack"]
		ToolIcons.draw_pad(self, &"ready", sword_center)
		ToolIcons.draw_sword(self, sword_center, player.is_sword_locked())
		# A espada forte mostra o selo x2, como as outras melhorias.
		if player.has_tool(Item.Id.STRONG_SWORD) and not player.is_sword_locked():
			ToolIcons.draw(self, Item.Id.STRONG_SWORD, sword_center)
	# Cada botão de item mostra o item que o menu de itens pôs nele.
	for action: StringName in Loadout.SLOTS:
		if not _button_centers.has(action):
			continue
		var center: Vector2 = _button_centers[action]
		var id := Loadout.item_for(action)
		if id != Item.Id.NONE and id == player.denied_tool:
			center += BlockArt.shake_offset(player.denied_tick)
		if id == Item.Id.NONE or not player.has_tool(id):
			ToolIcons.draw_pad(self, &"empty", center)
			continue
		var left := player.charges_left(id)
		ToolIcons.draw_pad(self, &"ready", center)
		ToolIcons.draw(self, _shown_item(player, id), center)
		if left == 0:
			ToolIcons.draw_pad(self, &"spent", center)
		_draw_charges(center, left, player.max_charges(id))
	_draw_fusion_sparks(player)
	_draw_select_hint(player)


## Item novo fora dos botões, ainda não visto no menu: acima do losango, o
## lembrete piscando de que o Select abre o menu de itens, com o ícone do
## item. Some quando o jogador abre o menu.
func _draw_select_hint(player: Player) -> void:
	var id := Loadout.unseen_item(player.has_tool)
	if id == Item.Id.NONE or posmod(Clock.tick, HINT_BLINK_TICKS) >= HINT_BLINK_TICKS * 2 / 3:
		return
	var font := Fonts.SMALL
	var width := (
		font.get_string_size(SELECT_HINT, HORIZONTAL_ALIGNMENT_LEFT, -1, Fonts.SMALL_SIZE).x
	)
	var right := BUTTONS_CENTER.x + HINT_RIGHT
	var top := BUTTONS_CENTER.y + HINT_TOP
	var left := floorf((right - width - 46.0) / 2.0) * 2.0
	Frames.draw(self, &"panel", Rect2(left, top - 18.0, right + 10.0 - left, 36.0))
	ToolIcons.draw(self, id, Vector2(left + 22.0, top))
	draw_string(
		font,
		Vector2(right - width, top + 5.0),
		SELECT_HINT,
		HORIZONTAL_ALIGNMENT_LEFT,
		-1,
		Fonts.SMALL_SIZE,
		TEXT_COLOR
	)


## Com a coleira de fusão, uma pequena faísca entre cada dois botões cujos
## itens combinam (items/fusion.gd). Pisca devagar, para não chamar demais.
func _draw_fusion_sparks(player: Player) -> void:
	for pair: Array in Fusion.slot_combos(player):
		if not _button_centers.has(pair[0]) or not _button_centers.has(pair[1]):
			continue
		var middle: Vector2 = (_button_centers[pair[0]] + _button_centers[pair[1]]) / 2.0
		middle = middle.floor()
		# Sem carga para a combinação (a bazuca pede 3 chamas e 1 bomba), a
		# faísca fica apagada e parada.
		var ready := Fusion.combo_ready(player, pair[2])
		var arm := 3.0 if ready and posmod(Clock.tick, 40) < 20 else 2.0
		var color := SPARK_COLOR if ready else SPARK_SPENT
		draw_rect(Rect2(middle + Vector2(-arm, 0.0), Vector2(arm * 2.0 + 1.0, 1.0)), color)
		draw_rect(Rect2(middle + Vector2(0.0, -arm), Vector2(1.0, arm * 2.0 + 1.0)), color)
		draw_rect(Rect2(middle, Vector2.ONE), SPARK_CORE if ready else color)


## Item desenhado no botão da ferramenta: a melhoria, se o personagem a tem.
func _shown_item(player: Player, id: int) -> int:
	if id == Item.Id.BOMB and player.has_tool(Item.Id.STRONG_BOMB):
		return Item.Id.STRONG_BOMB
	if id == Item.Id.FIRE and player.has_tool(Item.Id.STRONG_FIRE):
		return Item.Id.STRONG_FIRE
	if id == Item.Id.SPRING and player.has_tool(Item.Id.STRONG_SPRING):
		return Item.Id.STRONG_SPRING
	return id


## Coluna de cargas ao lado do botão, do lado de fora do losango. Os botões do
## meio, de cima e de baixo, usam o lado direito. As cargas gastas ficam no
## alto da coluna.
func _draw_charges(center: Vector2, left: int, maximum: int) -> void:
	if maximum <= 0:
		return
	var x := center.x + BUTTON_RADIUS + 4.0
	if center.x < BUTTONS_CENTER.x:
		x = center.x - BUTTON_RADIUS - 4.0 - CHARGE_SIZE.x
	var top := floorf(center.y - ((maximum - 1) * CHARGE_STEP + CHARGE_SIZE.y) / 2.0)
	for i: int in maximum:
		var color := CHARGE_COLOR if i >= maximum - left else SPENT_CHARGE_COLOR
		var spot := Rect2(Vector2(x, top + i * CHARGE_STEP), CHARGE_SIZE)
		draw_rect(spot.grow(PIXEL), CHARGE_EDGE)
		draw_rect(spot, color)


## Minimapa das salas já visitadas, no canto inferior esquerdo, sobre um fundo
## escuro.
func _draw_minimap(chapter: Chapter) -> void:
	var size := Minimap.rooms_size(chapter, Minimap.HUD_CELL)
	var origin := MINIMAP_CORNER - Vector2(0.0, size.y)
	Frames.draw(self, &"panel", Rect2(origin, size).grow(MINIMAP_FRAME))
	Minimap.draw_rooms(self, chapter, origin, Minimap.HUD_CELL)
