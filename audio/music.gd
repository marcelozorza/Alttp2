extends Node
## Música de fundo, carregada o tempo todo como autoload Music. Cada lugar do
## jogo tem a faixa dele, em audio/music/. A lista, com a ideia de cada uma,
## está em docs/trilha.md.
##
## Quem escolhe a faixa é a cena, pelo nome do arquivo sem a extensão:
## Music.play(&"overworld"). Pedir a faixa que já toca não muda nada, então ela
## segue inteira de uma sala para outra do mesmo tema e entre as telas do menu.
## Na troca, a anterior some em instantes e a nova entra do começo. Se a pedida
## ainda está sumindo, ela volta de onde está.
##
## A introdução de cada faixa toca uma vez e o resto se repete sem emenda. O
## ponto de volta fica no .import do arquivo, gravado por tools/music/build.py.

const FOLDER := "res://audio/music/"
const SILENCE := &""
## Segundos até a faixa anterior sumir.
const FADE_TIME := 0.4

var _player := AudioStreamPlayer.new()
## Última faixa pedida: a que toca, ou a que entra quando a anterior sumir.
var _track := SILENCE
## Faixas já lidas do disco, pelo nome.
var _streams := {}
var _fade: Tween


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_player.bus = &"Music"
	add_child(_player)


## Solta as faixas ao fechar o jogo, para o Godot não acusar recurso preso.
func _exit_tree() -> void:
	_player.stop()
	_player.stream = null
	_streams.clear()


## Troca a faixa: a anterior some em fade_time segundos, passam wait segundos
## de silêncio e a nova entra.
func play(track: StringName, fade_time := FADE_TIME, wait := 0.0) -> void:
	if track == _track:
		return
	prepare(track)
	_track = track
	if _fade:
		_fade.kill()
	_fade = create_tween()
	if _player.playing and _player.stream == _streams.get(track):
		_fade.tween_property(_player, "volume_linear", 1.0, FADE_TIME)
		return
	if _player.playing:
		_fade.tween_property(_player, "volume_linear", 0.0, fade_time)
	_fade.tween_interval(wait)
	_fade.tween_callback(_start)


## Deixa o jogo em silêncio até a próxima faixa.
func stop(fade_time := FADE_TIME) -> void:
	play(SILENCE, fade_time)


## Lê a faixa do disco antes da hora, para o jogo não engasgar quando ela
## entrar no meio da ação.
func prepare(track: StringName) -> void:
	if track != SILENCE and not _streams.has(track):
		_streams[track] = load(FOLDER + track + ".ogg")


## Para a música com o jogo e a retoma de onde parou, mesmo no meio de uma
## troca.
func set_paused(paused: bool) -> void:
	_player.stream_paused = paused
	if _fade and _fade.is_valid():
		if paused:
			_fade.pause()
		else:
			_fade.play()


func _start() -> void:
	_player.stop()
	_player.volume_linear = 1.0
	_player.stream = _streams.get(_track)
	if _player.stream:
		_player.play()
