class_name Critter
extends Node2D
## Um bichinho do chão: o rato e o besouro, que moram num buraco da parede, o coelho,
## que mora no barranco, e o sapo, que mora na água. Ele anda um pouco, para, fuça e
## come. Quando o Giorgino chega perto ou a tela treme, corre para casa, e só põe os
## olhos de fora depois que ele se afasta. O lugar de cada um vem do Habitat, nas
## dungeons, e do WorldLayout, no mundo.
##
## É só desenho: não barra, não apanha e tem sorteio próprio, para não mexer no do
## jogo. Fora da tela ele dorme.

## Até FLEE ele está no chão, à vista. De ENTER em diante, em casa.
enum Mood { REST, STROLL, FLEE, ENTER, HIDE, PEEK }

const SHEET := preload("res://art/critters.res")
const RIPPLE := preload("res://art/leak.res")
## Pixels por tick no passeio e na fuga.
const PACES := {
	"mouse": Vector2(1.5, 3.2),
	"beetle": Vector2(0.5, 1.6),
	"frog": Vector2(0.8, 1.9),
	"rabbit": Vector2(1.4, 3.4),
}
## O salto de quem anda aos pulos, no comprimento e na altura, e a parte do tempo dele
## que se passa parado no chão.
const HOPS := {"frog": Vector2(18.0, 7.0), "rabbit": Vector2(28.0, 6.0)}
const HOP_REST := 0.3
## Distância em que cada um se assusta, da mínima à máxima, e a que o faz sair.
const NERVE := Vector2(58.0, 82.0)
const CALM := 120.0
## Ticks escondido, só com os olhos de fora e parado, do mínimo ao máximo.
const HIDDEN_TICKS := Vector2i(150, 420)
const PEEK_TICKS := Vector2i(70, 170)
const REST_TICKS := Vector2i(30, 110)
## Chance de cada ação de quem está parado, de 0 a 1. No resto das vezes ele vai para
## casa.
const EAT_CHANCE := 0.34
const SNIFF_CHANCE := 0.28
const STROLL_CHANCE := 0.32
## Chance de já estar fora de casa na primeira vez em que a sala aparece.
const OUT_AT_FIRST := 0.8
const SHADOW := 12.0
## Até onde, além da tela, a casa de um bicho acordado pode estar.
const WAKE_MARGIN := 120.0

## A boca da toca ou o ponto da água em que ele mergulha.
var home := Vector2.ZERO

var _kind := ""
var _haunts: Array[Vector2] = []
var _paces := Vector2.ZERO
var _leap := Vector2.ZERO
var _nerve := 0.0
var _dice := RandomNumberGenerator.new()
## A ação do momento: a sequência dela, quando começou e quantos ticks leva.
var _mood := Mood.REST
var _clip := &""
var _began := 0
var _lasts := 0
## De onde e para onde ele anda, e a altura do salto.
var _from := Vector2.ZERO
var _to := Vector2.ZERO
var _height := 0.0
var _faces_left := false
var _index := -1
## Quando a água em volta dele se mexeu pela última vez.
var _splashed := -1000


## Um bicho que mora em door e para em qualquer um dos lugares de haunts.
static func of(kind: String, door: Vector2, haunts: Array[Vector2]) -> Critter:
	var critter := Critter.new()
	var species := kind.get_slice("_", 0)
	critter._kind = kind
	critter.home = door
	critter._haunts = haunts
	critter._paces = PACES[species]
	critter._leap = HOPS.get(species, Vector2.ZERO)
	critter._dice.seed = hash([kind, door])
	critter._nerve = critter._dice.randf_range(NERVE.x, NERVE.y)
	critter._faces_left = critter._dice.randf() < 0.5
	if critter._dice.randf() < OUT_AT_FIRST:
		critter.position = ArtTexture.pixel(critter._pick_haunt())
		critter._rest()
	else:
		critter.position = door
		critter._hide()
	return critter


func _physics_process(_delta: float) -> void:
	var player := Player.find(get_tree())
	if not player or not Stage.view_of(self).grow(WAKE_MARGIN).has_point(home):
		return
	_live(player.global_position)
	var index := SHEET.frame(_clip, _beat())
	if index != _index or _is_afoot() or _is_rippling():
		_index = index
		queue_redraw()


## Verdadeiro para quem entrou na toca ou na água, ou só pôs os olhos de fora.
func is_home() -> bool:
	return _mood > Mood.FLEE


func _live(danger: Vector2) -> void:
	var is_over := Clock.tick - _began >= _lasts
	var is_shaken := Shake.just_began()
	var is_calm := danger.distance_to(home) > CALM and not is_shaken
	if _mood < Mood.FLEE and (is_shaken or danger.distance_to(position) < _nerve):
		_go(home, Mood.FLEE)
		return
	match _mood:
		Mood.STROLL, Mood.FLEE:
			_walk()
		Mood.REST when is_over:
			_choose()
		Mood.ENTER when is_over:
			_hide()
		Mood.HIDE when is_over and is_calm:
			_begin(Mood.PEEK, "peek", _between(PEEK_TICKS))
			_splash()
		Mood.PEEK when not is_calm:
			_hide()
			_splash()
		Mood.PEEK when is_over:
			_go(_pick_haunt(), Mood.STROLL)


func _begin(mood: Mood, clip: String, lasts: int) -> void:
	_mood = mood
	_clip = StringName("%s_%s" % [_kind, clip])
	_lasts = lasts
	_began = Clock.tick
	_height = 0.0
	queue_redraw()


func _rest() -> void:
	_begin(Mood.REST, "stand", _between(REST_TICKS))


func _hide() -> void:
	_begin(Mood.HIDE, "peek", _between(HIDDEN_TICKS))


## A próxima coisa a fazer.
func _choose() -> void:
	var luck := _dice.randf()
	if luck < EAT_CHANCE:
		_repeat("eat", _dice.randi_range(3, 7))
	elif luck < EAT_CHANCE + SNIFF_CHANCE:
		_repeat("sniff", _dice.randi_range(1, 4))
	elif luck < EAT_CHANCE + SNIFF_CHANCE + STROLL_CHANCE:
		_go(_pick_haunt(), Mood.STROLL)
	else:
		_go(home, Mood.STROLL)


func _repeat(clip: String, times: int) -> void:
	_begin(Mood.REST, clip, SHEET.duration(StringName("%s_%s" % [_kind, clip])) * times)


func _go(target: Vector2, mood: Mood) -> void:
	_from = position
	_to = target
	if not is_equal_approx(_from.x, _to.x):
		_faces_left = _to.x < _from.x
	var pace := _paces.y if mood == Mood.FLEE else _paces.x
	_begin(mood, "run", maxi(roundi(_from.distance_to(_to) / pace), 1))


func _walk() -> void:
	var done := minf(float(Clock.tick - _began) / _lasts, 1.0)
	position = ArtTexture.pixel(_from.lerp(_to, _hop(done) if _hops() else done))
	if done < 1.0:
		return
	if _to == home:
		_begin(Mood.ENTER, "enter", SHEET.duration(StringName(_kind + "_enter")))
		_splash()
	else:
		_rest()


## Quanto do caminho já ficou para trás, para quem o faz aos pulos.
func _hop(done: float) -> float:
	var hops := maxi(ceili(_from.distance_to(_to) / _leap.x), 1)
	var before := minf(floorf(done * hops), hops - 1.0)
	var leap := minf((done * hops - before) / (1.0 - HOP_REST), 1.0)
	_height = _leap.y * sin(PI * leap)
	return (before + leap) / hops


## Os ticks que contam na sequência. No salto, o corpo se estica no alto e se encolhe
## no chão.
func _beat() -> int:
	if _is_afoot() and _hops():
		return 0 if _height > _leap.y / 2.0 else SHEET.pace(_clip)
	return Clock.tick - _began


func _hops() -> bool:
	return _leap != Vector2.ZERO


func _swims() -> bool:
	return _kind.begins_with("frog")


func _is_afoot() -> bool:
	return _mood == Mood.STROLL or _mood == Mood.FLEE


func _splash() -> void:
	if _swims():
		_splashed = Clock.tick


func _is_rippling() -> bool:
	return Clock.tick - _splashed <= RIPPLE.duration(&"tread")


func _pick_haunt() -> Vector2:
	return _haunts[_dice.randi_range(0, _haunts.size() - 1)]


func _between(ticks: Vector2i) -> int:
	return _dice.randi_range(ticks.x, ticks.y)


func _draw() -> void:
	if _index < 0:
		return
	if _is_rippling():
		RIPPLE.draw(self, RIPPLE.frame(&"tread", Clock.tick - _splashed))
	if not is_home():
		var at := ArtTexture.pixel(Vector2(0.0, -_height))
		Footing.stand(self, SHEET, _index, SHADOW, at, _faces_left)
		return
	Footing.leave(self)
	if _mood != Mood.HIDE:
		SHEET.draw(self, _index, Vector2.ZERO, _faces_left)
