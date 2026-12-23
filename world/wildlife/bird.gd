class_name Bird
extends Node2D
## Um passarinho do mundo de chegada, da torre ou do castelo final. No chão ele cisca,
## pula e olha em volta. Assustado, voa para fora da tela, e volta a pousar no mesmo
## lugar depois que o Giorgino se afasta. O bando (Flock) dá o passo de cada um e
## espalha o susto.
##
## É só desenho: não barra, não apanha e tem sorteio próprio, para não mexer no
## do jogo.

enum Mood { STAND, PECK, HOP, FLEE, AWAY, LAND }

const SHEET := preload("res://art/birds.res")
## Distância em que cada um se assusta, da mínima à máxima.
const NERVE := Vector2(44.0, 66.0)
## Voo: quanto anda e sobe por tick, e em quantos ticks já saiu da tela.
const SPEED := 2.8
const CLIMB := 1.6
const FLIGHT_TICKS := 190
## Para pousar de novo, os ticks longe e a distância do Giorgino.
const AWAY_TICKS := 420
const CALM := 150.0
## O pouso: de onde ele vem e em quantos ticks.
const APPROACH := Vector2(230.0, 110.0)
const LAND_TICKS := 90
## O pulo no chão: comprimento, altura, ticks e quanto pode subir ou descer.
const HOP_LENGTH := 10.0
const HOP_HEIGHT := 4.0
const HOP_TICKS := 11
const HOP_SLANT := 0.3
## Até onde ele se afasta do seu lugar para cima ou para baixo, em pixels.
const ROAM := 14.0
## Chance de cada ação no chão, de 0 a 1. O resto do tempo ele só olha.
const PECK_CHANCE := 0.45
const HOP_CHANCE := 0.30
const SHADOW := 12.0
## Acima desta altura ele não tem mais sombra e passa por cima das copas.
const TREETOPS := 24.0
const SKY_LAYER := 50

var _kind := ""
var _home := Vector2.ZERO
var _nerve := 0.0
var _dice := RandomNumberGenerator.new()
## A ação do momento: a sequência dela, quando começou e quantos ticks leva.
var _mood := Mood.STAND
var _clip := &""
var _began := 0
var _lasts := 0
var _height := 0.0
var _heading := Vector2.RIGHT
var _from := Vector2.ZERO
var _index := -1


static func of(kind: String, home: Vector2, luck: int) -> Bird:
	var bird := Bird.new()
	bird._kind = kind
	bird._home = home
	bird._dice.seed = luck
	bird._nerve = bird._dice.randf_range(NERVE.x, NERVE.y)
	bird._heading = Vector2.LEFT if bird._dice.randf() < 0.5 else Vector2.RIGHT
	bird._begin(Mood.STAND, "stand", bird._dice.randi_range(10, 90))
	bird.position = ArtTexture.pixel(home)
	return bird


func is_on_ground() -> bool:
	return _mood < Mood.FLEE


func is_flying() -> bool:
	return _mood == Mood.FLEE or _mood == Mood.LAND


func is_startled(danger: Vector2) -> bool:
	return is_on_ground() and danger.distance_to(position) < _nerve


## Foge para o lado oposto ao do susto, sempre mais de lado do que para cima.
func take_off(danger: Vector2, wait: int) -> void:
	var side := signf(position.x - danger.x)
	_heading = Vector2(side if side else 1.0, _dice.randf_range(-0.55, 0.1)).normalized()
	_begin(Mood.FLEE, "fly", FLIGHT_TICKS)
	_began += wait


func step(danger: Vector2) -> void:
	var elapsed := Clock.tick - _began
	match _mood:
		Mood.FLEE:
			_flee(elapsed)
		Mood.AWAY:
			if elapsed >= _lasts and danger.distance_to(_home) > CALM:
				_come_back()
		Mood.LAND:
			_land(float(elapsed) / LAND_TICKS)
		Mood.HOP when elapsed < _lasts:
			_hop(float(elapsed) / _lasts)
		_:
			if elapsed >= _lasts:
				_choose()
	var index := SHEET.frame(_clip, Clock.tick - _began)
	if index != _index:
		_index = index
		queue_redraw()


func _begin(mood: Mood, clip: String, lasts: int) -> void:
	_mood = mood
	_clip = StringName("%s_%s" % [_kind, clip])
	_lasts = lasts
	_began = Clock.tick


## A próxima coisa a fazer no chão.
func _choose() -> void:
	_rise(0.0)
	var luck := _dice.randf()
	if luck < PECK_CHANCE:
		var beat := SHEET.duration(StringName(_kind + "_peck"))
		_begin(Mood.PECK, "peck", beat * _dice.randi_range(1, 3))
	elif luck < PECK_CHANCE + HOP_CHANCE:
		# Quem se afastou do seu lugar pula de volta para ele.
		var away := _home - position
		var side := signf(away.x)
		if absf(away.x) < HOP_LENGTH:
			side = -1.0 if _dice.randf() < 0.5 else 1.0
		var slant := _dice.randf_range(-HOP_SLANT, HOP_SLANT)
		_heading = Vector2(side, slant + HOP_SLANT * away.y / ROAM)
		_from = position
		_begin(Mood.HOP, "hop", HOP_TICKS)
	else:
		_begin(Mood.STAND, "stand" if _dice.randf() < 0.6 else "look", _dice.randi_range(25, 80))


func _hop(done: float) -> void:
	position = ArtTexture.pixel(_from + _heading * HOP_LENGTH * done)
	_rise(HOP_HEIGHT * sin(PI * done))


func _flee(elapsed: int) -> void:
	if elapsed < 0:
		return
	position = ArtTexture.pixel(position + _heading * SPEED * minf(1.0, 0.4 + elapsed / 20.0))
	_rise(_height + CLIMB * minf(1.0, 0.5 + elapsed / 24.0))
	if elapsed >= _lasts:
		visible = false
		_begin(Mood.AWAY, "fly", AWAY_TICKS + _dice.randi_range(0, 90))


## Vem de um dos lados, sempre de cima.
func _come_back() -> void:
	var side := -1.0 if _dice.randf() < 0.5 else 1.0
	_from = Vector2(side * APPROACH.x, _dice.randf_range(-30.0, 30.0))
	_heading = Vector2(-side, 0.0)
	_begin(Mood.LAND, "fly", LAND_TICKS)
	visible = true


func _land(done: float) -> void:
	# Chega depressa e freia no fim, com as asas ainda batendo.
	var left := pow(maxf(1.0 - done, 0.0), 1.6)
	position = ArtTexture.pixel(_home + _from * left)
	_rise(APPROACH.y * left)
	if done >= 1.0:
		_begin(Mood.STAND, "stand", _dice.randi_range(20, 60))


func _rise(height: float) -> void:
	_height = height
	z_as_relative = height < TREETOPS
	z_index = 0 if height < TREETOPS else SKY_LAYER
	queue_redraw()


func _draw() -> void:
	if _index < 0:
		return
	if _height < TREETOPS:
		GroundShadow.draw(self, Vector2(0.0, -1.0), SHADOW * (1.0 - 0.5 * _height / TREETOPS))
	Footing.paint(self, SHEET, _index, ArtTexture.pixel(Vector2(0.0, -_height)), _heading.x < 0.0)
