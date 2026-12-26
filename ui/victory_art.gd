class_name VictoryArt
extends Vista
## Cena da tela de vitória: a manhã seguinte à noite do título (TitleArt). O
## sol nasce atrás do Giorgino grande, agora de coroa, com raios que giram,
## pássaros e uma chuva de papel picado.

const HERO_AT := Vector2(170.0, 212.0)
## Quanto ele sobe de trás do morro ao chegar.
const HERO_RISE := 190.0
const SUN := Vector2(170.0, 188.0)
const SUN_RADIUS := 100.0
const RAYS_REACH := 430.0
const RAYS_COLOR := Color(1.0, 0.86, 0.52, 0.42)
const GROVE: Dictionary[StringName, Vector2] = {
	&"fir_b": Vector2(494.0, 316.0),
	&"bush_a": Vector2(460.0, 324.0),
	&"oak": Vector2(558.0, 324.0),
	&"fir_a": Vector2(22.0, 328.0),
	&"bush_b": Vector2(520.0, 338.0),
	&"fir_c": Vector2(618.0, 340.0),
	&"bush_d": Vector2(600.0, 360.0),
	&"bush_c": Vector2(20.0, 364.0),
}
## Papel picado: as sequências, quantos caem ao mesmo tempo e quanto cada um
## anda para baixo por tick, do mais lento ao mais rápido.
const PAPERS: Array[StringName] = [
	&"confetti_red",
	&"confetti_gold",
	&"confetti_blue",
	&"confetti_green",
	&"ribbon_gold",
	&"confetti_magenta",
	&"confetti_fur",
	&"ribbon_red",
	&"confetti_gold",
	&"ribbon_blue",
]
const PAPER_COUNT := 130
const PAPER_FALL := Vector2(0.9, 1.7)
const PAPER_SWAY := 9.0
## Folga acima e abaixo da tela, para o papel não surgir nem sumir à vista.
const PAPER_MARGIN := 12.0
## Bando em V que cruza o céu: o lugar de cada um atrás do primeiro, a
## velocidade e quanto o bando demora para voltar.
const FLOCK: Array[Vector2] = [
	Vector2.ZERO,
	Vector2(-17.0, 8.0),
	Vector2(-16.0, -10.0),
	Vector2(-35.0, 17.0),
	Vector2(-33.0, -19.0),
	Vector2(-52.0, 24.0),
]
const FLOCK_START := Vector2(-20.0, 74.0)
const FLOCK_SPEED := Vector2(0.62, -0.035)
const FLOCK_EVERY := 1260


func _init() -> void:
	super()
	_add_still(load("res://art/victory_sky.res") as Texture2D)
	_add_clouds(load("res://art/victory_cloud_tones.res") as Texture2D, SUN.x)
	_add_still(load("res://art/victory_far.res") as Texture2D, FAR_TOP)
	add_child(Rays.new(SUN, SUN_RADIUS * 0.8, RAYS_REACH, RAYS_COLOR))
	_add_canvas(_draw_flock)
	var hero := SheetPlayer.new(load("res://art/victory_hero.res") as SpriteSheet, &"idle")
	hero.position = HERO_AT + Vector2(0.0, HERO_RISE)
	add_child(hero)
	_add_still(load("res://art/victory_hill.res") as Texture2D, HILL_TOP)
	_add_grove(load("res://art/victory_trees.res") as SpriteSheet, GROVE)
	_add_canvas(_draw_papers)
	hero.ready.connect(_raise.bind(hero), CONNECT_ONE_SHOT)


func _raise(hero: Node2D) -> void:
	var tween := hero.create_tween().set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tween.tween_property(hero, "position", HERO_AT, 0.7).set_delay(0.25)


func _draw_flock(canvas: Node2D) -> void:
	var lead := FLOCK_START + FLOCK_SPEED * (_ticks % FLOCK_EVERY)
	for i: int in FLOCK.size():
		var bob := sin(_ticks * 0.05 + i * 1.9) * 2.0
		var at := ArtTexture.pixel(lead + FLOCK[i] + Vector2(0.0, bob))
		Air.SHEET.draw(canvas, Air.SHEET.frame(&"bird", _ticks + i * 7), at)


## Nenhum papel guarda estado: o lugar de cada um sai do número dele e do
## tempo, e quem passa do chão volta por cima.
func _draw_papers(canvas: Node2D) -> void:
	var tall := Stage.SCREEN.y + 2.0 * PAPER_MARGIN
	for i: int in PAPER_COUNT:
		var spread := Vector2(fposmod(i * Air.SPREAD.x, 1.0), fposmod(i * Air.SPREAD.y, 1.0))
		var fallen := _ticks * lerpf(PAPER_FALL.x, PAPER_FALL.y, spread.y) - spread.x * tall
		# A chuva começa em cima: ninguém aparece no meio da tela.
		if fallen < 0.0:
			continue
		var sway := sin(_ticks * 0.035 + i * 2.4) * PAPER_SWAY
		var at := Vector2(spread.y * Stage.SCREEN.x + sway, fposmod(fallen, tall) - PAPER_MARGIN)
		var clip := PAPERS[i % PAPERS.size()]
		Air.SHEET.draw(canvas, Air.SHEET.frame(clip, _ticks + i * 11), ArtTexture.pixel(at))
