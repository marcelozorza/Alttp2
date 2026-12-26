class_name Levels
## O volume que o jogador dá à música e aos efeitos, de 0 a 10. No 10 o jogo soa como foi
## mixado (default_bus_layout.tres), e cada passo abaixo disso baixa o barramento inteiro,
## pela curva em que o 5 se ouve como a metade. Vale até fechar o jogo: a partida salva
## não o guarda.

const TOP := 10
const MUSIC := &"Music"
const SOUNDS := &"Sfx"

## O volume de cada barramento na mixagem do jogo, e o nível que o jogador escolheu.
static var _mix := {}
static var _chosen := {}


static func of(bus: StringName) -> int:
	return _chosen.get(bus, TOP)


static func choose(bus: StringName, level: int) -> void:
	var index := AudioServer.get_bus_index(bus)
	if not _mix.has(bus):
		_mix[bus] = AudioServer.get_bus_volume_linear(index)
	_chosen[bus] = clampi(level, 0, TOP)
	var share := pow(float(_chosen[bus]) / TOP, 2.0)
	AudioServer.set_bus_volume_linear(index, _mix[bus] * share)
