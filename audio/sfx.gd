extends Node
## Efeitos sonoros, carregados o tempo todo como autoload Sfx. Qualquer script
## toca um som com Sfx.play(&"nome").
##
## O que faz som no mundo se apresenta, Sfx.play(&"nome", self). O som sai do lado
## da tela em que ele está, à esquerda, no meio ou à direita, como em A Link to the
## Past, e fora dela enfraquece a cada casa, até não se ouvir. Ficam sem origem o
## Giorgino, o que ele tem na pata, os avisos e os menus.
##
## São 8 vozes, como as 8 do chip de som do Super Nintendo. Com todas
## ocupadas, o som novo corta o mais antigo. O mesmo som pedido duas vezes no
## mesmo tick toca uma vez só, a mais alta, para que dez baús ou dez batidas
## juntas não estourem o volume.
##
## Os arquivos ficam em audio/sfx/ e saem das receitas de tools/sfx.py. O
## som não muda nada no jogo, então o sorteio de tom usa um gerador próprio,
## que nenhuma lógica de jogo lê.

const VOICES := 8
const FOLDER := "res://audio/sfx/"
## Quanto o som perde por casa fora da tela, em dB, e a perda em que ele já não toca.
const LOSS_PER_TILE := 2.0
const SILENCE := 24.0
const TILE := 32.0
## Barramentos de quem está à esquerda, no meio e à direita da tela, e a largura do meio,
## como parte da tela, a mesma de A Link to the Past.
const LEFT := &"SfxLeft"
const MIDDLE := &"Sfx"
const RIGHT := &"SfxRight"
const MIDDLE_SHARE := 0.25
## Volume em dB e variação de tom, para mais e para menos, de cada som.
const SOUNDS := {
	# Giorgino
	&"step": [-9.0, 0.1],
	&"dash": [-9.5, 0.05],
	&"bump": [-9.5, 0.08],
	&"hurt": [-3.2, 0.05],
	&"low_health": [-16.0, 0.0],
	&"down": [-1.0, 0.0],
	&"jump": [-6.0, 0.03],
	&"jump_strong": [-5.0, 0.03],
	&"land": [-4.0, 0.08],
	&"land_strong": [-5.0, 0.05],
	&"ledge_drop": [-9.0, 0.05],
	&"bush_rustle": [-10.5, 0.06],
	&"thorn_prick": [-7.0, 0.06],
	&"nail_prick": [-9.0, 0.06],
	# A água do mundo de fora: cair nela, andar dentro e sair (player/wading.gd).
	&"splash": [-5.0, 0.05],
	&"wade": [-11.5, 0.06],
	&"splash_out": [-6.0, 0.05],
	&"fall": [-8.0, 0.0],
	&"sucked": [-6.0, 0.0],
	# O buraco que leva ao andar de baixo não fere: a queda é mais solta e o pouso, fundo.
	&"fall_through": [-9.0, 0.0],
	&"land_deep": [-5.5, 0.03],
	# Parado, ele bate a pata e late para quem joga, como quem reclama da demora.
	&"hero_bark": [-8.8, 0.03],
	&"paw_tap": [-9.7, 0.08],
	# Orelhas de voo
	&"ears_flap": [-7.0, 0.03],
	&"ears_flap_strong": [-6.0, 0.03],
	# O último segundo do voo, um toque por batida, e o fim do tempo.
	&"ears_warning": [-11.0, 0.0],
	&"ears_spent": [-8.0, 0.0],
	# Espada
	&"sword_swing": [-14.0, 0.06],
	# O golpe carregado é o mesmo som da estocada, mais grave e 30% mais alto
	# (2,3 dB), pedido de Marcelo em 2026-12-03.
	&"sword_charged": [-11.7, 0.04],
	&"sword_denied": [-8.0, 0.03],
	&"sword_lock": [-3.5, 0.0],
	&"immune": [-8.0, 0.04],
	# O golpe errado, na pedra e em cada material que pede outra ferramenta.
	&"deny": [-6.0, 0.05],
	&"deny_wood": [-5.0, 0.05],
	&"deny_iron": [-8.5, 0.05],
	&"deny_ice": [-2.0, 0.04],
	&"deny_fire": [-10.5, 0.05],
	# Ferramentas
	&"fire_shoot": [-9.0, 0.05],
	&"fire_hit": [-10.5, 0.06],
	&"bomb_place": [-2.6, 0.04],
	&"bomb_hiss": [-9.5, 0.0],
	&"explosion": [-4.4, 0.05],
	# Ventarola: o chiado do sopro e o fogo que ela apaga.
	&"fan_blow": [-14.0, 0.06],
	&"fire_out": [-6.0, 0.04],
	# Frisbee: o lance, a batida no que é duro e a volta à pata.
	&"boomerang_throw": [-7.5, 0.03],
	&"boomerang_bounce": [-4.2, 0.05],
	&"boomerang_catch": [-4.1, 0.04],
	# Guia retrátil: a coleira que sai, o fecho que prende e a guia que recolhe.
	&"leash_throw": [-2.0, 0.03],
	&"leash_snap": [-1.5, 0.03],
	&"leash_reel": [-4.0, 0.02],
	# A Bomba x3: o foguete que sai e a explosão dele.
	&"bazooka_shot": [-2.3, 0.04],
	&"big_explosion": [-3.4, 0.03],
	# Baús, chaves e portas
	&"chest_open": [-5.0, 0.03],
	&"item_tool": [-4.0, 0.0],
	&"item_heart": [-4.5, 0.0],
	# O ossinho que um inimigo deixa: devolve um coração e se pega toda hora.
	&"bone_pick": [-8.8, 0.03],
	&"item_key": [-5.5, 0.0],
	&"door_locked": [-5.5, 0.04],
	&"gate_open": [0.0, 0.0],
	&"boss_gate_locked": [-7.0, 0.03],
	&"boss_gate_open": [-3.5, 0.0],
	&"enter_dungeon": [0.0, 0.0],
	&"leave_dungeon": [0.0, 0.0],
	&"stairs_down": [-4.5, 0.02],
	&"stairs_up": [-5.0, 0.02],
	# Bloqueios
	&"wall_break": [-4.0, 0.04],
	&"boards_break": [-4.0, 0.03],
	&"crate_break": [-5.9, 0.04],
	&"iron_break": [-8.5, 0.02],
	&"ice_melt": [-6.0, 0.04],
	&"ice_strain": [-3.0, 0.0],
	# O gelo do chão: o primeiro pulo racha a casa, e o segundo a quebra. Ele volta congelado, e o
	# bloco estoura.
	&"ice_crack": [-4.0, 0.05],
	&"ice_break": [-6.7, 0.03],
	&"freeze": [-3.8, 0.03],
	&"thaw": [-6.7, 0.03],
	&"fence_down": [-7.5, 0.03],
	&"fence_up": [-7.5, 0.03],
	&"fence_knock": [-7.8, 0.03],
	# Mecanismos de sala. Do guizo que troca as cercas, o tom diz a cor. O último é o de uma vez só.
	&"jingle_orange": [-6.1, 0.0],
	&"jingle_blue": [-4.8, 0.0],
	&"jingle_spent": [-6.5, 0.0],
	&"switch_press": [-5.5, 0.0],
	&"switch_release": [-6.0, 0.0],
	&"switch_lock": [-1.0, 0.0],
	&"plate_read": [-10.4, 0.03],
	&"plate_tick": [-4.0, 0.0],
	&"plate_last": [-4.0, 0.0],
	&"torch_lit": [-8.0, 0.05],
	&"torch_out": [-9.0, 0.04],
	&"pinwheel_turn": [-3.5, 0.03],
	&"pinwheel_lock": [-7.5, 0.0],
	&"fan_gust": [-16.0, 0.06],
	&"void_pull": [-14.0, 0.0],
	&"block_drag": [-10.0, 0.08],
	&"block_drop": [-3.0, 0.04],
	# A sala resolvida e a leva de inimigos que chega.
	&"solved": [-6.5, 0.0],
	&"ambush": [-1.5, 0.0],
	# Inimigos
	&"enemy_hit": [-6.0, 0.06],
	&"enemy_die": [-6.0, 0.06],
	# O aviso de cada um, com a voz dele: minion, lobo, cubo de gelo, morsa, atirador, morcego
	# e cobra.
	&"cat_yowl": [-7.8, 0.08],
	&"wolf_growl": [-6.3, 0.06],
	&"ice_rattle": [-3.0, 0.06],
	&"walrus_grunt": [-9.1, 0.06],
	&"monkey_cry": [-8.8, 0.06],
	&"bat_screech": [-12.0, 0.08],
	&"snake_hiss": [-13.0, 0.05],
	&"enemy_lunge": [-11.0, 0.06],
	&"lava_bubble": [-19.0, 0.12],
	&"grenade_throw": [-11.0, 0.05],
	&"grenade_burst": [-2.0, 0.04],
	&"coconut_crack": [-1.5, 0.05],
	# A voz de cada chefe: o despertar e o aviso dos golpes. Os dois guardiões de gelo são o
	# mesmo caranguejo.
	&"crab_wake": [-1.7, 0.0],
	&"crab_warn": [-6.8, 0.03],
	&"crab_charge_warn": [-7.0, 0.03],
	&"crab_snap_warn": [-11.3, 0.03],
	&"crab_snap": [-4.6, 0.03],
	&"sentinel_wake": [-1.5, 0.0],
	&"sentinel_warn": [-7.4, 0.03],
	&"sentinel_charge_warn": [-1.9, 0.03],
	&"sentinel_snap_warn": [-7.8, 0.03],
	&"sentinel_snap": [-4.8, 0.03],
	&"cerberus_wake": [-3.0, 0.0],
	&"cerberus_warn": [-6.3, 0.03],
	&"cerberus_charge_warn": [-3.7, 0.03],
	&"colossus_snap_warn": [-6.5, 0.03],
	&"colossus_snap": [-5.5, 0.03],
	&"ape_wake": [-2.6, 0.0],
	&"ape_throw_warn": [-8.3, 0.03],
	&"ape_coco_warn": [-7.0, 0.03],
	&"ape_snap_warn": [-7.8, 0.03],
	&"ape_snap": [-7.2, 0.03],
	&"panther_wake": [-5.5, 0.0],
	&"panther_warn": [-7.4, 0.03],
	&"panther_charmed": [-3.3, 0.0],
	&"panther_snap_warn": [-7.0, 0.03],
	&"panther_snap": [-6.1, 0.03],
	&"scarecrow_wake": [-5.6, 0.0],
	&"scarecrow_warn": [-5.0, 0.03],
	&"scarecrow_charge_warn": [-7.7, 0.03],
	&"scarecrow_snap_warn": [-1.5, 0.03],
	&"scarecrow_snap": [-1.3, 0.03],
	&"gargoyle_wake": [-1.2, 0.0],
	&"gargoyle_warn": [-6.5, 0.03],
	&"gargoyle_snap_warn": [-3.8, 0.03],
	&"gargoyle_snap": [-6.5, 0.03],
	&"mole_wake": [-3.2, 0.0],
	&"drill_warn": [-4.5, 0.0],
	&"mole_snap_warn": [-7.1, 0.03],
	&"mole_snap": [-7.8, 0.03],
	&"king_wake": [-1.5, 0.0],
	&"king_warn": [-2.2, 0.03],
	&"king_charge_warn": [-5.8, 0.03],
	&"king_snap_warn": [-2.0, 0.03],
	&"king_snap": [-6.7, 0.03],
	# Chefes
	&"boss_slam": [-2.7, 0.03],
	&"slam_ice": [-0.6, 0.03],
	&"slam_wood": [-0.7, 0.03],
	&"slam_iron": [-2.5, 0.03],
	&"wave_roll": [-7.0, 0.03],
	&"boss_charge": [-6.0, 0.05],
	&"charge_legs": [-5.8, 0.05],
	&"charge_stake": [-8.2, 0.05],
	&"charge_boots": [-7.4, 0.05],
	&"boss_hit": [-8.7, 0.12],
	&"shell_break": [-3.0, 0.03],
	&"armor_break": [-3.5, 0.03],
	&"shell_regrow": [-3.5, 0.0],
	&"stone_regrow": [-5.0, 0.03],
	&"boss_die": [-2.4, 0.0],
	# O gorila das Ruínas: o que ele joga, o salto entre os pilares e o sono, que é a hora de subir.
	&"ape_throw": [-7.2, 0.05],
	&"ape_rock_burst": [-6.0, 0.05],
	&"ape_leap": [-8.7, 0.04],
	&"ape_land": [-6.4, 0.03],
	&"ape_tired": [-7.2, 0.0],
	&"ape_snore": [-4.2, 0.02],
	&"ape_stir": [-6.0, 0.0],
	# O que é só de um chefe: a pantera que bate na parede e o frisbee que trava no encaixe,
	# treme e se solta, o anel do espantalho, as asas e o pouso da gárgula, a toupeira, o que
	# cai do teto e a armadura do Rei de Ferro, que se refaz em brasa e chia quando esfria.
	&"wall_slam": [-2.0, 0.03],
	&"disc_lock": [-0.8, 0.02],
	&"disc_loose": [-3.0, 0.0],
	&"disc_free": [-2.3, 0.03],
	&"ring_relight": [-5.0, 0.03],
	&"wing_beat": [-4.0, 0.03],
	&"wing_flap": [-11.3, 0.06],
	&"gargoyle_dive": [-5.0, 0.03],
	&"perch_land": [-2.0, 0.03],
	&"burrow": [-6.0, 0.04],
	&"tunnel": [-10.0, 0.03],
	&"drill_burst": [-4.0, 0.02],
	&"yank": [-2.5, 0.0],
	&"rock_fall": [-8.8, 0.0],
	&"rock_crash": [-7.5, 0.06],
	&"floor_give": [-7.0, 0.04],
	&"blade_fall": [-11.2, 0.0],
	&"blade_stick": [-3.0, 0.04],
	&"armor_forge": [-1.5, 0.0],
	&"armor_cool": [-1.0, 0.0],
	&"relic": [-4.0, 0.0],
	# Na volta ao mundo, a relíquia salta e doura o medalhão da porta.
	&"relic_leap": [-12.5, 0.0],
	&"medal_gold": [-4.8, 0.0],
	&"save": [-5.0, 0.0],
	# Menus
	&"menu_move": [-12.0, 0.0],
	&"menu_confirm": [-8.0, 0.0],
	&"menu_close": [-8.0, 0.0],
}
## Sons que se repetem depressa têm mais de uma tomada, nome, nome_2 e nome_3, que se revezam.
## Iguais, noventa golpes por minuto no chefe soavam a máquina, e a matilha da sala, a um motor.
const TAKES := {
	&"cat_yowl": 3,
	&"wolf_growl": 3,
	&"monkey_cry": 3,
	&"boss_hit": 3,
	&"wing_flap": 3,
	&"bush_rustle": 3,
	&"wade": 3,
	&"ice_crack": 3,
	&"hero_bark": 2,
}

## As tomadas de cada som, e a próxima a tocar.
var _streams := {}
var _turns := {}
var _voices: Array[Voice] = []
var _pitch := RandomNumberGenerator.new()


## Uma das vozes, com o som dela e o tick em que ele começou.
class Voice:
	extends AudioStreamPlayer

	var sound := &""
	var tick := -1


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for sound: StringName in SOUNDS:
		_streams[sound] = files(sound).map(
			func(file: StringName) -> AudioStream: return load("%s%s.wav" % [FOLDER, file])
		)
	for _i: int in VOICES:
		var voice := Voice.new()
		add_child(voice)
		_voices.append(voice)


## Toca um som. source é quem o faz, e size, o tamanho dele quando a origem fica no
## canto, como nos bloqueios.
func play(sound: StringName, source: Node2D = null, size := Vector2.ZERO) -> void:
	if not _streams.has(sound):
		push_error("Som desconhecido: %s" % sound)
		return
	var settings: Array = SOUNDS[sound]
	var volume: float = settings[0]
	var bus := MIDDLE
	if source:
		var view := Stage.view_of(source)
		var place := Rect2(source.global_position, size)
		var loss := _distance(view, place) / TILE * LOSS_PER_TILE
		if loss >= SILENCE:
			return
		volume -= loss
		bus = _side(view, place)
	var now := Engine.get_physics_frames()
	var voice := _voice_for(sound, now)
	if voice.sound == sound and voice.tick == now and voice.volume_db >= volume:
		return
	var spread: float = settings[1]
	voice.sound = sound
	voice.tick = now
	voice.stream = _next_take(sound)
	voice.bus = bus
	voice.volume_db = volume
	voice.pitch_scale = 1.0 + _pitch.randf_range(-spread, spread)
	voice.stream_paused = false
	voice.play()


## Os arquivos de um som, sem a extensão, um por tomada.
func files(sound: StringName) -> Array[StringName]:
	var names: Array[StringName] = [sound]
	for take: int in range(2, TAKES.get(sound, 1) + 1):
		names.append(StringName("%s_%d" % [sound, take]))
	return names


## Cala um som que perdeu quem o fazia, como o de uma lâmina que some antes de bater.
func hush(sound: StringName) -> void:
	for voice: Voice in _voices:
		if voice.sound == sound:
			voice.stop()


## Para os sons do jogo com a pausa e os retoma de onde pararam: o pavio queimava até o fim com
## a tela parada, e a bomba voltava muda. Os dos menus, que começam depois, tocam.
func set_paused(paused: bool) -> void:
	for voice: Voice in _voices:
		voice.stream_paused = paused and (voice.playing or voice.stream_paused)


## Esquece os sons parados: quem sai da partida pela pausa não ouve o resto deles na outra tela.
func drop_paused() -> void:
	for voice: Voice in _voices:
		if voice.stream_paused:
			voice.stop()
			voice.stream_paused = false


func _next_take(sound: StringName) -> AudioStream:
	var takes: Array = _streams[sound]
	var turn: int = _turns.get(sound, 0)
	_turns[sound] = (turn + 1) % takes.size()
	return takes[turn]


## A voz que já toca este som neste tick, a primeira livre ou, com todas ocupadas, a que
## começou primeiro. A parada pela pausa não está livre.
func _voice_for(sound: StringName, now: int) -> Voice:
	var idle: Voice = null
	var oldest := _voices[0]
	for voice: Voice in _voices:
		if voice.sound == sound and voice.tick == now:
			return voice
		if not idle and not voice.playing and not voice.stream_paused:
			idle = voice
		if voice.tick < oldest.tick:
			oldest = voice
	return idle if idle else oldest


## Quantos pixels há entre a tela e o lugar. Dentro dela, nenhum.
static func _distance(view: Rect2, place: Rect2) -> float:
	var before := view.position - place.end
	var after := place.position - view.end
	return before.max(after).max(Vector2.ZERO).length()


## O barramento do lado da tela em que está o meio da parte visível do lugar.
static func _side(view: Rect2, place: Rect2) -> StringName:
	var start := maxf(place.position.x, view.position.x)
	var end := minf(place.end.x, view.end.x)
	var share := ((start + end) / 2.0 - view.get_center().x) / view.size.x
	if absf(share) <= MIDDLE_SHARE / 2.0:
		return MIDDLE
	return LEFT if share < 0.0 else RIGHT
