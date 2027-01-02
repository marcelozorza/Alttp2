class_name IceBlock
extends Obstacle
## Pilha de blocos de gelo que fecha a passagem. Só o fogo derrete, comum ou
## forte, como o inimigo de gelo.

const SHEET := preload("res://art/ice_block.res")
## Gelo derretido: as gotas, o respingo e o vapor.
const MELT := preload("res://art/melt.res")
## Ticks para derreter. A passagem abre no fim.
const MELT_TICKS := 15
## Ticks em que a poça fica no chão depois de o gelo sumir. Nos últimos
## PUDDLE_DRY_TICKS ela seca.
const PUDDLE_TICKS := 90
const PUDDLE_DRY_TICKS := 40
## Altura do bloco, de onde saem as gotas e o vapor.
const FACE := 20.0
## Gotas por casa, ticks de cada uma no ar e altura do salto.
const DROPS := 3
const DROP_TICKS := 18
const DROP_LEAP := 14.0
## Quanto o vapor sobe por tick.
const STEAM_RISE := 0.4

var _puddle: Puddle


func _ready() -> void:
	super()
	_puddle = Puddle.new(size)
	add_child(_puddle)


func _physics_process(delta: float) -> void:
	super(delta)
	# Depois de seca, a poça fica vazia: não há o que mandar ao shader a cada tick.
	if cleared and _ticks_since_clear() <= _clear_animation_ticks() + 1:
		_puddle.fill = _water(_ticks_since_clear())


func _opens_with(kind: Hit.Kind) -> bool:
	return Hit.is_fire(kind)


func _open_delay() -> int:
	return _melt_ticks()


func _deny_sound() -> StringName:
	return &"deny_ice"


func _clear_sound() -> StringName:
	return &"ice_melt"


## Folha do gelo deste tipo.
func _sheet() -> SpriteSheet:
	return SHEET


func _melt_ticks() -> int:
	return MELT_TICKS


func _clear_animation_ticks() -> int:
	return _melt_ticks() + PUDDLE_TICKS


## Derretendo, o gelo afunda no chão, como a porta trancada ao abrir (pedido
## de Marcelo em 2026-11-08), solta vapor e gotas, e deixa uma poça que cresce
## enquanto ele afunda e depois seca.
func _draw() -> void:
	var elapsed := _ticks_since_clear()
	var height := _height(elapsed) if cleared else 1.0
	_draw_shadow()
	BlockArt.draw(self, _sheet(), size, _shake_offset(), height)
	if cleared:
		_draw_drops(elapsed)
		_draw_steam(elapsed)


## Quanto do gelo ainda está de pé, de 1 a 0, tantos ticks depois do fogo.
func _height(elapsed: int) -> float:
	return maxf(1.0 - float(elapsed) / _melt_ticks(), 0.0)


## Quanta água há na poça: ela enche enquanto o gelo afunda e depois seca.
func _water(elapsed: int) -> float:
	var left := float(_clear_animation_ticks() - elapsed) / PUDDLE_DRY_TICKS
	return minf(1.0 - _height(elapsed), left)


## Gotas que saltam do alto do gelo e respingam na passagem.
func _draw_drops(elapsed: int) -> void:
	for i: int in DROPS * _tiles():
		var born := _birth(i)
		var age := elapsed - born
		var land := _spot(i)
		if age >= DROP_TICKS:
			_draw_melt(&"splash", age - DROP_TICKS, land)
		elif age >= 0:
			var t := float(age) / DROP_TICKS
			var lift := FACE * _height(born) * (1.0 - t) + 4.0 * DROP_LEAP * t * (1.0 - t)
			var at := land.lerp(size / 2.0, 0.5 * (1.0 - t)) - Vector2(0.0, lift)
			MELT.draw(self, MELT.frame(&"drop", 0) + i % 3, ArtTexture.pixel(at))


func _draw_steam(elapsed: int) -> void:
	for i: int in _tiles() + 1:
		var born := _birth(i)
		var age := elapsed - born
		var rise := FACE * _height(born) + STEAM_RISE * age
		var clip := &"steam_0" if i % 2 == 0 else &"steam_1"
		_draw_melt(clip, age, _spot(i) - Vector2(0.0, rise))


## Um quadro de uma sequência que toca uma vez só, se estiver na hora dela.
func _draw_melt(clip: StringName, age: int, at: Vector2) -> void:
	if age >= 0 and age < MELT.duration(clip):
		MELT.draw(self, MELT.frame(clip, age), ArtTexture.pixel(at))


## Ponto da passagem da gota ou da nuvem de número i, casa por casa, e o tick em que ela
## sai. São sempre os mesmos, para o desenho não mudar de um quadro para o outro.
func _spot(i: int) -> Vector2:
	var tiles := Vector2i(size / ChapterMap.TILE)
	var cell := Vector2i(i % tiles.x, i / tiles.x % tiles.y)
	var lot := Vector2(CellLot.chance(cell, i), CellLot.chance(cell, i + 50)) / 100.0
	return (Vector2(cell) + Vector2(0.2, 0.25) + lot * 0.6) * ChapterMap.TILE


func _birth(i: int) -> int:
	return _melt_ticks() * CellLot.chance(Vector2i(i, 0), 3) / 100


func _tiles() -> int:
	return int(size.x * size.y / (ChapterMap.TILE * ChapterMap.TILE))
