class_name SeedCard
extends Button
## Uma semente na cartela do Randomizado (ui/seed_screen.gd): o número dela, um bicho do jogo
## de ícone, um check quando já foi vencida e o melhor tempo (pedido de Marcelo em 2027-01-01:
## "cada uma um íconezinho. E quando ela jogou, marca um X em cima, sei lá, um check").
##
## Os bichos seguem a ordem da cartela: o Giorgino na 1, os inimigos comuns nas mais
## tranquilas e os chefes nas mais difíceis, com o rei de ferro na última.

const SIZE := Vector2(102.0, 52.0)
## Folha e sequência do ícone de cada semente, na ordem da cartela.
const CREATURES := [
	["giorgino", &"idle_down"],
	["minion", &"idle_down"],
	["bat", &"idle_down"],
	["snake", &"idle_down"],
	["armadillo", &"idle_down"],
	["ice_cube", &"idle_down"],
	["monkey", &"idle_down"],
	["stalactite", &"idle_down"],
	["wolf", &"idle_down"],
	["crab_shell", &"walk_down"],
	["crab_thick", &"walk_down"],
	["sentinel_shell", &"walk_down"],
	["sentinel_frost", &"walk_down"],
	["scarecrow_shell", &"walk_down"],
	["cerberus_shell", &"walk_down"],
	["panther", &"walk_down"],
	["gorilla", &"idle_down"],
	["gargoyle", &"perch_down"],
	["drill_mole", &"idle_down"],
	["iron_king_armor", &"walk_down"],
]
## O espaço do bicho, no lado direito do cartão, e a altura dos pés.
const ICON_BOX := Vector2(44.0, 40.0)
const ICON_RIGHT := 4.0
const ICON_FOOT := 6.0
const NUMBER_AT := Vector2(8.0, 22.0)
const TIME_AT := Vector2(8.0, 44.0)
## O check, em pixels de arte: 1 é o verde, e o contorno escuro vem em volta.
const CHECK := [
	"......11",
	".....111",
	"1...111.",
	"11.111..",
	"11111...",
	".111....",
	"..1.....",
]
const CHECK_AT := Vector2(84.0, 5.0)
const CHECK_COLOR := Color("5fd35f")
const CHECK_EDGE := Color("1d2a1a")
const BEATEN_COLOR := MenuKit.FOCUS
const OPEN_COLOR := Color("b9bfd0")

## O número da semente, de 1 em diante.
var number := 1
var _sheet: SpriteSheet
var _clip := &""


func _init(seed_number: int) -> void:
	number = seed_number
	# O texto fica para os testes acharem o cartão. Quem o desenha é o _draw, no canto.
	text = str(number)
	custom_minimum_size = SIZE
	for state: StringName in MenuKit.BOXES:
		add_theme_stylebox_override(state, Frames.make(MenuKit.BOXES[state]))
	for state: StringName in MenuKit.COLORS:
		add_theme_color_override(state, Color.TRANSPARENT)
	var creature: Array = CREATURES[(number - 1) % CREATURES.size()]
	_sheet = load("res://art/%s.res" % creature[0]) as SpriteSheet
	_clip = creature[1]
	pressed.connect(Sfx.play.bind(&"menu_confirm"))
	focus_entered.connect(queue_redraw)
	focus_exited.connect(queue_redraw)


func _draw() -> void:
	var beaten := SeedDeck.is_beaten(number)
	var lit := has_focus()
	draw_string(
		Fonts.BIG,
		NUMBER_AT,
		str(number),
		HORIZONTAL_ALIGNMENT_LEFT,
		-1,
		Fonts.BIG_SIZE,
		MenuKit.FOCUS if lit else MenuKit.TEXT
	)
	var time := "--:--"
	if beaten:
		time = GameMath.played_text(SeedDeck.best_ticks(number))
	draw_string(
		Fonts.SMALL,
		TIME_AT,
		time,
		HORIZONTAL_ALIGNMENT_LEFT,
		-1,
		Fonts.SMALL_SIZE,
		BEATEN_COLOR if beaten else OPEN_COLOR
	)
	_draw_creature()
	if beaten:
		_draw_check()


## O bicho em pé no canto de baixo à direita, encolhido para caber, se for grande.
func _draw_creature() -> void:
	var index := _sheet.frame(_clip, 0)
	var body := _sheet.bounds(index)
	var shrink := minf(1.0, minf(ICON_BOX.x / body.size.x, ICON_BOX.y / body.size.y))
	var foot := Vector2(size.x - ICON_RIGHT - ICON_BOX.x / 2.0, size.y - ICON_FOOT)
	# Os pés do desenho na base do espaço, e o meio dele no meio do espaço.
	var origin := foot - Vector2(body.get_center().x, body.end.y) * shrink
	draw_set_transform(ArtTexture.pixel(origin), 0.0, Vector2(shrink, shrink))
	_sheet.draw(self, index)
	draw_set_transform(Vector2.ZERO)


func _draw_check() -> void:
	var dot := ArtTexture.PIXEL * 3.0
	for pass_index: int in 2:
		for row: int in CHECK.size():
			for column: int in CHECK[row].length():
				if CHECK[row][column] != "1":
					continue
				var corner := CHECK_AT + Vector2(column, row) * dot
				if pass_index == 0:
					draw_rect(
						Rect2(corner - Vector2.ONE * dot, Vector2.ONE * dot * 3.0), CHECK_EDGE
					)
				else:
					draw_rect(Rect2(corner, Vector2.ONE * dot), CHECK_COLOR)
