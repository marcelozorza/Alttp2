class_name Levels
## O volume que o jogador dá à música e aos efeitos, de 0 a 10. No 10 o jogo soa como foi
## mixado (default_bus_layout.tres), e cada passo abaixo disso baixa o barramento inteiro,
## pela curva em que o 5 se ouve como a metade. A escolha fica em user://opcoes.cfg, fora
## da partida salva, e vale para todas as partidas (pedido de Marcelo em 2027-01-01). O
## palco a lê ao abrir o jogo, e sem o arquivo, ou com ele estragado, vale o 10.

const TOP := 10
const MUSIC := &"Music"
const SOUNDS := &"Sfx"
const SECTION := "volume"

## O arquivo da escolha. Os testes o trocam, para não mexer no de quem joga.
static var path := "user://opcoes.cfg"
## O volume de cada barramento na mixagem do jogo, e o nível que o jogador escolheu.
static var _mix := {}
static var _chosen := {}


static func of(bus: StringName) -> int:
	return _chosen.get(bus, TOP)


static func choose(bus: StringName, level: int) -> void:
	_apply(bus, level)
	var file := ConfigFile.new()
	for each: StringName in [MUSIC, SOUNDS]:
		file.set_value(SECTION, each, of(each))
	file.save(path)


## Põe no jogo os níveis gravados. O que faltar ou não for número fica no 10.
static func load_saved() -> void:
	var file := ConfigFile.new()
	var loaded := file.load(path) == OK
	for bus: StringName in [MUSIC, SOUNDS]:
		var level: Variant = file.get_value(SECTION, bus, TOP) if loaded else TOP
		_apply(bus, level if level is int else TOP)


static func _apply(bus: StringName, level: int) -> void:
	var index := AudioServer.get_bus_index(bus)
	if not _mix.has(bus):
		_mix[bus] = AudioServer.get_bus_volume_linear(index)
	_chosen[bus] = clampi(level, 0, TOP)
	var share := pow(float(_chosen[bus]) / TOP, 2.0)
	AudioServer.set_bus_volume_linear(index, _mix[bus] * share)
