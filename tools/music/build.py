"""Monta as faixas do jogo em audio/music/ a partir das tomadas do Lyria.

    python3 -m tools.music.build PASTA                 monta todas
    python3 -m tools.music.build PASTA castle ice      só as dos nomes dados

PASTA é onde estão as tomadas em MP3 (tools/music/takes.py). Cada faixa passa
pelo mesmo acabamento:

- O timbre anda metade do caminho até a média da trilha, no máximo 3 dB por
  banda, para as faixas soarem como um disco só.
- O agudo é abafado como no chip de som do Super Nintendo, que não passa de
  16 kHz.
- Os trechos fracos sobem devagar na direção dos fortes, para a introdução não
  sumir atrás dos efeitos.
- O volume é igualado pelo papel da faixa, com o pico abaixo de -1 dB.
- A repetição é emendada no ponto em que a música coincide melhor com ela
  mesma. A introdução toca uma vez, e o arquivo .import leva o segundo em que a
  repetição recomeça.

Precisa de numpy, scipy e do ffmpeg. Depois de montar uma faixa nova, abra o
projeto no Godot para ele completar o .import dela.
"""

import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from . import sound
from .takes import TAKES

OUT = Path(__file__).resolve().parents[2] / "audio" / "music"
QUALITY = 4
PEAK = -1.0
# Quanto do caminho até o timbre médio cada faixa anda, e o limite por banda.
BLEND, LIMIT = 0.5, 3.0
IMPORT = """[remap]

importer="oggvorbisstr"
type="AudioStreamOggVorbis"

[deps]

source_file="res://audio/music/{name}.ogg"

[params]

loop=false
loop_offset=0
bpm=0
beat_count=0
bar_beats=4
"""


def _balance(path):
    return sound.balance(sound.read(path))


def _set_loop(name, start):
    """Grava no .import se a faixa repete e de que segundo."""
    path = OUT / f"{name}.ogg.import"
    text = path.read_text() if path.exists() else IMPORT.format(name=name)
    text = re.sub(r"^loop=.*$", f"loop={'false' if start is None else 'true'}", text, flags=re.M)
    text = re.sub(r"^loop_offset=.*$", f"loop_offset={0 if start is None else round(start, 6)}", text, flags=re.M)
    path.write_text(text)


def _build(take, folder, target):
    raw = sound.read(folder / take.file)
    correction = np.clip(BLEND * (target - sound.balance(raw)), -LIMIT, LIMIT)
    clean = sound.equalize(raw, correction)
    first, last = sound.trim(clean)
    first = max(first, int(take.start * sound.SR))
    start, note = 0.0, "recomeça do início"
    if take.once:
        start, note = None, "toca uma vez"
    elif take.period:
        at, period, alike = sound.find_seam(clean, take.period, take.seam)
        clean, at = sound.close_loop(clean, at, period)
        start = (at - first) / sound.SR
        note = f"repete de {start:6.2f} s, volta de {period / sound.SR:6.2f} s, semelhança {alike:.2f}"
        last = len(clean)
    clean = sound.steady(clean[first:last], round(start * sound.SR) if take.period else None)
    edge = np.linspace(0.0, 1.0, int(0.004 * sound.SR))[:, None]
    clean[: len(edge)] *= edge
    if start is None:
        clean[-len(edge) :] *= edge[::-1]
    level, peak = sound.loudness(clean)
    gain = min(take.loudness - level, PEAK - peak)
    clean *= 10.0 ** (gain / 20.0)
    sound.write(OUT / f"{take.name}.ogg", clean, QUALITY)
    _set_loop(take.name, start)
    size = (OUT / f"{take.name}.ogg").stat().st_size / 1e6
    return (
        f"{take.name:11s} {len(clean) / sound.SR:6.1f} s  {size:4.1f} MB  "
        f"{level + gain:5.1f} LUFS  pico {peak + gain:5.1f}  {note}"
    )


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    folder, names = Path(sys.argv[1]), sys.argv[2:]
    chosen = [t for t in TAKES if not names or t.name in names]
    OUT.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor() as pool:
        target = np.mean(list(pool.map(_balance, [folder / t.file for t in TAKES])), axis=0)
        jobs = [pool.submit(_build, take, folder, target) for take in chosen]
        for job in jobs:
            print(job.result(), flush=True)


if __name__ == "__main__":
    main()
