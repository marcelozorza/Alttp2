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
## Uma faixa pode dar a vez a outra por uns segundos, com interrupt e resume: ela
## para como um disco que alguém segura e depois volta a girar de onde parou.
##
## A introdução de cada faixa toca uma vez e o resto se repete sem emenda. O
## ponto de volta fica no .import do arquivo, gravado por tools/music/build.py.

const FOLDER := "res://audio/music/"
const SILENCE := &""
## Segundos até a faixa anterior sumir.
const FADE_TIME := 0.4
## Segundos em que a faixa interrompida para de girar, e a rotação com que ela para.
## Zero o Godot não aceita.
const BRAKE_TIME := 0.7
const STALLED := 0.04
## Volume com que ela começa a parar, para a freada se ouvir por trás do som de quem a
## segurou.
const BRAKE_VOLUME := 1.6
## Segundos em que a convidada entra, para o som que ela trazia da outra vez não estalar.
const ENTRY_TIME := 0.1

var _player := AudioStreamPlayer.new()
## Quem toca no lugar da faixa interrompida, e o segundo da faixa dela em que entra: o
## começo, ou aquele em que a outra voltou da última vez.
var _guest := AudioStreamPlayer.new()
var _guest_place := 0.0
## Dos dois, o que está no ar. O outro fica em pausa.
var _on_air := _player
var _paused := false
## Última faixa pedida: a que toca, ou a que entra quando a anterior sumir.
var _track := SILENCE
## Faixas já lidas do disco, pelo nome.
var _streams := {}
var _fade: Tween


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for voice: AudioStreamPlayer in [_player, _guest]:
		voice.bus = &"Music"
		add_child(voice)


## Solta as faixas ao fechar o jogo, para o Godot não acusar recurso preso.
func _exit_tree() -> void:
	for voice: AudioStreamPlayer in [_player, _guest]:
		voice.stop()
		voice.stream = null
	_streams.clear()


## Troca a faixa: a anterior some em fade_time segundos, e a nova entra.
func play(track: StringName, fade_time := FADE_TIME) -> void:
	if track == _track:
		return
	prepare(track)
	_track = track
	if _is_loaded(track):
		resume()
		return
	_renew_fade()
	for voice: AudioStreamPlayer in [_player, _guest]:
		if voice.playing:
			_fade.parallel().tween_property(voice, "volume_linear", 0.0, fade_time)
	_fade.tween_callback(_start)


## Deixa o jogo em silêncio até a próxima faixa.
func stop(fade_time := FADE_TIME) -> void:
	play(SILENCE, fade_time)


## A faixa track perde a rotação até parar, e guest toca no lugar dela até resume.
## Se a pedida agora é outra, nada acontece.
func interrupt(track: StringName, guest: StringName) -> void:
	if track != _track or not _is_loaded(track) or _on_air == _guest:
		return
	prepare(guest)
	if _guest.stream != _streams[guest]:
		_guest.stream = _streams[guest]
		_guest_place = 0.0
	_player.volume_linear = BRAKE_VOLUME
	_renew_fade()
	_fade.tween_property(_player, "pitch_scale", STALLED, BRAKE_TIME)
	var hush := _fade.parallel().tween_property(_player, "volume_linear", 0.0, BRAKE_TIME)
	hush.set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN)
	_fade.tween_callback(_let_guest_in)
	_fade.tween_property(_guest, "volume_linear", 1.0, ENTRY_TIME)


## A faixa pedida volta a girar de onde parou. Se nada a interrompeu, segue como está.
func resume() -> void:
	if not _is_loaded(_track):
		return
	if _on_air == _guest:
		_guest_place = _guest.get_playback_position()
	_on_air = _player
	_player.stream_paused = _paused
	_renew_fade().set_parallel().set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	_fade.tween_property(_player, "pitch_scale", 1.0, FADE_TIME)
	_fade.tween_property(_player, "volume_linear", 1.0, FADE_TIME)
	_fade.tween_property(_guest, "volume_linear", 0.0, FADE_TIME)
	_fade.chain().tween_callback(_guest.stop)


## Lê a faixa do disco antes da hora, para o jogo não engasgar quando ela
## entrar no meio da ação.
func prepare(track: StringName) -> void:
	if track != SILENCE and not _streams.has(track):
		_streams[track] = load(FOLDER + track + ".ogg")


## Para a música com o jogo e a retoma de onde parou, mesmo no meio de uma
## troca.
func set_paused(paused: bool) -> void:
	_paused = paused
	_put_on_air(_on_air)
	if _fade and _fade.is_valid():
		if paused:
			_fade.pause()
		else:
			_fade.play()


## Diz se a faixa é a que está no toca-discos, mesmo parada ou sumindo.
func _is_loaded(track: StringName) -> bool:
	return _player.stream != null and _player.stream == _streams.get(track)


func _renew_fade() -> Tween:
	if _fade:
		_fade.kill()
	_fade = create_tween()
	return _fade


func _put_on_air(voice: AudioStreamPlayer) -> void:
	_on_air = voice
	_player.stream_paused = _paused or voice != _player
	_guest.stream_paused = _paused or voice != _guest


func _let_guest_in() -> void:
	_put_on_air(_guest)
	_guest.volume_linear = 0.0
	_guest.play(_guest_place)


func _start() -> void:
	_guest.stop()
	_guest.stream = null
	_player.stop()
	_player.volume_linear = 1.0
	_player.pitch_scale = 1.0
	_player.stream = _streams.get(_track)
	_put_on_air(_player)
	if _player.stream:
		_player.play()
