class_name TitleArt
extends Control
## Arte da tela de título: o logotipo no alto e, embaixo, uma faixa do mundo
## de chegada com o Giorgino entre as árvores, tudo com os desenhos do jogo.

const SKY := Color("1b1926")
const LOGO := preload("res://art/logo.svg")
const PAW := preload("res://art/title_paw.svg")
## Retrato do Jorginho, grande, no meio do céu, saindo de trás da grama
## (montagem que Marcelo mandou em 2026-11-13). A grama cobre a base dele.
const PORTRAIT := preload("res://art/title_portrait.svg")
const PORTRAIT_SINK := 8.0
## Espaço entre o logotipo e a patinha à direita dele.
const PAW_GAP := 10.0
## Faixa de chão na régua do exterior (tools/art/exterior.py, 2026-12-09).
const GROUND := preload("res://ui/title_ground.png")
const TREE := preload("res://art/ext_tree.svg")
const BUSH := preload("res://art/ext_bush.svg")
const HERO := preload("res://art/giorgino_stand_down.svg")
const TILE := 32.0
const SCREEN := Vector2(640.0, 360.0)
## Pé de cada árvore e de cada moita, em pixels da tela.
const TREE_FEET := [
	Vector2(56.0, 318.0), Vector2(120.0, 350.0), Vector2(536.0, 352.0), Vector2(606.0, 344.0)
]  # gdlint: ignore=max-line-length
const BUSH_FEET := [Vector2(170.0, 318.0), Vector2(470.0, 322.0)]
const STARS := [
	Vector2(40.0, 30.0),
	Vector2(118.0, 70.0),
	Vector2(200.0, 22.0),
	Vector2(86.0, 150.0),
	Vector2(470.0, 26.0),
	Vector2(560.0, 84.0),
	Vector2(610.0, 30.0),
	Vector2(520.0, 160.0),
	Vector2(30.0, 220.0),
	Vector2(600.0, 230.0),
	Vector2(150.0, 250.0),
	Vector2(480.0, 262.0),
]  # gdlint: ignore=max-line-length


func _draw() -> void:
	for i: int in STARS.size():
		var color := Color("a9aac2") if i % 3 else Color("f7c53a")
		draw_rect(Rect2(STARS[i], Vector2(2.0, 2.0) if i % 4 == 0 else Vector2.ONE), color)
	var logo_size := LOGO.get_size()
	var left := floorf((SCREEN.x - logo_size.x - PAW_GAP - PAW.get_width()) / 2.0)
	draw_texture(LOGO, Vector2(left, 22.0))
	var paw_top := 22.0 + floorf((logo_size.y - PAW.get_height()) / 2.0)
	draw_texture(PAW, Vector2(left + logo_size.x + PAW_GAP, paw_top))
	var top := SCREEN.y - TILE * 2.0
	var portrait_size := PORTRAIT.get_size()
	var portrait_left := floorf((SCREEN.x - portrait_size.x) / 2.0)
	draw_texture(PORTRAIT, Vector2(portrait_left, top + PORTRAIT_SINK - portrait_size.y))
	draw_texture(GROUND, Vector2(0.0, top))
	for foot: Vector2 in BUSH_FEET:
		draw_texture(BUSH, foot - Vector2(BUSH.get_width() / 2.0, BUSH.get_height()))
	for foot: Vector2 in TREE_FEET:
		draw_texture(TREE, foot - Vector2(TREE.get_width() / 2.0, TREE.get_height()))
	draw_texture(HERO, Vector2(194.0, SCREEN.y - 60.0))
