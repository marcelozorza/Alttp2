"""Faz a canção de ninar da Pantera em audio/music/lullaby.ogg, sem tomada do Lyria.

    python3 -m tools.music.lullaby

Ela toca enquanto o frisbee está preso no encaixe (enemies/panther.gd). A melodia é a da música da
luta, boss_late, nota por nota: o gancho de três notas que sobe e a resposta que desce. Lá ela está em
dó menor e corre. Aqui os acordes passam para mi bemol maior, o compasso é o de uma valsa lenta, e quem
toca é uma caixinha de música, com cordas ao longe. Sem as cordas, e com o dente mais duro, ela soava a
filme de terror.

São quatro frases de PHRASE segundos, o tempo que sobra dos 5 s do encaixe depois de a luta parar de
girar. Music.interrupt guarda onde a canção parou, então cada vez que o frisbee se prende toca a frase
seguinte. No fim de cada frase a caixinha perde um pouco a corda: ela atrasa, e não desafina.
"""

import re

import numpy as np
from scipy.signal import butter, sosfilt

from . import sound
from .build import OUT, QUALITY, _set_loop

PHRASE = 4.3
# Segundos do começo que se repetem depois da última frase, para a volta não cortar o som que ainda soa.
OVERLAP = 2.0
LOUDNESS = -17.0
PEAK = -1.0
# O instante de cada tempo da frase: o primeiro é a entrada, e os dois últimos atrasam. Antes da entrada
# há um respiro, em que a frase anterior some se a luta voltar.
BEATS = (0.12, 0.645, 1.17, 1.695, 2.22, 2.76, 3.32, 3.92)
HALF = 0.2625
NOTES = {name: index for index, name in enumerate("C Db D Eb E F Gb G Ab A Bb B".split())}

# Cada nota da melodia: o tempo da frase, com .5 na metade dele, o nome e a força.
MELODY = (
    # O gancho da luta, duas vezes, e a descida que fica no ar.
    "0 D6 .7, .5 Eb6 .75, 1 G6 1, 3 D6 .65, 3.5 Eb6 .7, 4 G6 .95, 5 D6 .75, 6 C6 .7, 7 Bb5 .75",
    # A resposta da luta, que aqui descansa.
    "0 C6 .65, .5 D6 .7, 1 Eb6 .95, 2 D6 .75, 3 C6 .75, 4 Bb5 .9, 6 C6 .6, 6.5 D6 .65, 7 Eb6 .85",
    # O gancho outra vez, que agora sobe mais.
    "0 D6 .7, .5 Eb6 .75, 1 G6 1, 3 D6 .65, 3.5 Eb6 .7, 4 G6 .95, 6 Ab6 .8, 7 F6 .75",
    "0 C6 .65, .5 D6 .7, 1 Eb6 .95, 2 D6 .75, 3 C6 .75, 4 Bb5 .9, 6 C6 .6, 6.5 D6 .6, 7 Eb6 .8, 7.5 G6 .4",
)
# O balanço por baixo: a nota grave de cada compasso e as duas que respondem.
ROCKING = (
    "1 Eb4, 2 Bb4, 3 G4, 4 G3, 5 Bb4, 6 Eb4, 7 Bb3, 7 F4",
    "1 Ab3, 2 Eb4, 3 C4, 4 Bb3, 5 F4, 6 Ab4, 7 Eb4, 7 G4",
    "1 Eb4, 2 Bb4, 3 G4, 4 F4, 5 C5, 6 Ab4, 7 Bb3, 7 Ab4",
    "1 Ab3, 2 Eb4, 3 C4, 4 Bb3, 5 F4, 6 Ab4, 7 Eb4, 7 Bb4",
)
# Os acordes que sustentam, quase sem se notar: do tempo 1 ao 4, do 4 ao 7, e do 7 ao fim.
CHORDS = (
    ("Eb3 Bb3 G4", "G2 Eb3 Bb3", "Bb2 F3 D4"),
    ("Ab2 Eb3 C4", "Bb2 F3 Ab3", "Eb3 Bb3 G3"),
    ("Eb3 Bb3 G4", "F3 C4 Ab4", "Bb2 F3 Ab3"),
    ("Ab2 Eb3 C4", "Bb2 F3 Ab3", "Eb3 Bb3 G3"),
)

_rng = np.random.default_rng(5)


def _hertz(name):
    pitch, octave = re.fullmatch(r"([A-G]b?)(\d)", name).groups()
    return 440.0 * 2.0 ** ((NOTES[pitch] - 9) / 12.0 + int(octave) - 4)


def _second(beat):
    """O instante de um tempo dentro da frase."""
    return BEATS[int(beat)] + (HALF if beat % 1.0 else 0.0)


def _tooth(frequency, force, seconds=3.2):
    """Um dente do pente da caixinha: a lâmina quase pura, os modos altos dela, que não são da nota e
    somem logo, e o pino que a solta."""
    t = np.arange(int(seconds * sound.SR)) / sound.SR
    half = 0.42 * (900.0 / frequency) ** 0.45
    out = np.zeros(len(t))
    modes = ((1.0, 1.0, 1.0), (2.0, 0.13, 0.45), (3.0, 0.04, 0.3), (6.27, 0.05 * force, 0.07))
    for ratio, level, life in modes:
        if ratio * frequency < 12000.0:
            for drift in (0.9996, 1.0004):
                wave = np.sin(2.0 * np.pi * ratio * frequency * drift * t + _rng.uniform(0.0, 0.4))
                out += 0.5 * level * wave * 0.5 ** (t / (half * life))
    pin = _rng.uniform(-1.0, 1.0, len(t)) * 0.5 ** (t / 0.0012)
    out += 0.05 * force * sosfilt(butter(2, (1500.0, 5000.0), "band", fs=sound.SR, output="sos"), pin)
    return force * out * np.clip(t / 0.0025, 0.0, 1.0) * np.clip((seconds - t) / 0.4, 0.0, 1.0)


def _breath(frequency, seconds):
    """Cordas ao longe, que entram e saem devagar."""
    t = np.arange(int((seconds + 0.5) * sound.SR)) / sound.SR
    out = np.zeros(len(t))
    for drift in (0.997, 1.0, 1.0032):
        phase = 2.0 * np.pi * frequency * (drift * t + 9e-6 * np.sin(2.0 * np.pi * 4.6 * t))
        out += np.sin(phase) + 0.32 * np.sin(2.0 * phase) + 0.12 * np.sin(3.0 * phase)
    return out / 3.0 * np.clip(t / 0.35, 0.0, 1.0) * np.clip((seconds + 0.5 - t) / 0.5, 0.0, 1.0)


def _place(track, start, wave, left, right):
    begin = int(start * sound.SR)
    wave = wave[: len(track) - begin]
    track[begin : begin + len(wave)] += np.outer(wave, (left, right))


def _echo(track):
    """O eco curto do console, um pouco mais abafado a cada volta, de um lado e do outro."""
    out, tap = track.copy(), track
    dark = butter(1, 2600.0, "low", fs=sound.SR, output="sos")
    late = np.zeros((int(HALF * sound.SR), 2))
    for _ in range(4):
        tap = 0.36 * sosfilt(dark, np.concatenate([late, tap[: -len(late), ::-1]]), axis=0)
        out += 0.45 * tap
    return out


def render():
    """As quatro frases e, depois delas, OVERLAP segundos em que a última ainda soa."""
    track = np.zeros((int((len(MELODY) * PHRASE + OVERLAP) * sound.SR), 2))
    for index in range(len(MELODY)):
        begin = index * PHRASE
        for note in MELODY[index].split(", "):
            beat, name, force = note.split()
            _place(track, begin + _second(float(beat)), _tooth(_hertz(name), float(force)), 0.46, 0.54)
        for note in ROCKING[index].split(", "):
            beat, name = note.split()
            force = 0.42 if beat in ("1", "4") else 0.27
            _place(track, begin + _second(float(beat)), _tooth(_hertz(name), force), 0.62, 0.38)
        edges = (BEATS[1], BEATS[4], BEATS[7], PHRASE + BEATS[1])
        for chord, start, end in zip(CHORDS[index], edges, edges[1:]):
            for name in chord.split():
                _place(track, begin + start - 0.1, 0.07 * _breath(_hertz(name), end - start), 0.5, 0.5)
    return _echo(track)


def main():
    whole = sound.equalize(render(), np.zeros(len(sound.BANDS)))
    # A canção começa do silêncio. Na volta, a primeira frase entra por cima do que ainda soa da última.
    again = int(OVERLAP * sound.SR)
    whole[-again:] = whole[-again:] * np.linspace(1.0, 0.0, again)[:, None] + whole[:again]
    level, peak = sound.loudness(whole)
    whole *= 10.0 ** (min(LOUDNESS - level, PEAK - peak) / 20.0)
    sound.write(OUT / "lullaby.ogg", whole, QUALITY)
    _set_loop("lullaby", OVERLAP)
    print(f"lullaby {len(whole) / sound.SR:.1f} s, repete de {OVERLAP} s, {sound.loudness(whole)}")


if __name__ == "__main__":
    main()
