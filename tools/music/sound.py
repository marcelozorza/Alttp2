"""Peças do acabamento: ler, equalizar, achar a emenda e medir o volume."""

import re
import subprocess

import numpy as np
from scipy.ndimage import maximum_filter1d
from scipy.signal import butter, fftconvolve, sosfiltfilt

SR = 44100
# Bandas de um terço de oitava em que o timbre das faixas é comparado.
BANDS = 40.0 * 2.0 ** (np.arange(26) / 3.0)
# Faixa em que o volume das bandas é igualado antes de comparar.
MIDDLE = (BANDS > 200.0) & (BANDS < 3000.0)


def read(path):
    """Lê qualquer arquivo de som como uma matriz de amostras estéreo."""
    command = ["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"]
    raw = subprocess.run(command, capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64)


def write(path, sound, quality):
    """Grava em Ogg Vorbis, sem deixar o ffmpeg mexer no volume."""
    command = ["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ac", "2", "-ar", str(SR), "-i", "-"]
    command += ["-map_metadata", "-1", "-fflags", "+bitexact", "-flags:a", "+bitexact"]
    command += ["-c:a", "libvorbis", "-q:a", str(quality), str(path)]
    subprocess.run(command, input=sound.astype(np.float32).tobytes(), check=True)


def loudness(sound):
    """Volume integrado, em LUFS, e pico verdadeiro, em dBTP."""
    command = ["ffmpeg", "-hide_banner", "-nostats", "-f", "f32le", "-ac", "2", "-ar", str(SR), "-i", "-"]
    command += ["-af", "ebur128=peak=true", "-f", "null", "-"]
    result = subprocess.run(command, input=sound.astype(np.float32).tobytes(), capture_output=True, check=True)
    text = result.stderr.decode()
    level = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", text)[-1])
    peak = float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", text)[-1])
    return level, peak


def trim(sound, threshold=-50.0):
    """Tira o silêncio do começo e do fim."""
    loud = np.flatnonzero(np.abs(sound).max(axis=1) > 10.0 ** (threshold / 20.0))
    return loud[0], loud[-1] + 1


def balance(sound):
    """Energia média por banda, em dB, com o meio do espectro em zero."""
    size = 8192
    mono = sound.mean(axis=1)
    frames = mono[: len(mono) // size * size].reshape(-1, size)
    power = (np.abs(np.fft.rfft(frames * np.hanning(size), axis=1)) ** 2).mean(axis=0)
    freqs = np.fft.rfftfreq(size, 1.0 / SR)
    edge = 2.0 ** (1.0 / 6.0)
    level = [power[(freqs >= f / edge) & (freqs < f * edge)].mean() for f in BANDS]
    level = 10.0 * np.log10(np.array(level) + 1e-12)
    return level - level[MIDDLE].mean()


def console(freqs):
    """Abafado do chip de som, em dB: nada acima de 16 kHz e um agudo macio."""
    return np.interp(freqs, [0, 28, 40, 6000, 8000, 11000, 14000, 16000, SR], [-60, -12, 0, 0, -1, -3.5, -9, -60, -90])


def equalize(sound, correction):
    """Aplica a correção por banda e o abafado do console num filtro só."""
    size = 4096
    freqs = np.fft.rfftfreq(size, 1.0 / SR)
    curve = np.interp(np.log2(np.maximum(freqs, 1.0)), np.log2(BANDS), correction) + console(freqs)
    kernel = np.roll(np.fft.irfft(10.0 ** (curve / 20.0), size), size // 2) * np.hanning(size)
    out = np.stack([fftconvolve(sound[:, c], kernel) for c in range(2)], axis=1)
    return out[size // 2 : size // 2 + len(sound)]


def steady(sound, start, amount=0.55, limits=(-4.0, 8.0)):
    """Aproxima os trechos fracos dos fortes, devagar, sem apertar as notas.

    O console quase não tinha dinâmica, e uma introdução muito baixa se perderia
    atrás dos efeitos. Um trecho fraco só sobe enquanto os picos dele couberem
    nos do resto. start é a amostra em que a repetição recomeça, ou None quando
    a música acaba. Na repetição, o fim chega com o volume do ponto de volta. No
    acabar, os últimos segundos somem como na gravação.
    """
    hop, width, tail = SR // 10, 40, 60
    count = len(sound) // hop
    back = None if start is None else start // hop
    window = np.hanning(width + 1)

    def around(values):
        """O que vem antes e depois da faixa, para as médias não verem um corte."""
        after = values[-width:][::-1] if back is None else values[back : back + width]
        return np.concatenate([values[:width][::-1], values, after])

    def smooth(values):
        return np.convolve(around(values), window / window.sum(), mode="same")[width:-width]

    heard = sosfiltfilt(butter(2, 120.0, "high", fs=SR, output="sos"), sound, axis=0)
    level = 10.0 * np.log10(smooth((heard[: count * hop].reshape(count, -1) ** 2).mean(axis=1)) + 1e-12)
    peak = 20.0 * np.log10(np.abs(sound[: count * hop]).reshape(count, -1).max(axis=1) + 1e-9)
    peak = maximum_filter1d(around(peak), width + 1)[width:-width]
    usual = 10.0 * np.log10((10.0 ** (level[level > level.max() - 20.0] / 10.0)).mean())
    gain = np.clip(amount * (usual - level), *limits)
    top = (peak + np.minimum(gain, 0.0)).max()
    gain = smooth(np.minimum(gain, np.maximum(top - peak, np.minimum(gain, 0.0))))
    if back is None:
        gain[-tail:] = gain[-tail]
    else:
        gain[-tail:] += (gain[back] - gain[-1]) * np.linspace(0.0, 1.0, tail)
    curve = np.interp(np.arange(len(sound)), (np.arange(count) + 0.5) * hop, gain)
    return sound * 10.0 ** (curve[:, None] / 20.0)


def _attacks(mono):
    """Força dos ataques das notas, um valor por milissegundo."""
    hop, size = SR // 1000, 512
    frames = np.lib.stride_tricks.sliding_window_view(mono, size)[::hop]
    level = np.log1p(50.0 * np.abs(np.fft.rfft(frames * np.hanning(size), axis=1)).astype(np.float32))
    flux = np.maximum(level[1:] - level[:-1], 0.0).sum(axis=1)
    # A janela só enxerga o ataque quando ele chega ao meio dela.
    flux = np.concatenate([np.zeros(size // 2 // hop + 1), flux])
    return flux / np.percentile(flux, 99.5), hop


def _best_shift(piece, wide):
    """Quanto piece anda dentro de wide até coincidir, e a semelhança, de 0 a 1."""
    match = fftconvolve(wide, piece[::-1], mode="valid")
    energy = np.cumsum(np.concatenate([[0.0], wide**2]))
    match = match / (np.linalg.norm(piece) * np.sqrt(energy[len(piece) :] - energy[: -len(piece)]) + 1e-9)
    shift = int(np.argmax(match))
    return shift, float(match[shift])


def find_seam(sound, period, span):
    """Acha onde a música coincide melhor com a repetição dela.

    Em cada ataque dentro de span, acerta a distância primeiro pelo ritmo, com
    5 s de música, e depois pela onda, amostra por amostra, sem se afastar mais
    de 4 ms do ritmo: só pela onda, uma nota grave casaria um ciclo adiante.
    Um ataque forte logo depois da emenda ajuda a escondê-la, por isso pesa na
    escolha. Devolve o ponto e a distância, em amostras, e a semelhança.
    """
    mono = sound.mean(axis=1)
    force, hop = _attacks(mono)
    wave = sosfiltfilt(butter(4, [80, 5000], "band", fs=SR, output="sos"), mono)
    long, wide = 2500, 60
    half, fine = int(0.6 * SR), int(0.004 * SR)
    best = (-1.0, 0, 0, 0.0)
    for step in range(int(span[0] * SR / hop), int(span[1] * SR / hop)):
        if force[step] < 0.3 or force[step] < force[max(0, step - 60) : step + 61].max():
            continue
        far = step + round(period * SR / hop)
        if step < long or far + long + wide > len(force):
            continue
        beat, _ = _best_shift(force[step - long : step + long], force[far - long - wide : far + long + wide])
        at = step * hop
        far = at + (far - step + beat - wide) * hop
        if far + half + fine > len(wave):
            continue
        shift, alike = _best_shift(wave[at - half : at + half], wave[far - half - fine : far + half + fine])
        score = alike * (0.7 + 0.3 * min(1.0, force[step]))
        if score > best[0]:
            best = (score, at, far - at + shift - fine, alike)
    return best[1:]


def close_loop(sound, at, period, fade=0.045, gap=0.004):
    """Corta a faixa um período depois da emenda e disfarça o corte.

    Nos últimos 45 ms, o fim da volta dá lugar ao que vem antes da emenda na
    primeira vez. Assim a última amostra do arquivo é vizinha da amostra em que
    a repetição recomeça. gap deixa o ataque da nota inteiro do lado de lá.
    """
    at -= int(gap * SR)
    end, size = at + period, int(fade * SR)
    old, new = sound[end - size : end], sound[at - size : at]
    alike = float((old * new).sum() / (np.linalg.norm(old) * np.linalg.norm(new) + 1e-9))
    angle = np.linspace(0.0, np.pi / 2.0, size)[:, None]
    out, back = np.cos(angle), np.sin(angle)
    # Sons iguais somam amplitude e sons diferentes somam energia.
    level = np.sqrt(out**2 + back**2 + 2.0 * max(alike, 0.0) * out * back)
    looped = sound[:end].copy()
    looped[end - size :] = (old * out + new * back) / level
    return looped, at
