#!/usr/bin/env python3
"""Gera os efeitos sonoros do jogo em audio/sfx/, todos originais.

Cada som é uma receita curta, montada de ruído, osciladores e filtros, como
os efeitos dos jogos do fim da vida do Super Nintendo. Tudo sai a 32 kHz, a
taxa do chip de som do console, com o leve abafado da interpolação dele.

As receitas usam sementes fixas, então rodar de novo gera arquivos iguais.
Para mudar um som, edite a receita e rode:

    python3 tools/sfx.py              gera todos os sons
    python3 tools/sfx.py jump land    gera só os nomes dados
    python3 tools/sfx.py --reel x.wav junta todos num arquivo para ouvir

O volume e a variação de tom de cada som no jogo ficam em audio/sfx.gd.
"""

import sys
import wave
import zlib
from pathlib import Path

import numpy as np

SR = 32000
OUT = Path(__file__).resolve().parent.parent / "audio" / "sfx"
RECIPES = {}

# Semente do ruído da receita em andamento.
_rng = np.random.default_rng(0)


def recipe(function):
    RECIPES[function.__name__] = function
    return function


# Blocos básicos ------------------------------------------------------------


def samples(seconds):
    return int(round(seconds * SR))


def times(seconds):
    return np.arange(samples(seconds)) / SR


def noise(seconds):
    return _rng.uniform(-1.0, 1.0, samples(seconds))


def ramp(start, end, seconds, curve="exp"):
    """Valor que vai de start a end, em linha reta ou exponencial."""
    n = samples(seconds)
    if curve == "exp" and start > 0 and end > 0:
        return start * (end / start) ** np.linspace(0.0, 1.0, n)
    return np.linspace(start, end, n)


def tail(n):
    """Fecha o fim de um envelope em zero, para o corte não estalar."""
    out = np.ones(n)
    fade = max(1, min(n // 5, samples(0.008)))
    out[-fade:] = np.cos(np.linspace(0.0, np.pi / 2.0, fade))
    return out


def decay(seconds, half_life):
    """Envelope que cai pela metade a cada half_life segundos."""
    return 0.5 ** (times(seconds) / half_life) * tail(samples(seconds))


def attack_decay(seconds, attack, half_life):
    t = times(seconds)
    rise = np.clip(t / max(attack, 1e-6), 0.0, 1.0)
    fall = 0.5 ** (np.maximum(t - attack, 0.0) / half_life)
    return rise * fall * tail(len(t))


def hump(seconds, peak=0.3):
    """Sobe até peak, como fração da duração, e desce até zero no fim."""
    x = np.linspace(0.0, 1.0, samples(seconds))
    up = np.sin(np.clip(x / peak, 0.0, 1.0) * np.pi / 2.0)
    down = np.cos(np.clip((x - peak) / (1.0 - peak), 0.0, 1.0) * np.pi / 2.0)
    return np.where(x < peak, up, down)


def curve(seconds, *points):
    """Curva macia que passa pelos pontos. Cada um é a fração do tempo e o valor que a curva tem
    ali."""
    fractions, values = zip(*points)
    line = np.interp(np.linspace(0.0, 1.0, samples(seconds)), fractions, values)
    wide = max(3, samples(seconds) // 12) | 1
    soft = np.hanning(wide + 2)[1:-1]
    return np.convolve(np.pad(line, wide // 2, mode="edge"), soft / soft.sum(), mode="valid")


def tone(frequency, seconds, shape="sine"):
    """Oscilador com frequência fixa ou variando, em Hz."""
    n = samples(seconds)
    frequency = np.broadcast_to(np.asarray(frequency, dtype=float), (n,))
    phase = 2.0 * np.pi * np.cumsum(frequency) / SR
    if shape == "sine":
        return np.sin(phase)
    if shape == "square":
        return np.tanh(4.0 * np.sin(phase))
    if shape == "saw":
        return 2.0 * ((phase / (2.0 * np.pi)) % 1.0) - 1.0
    if shape == "triangle":
        return 2.0 / np.pi * np.arcsin(np.sin(phase))
    raise ValueError(shape)


def bell(frequency, seconds, half_life, partials=((1.0, 1.0), (2.76, 0.4), (5.4, 0.2))):
    """Sino ou marimba: parciais inarmônicas, as altas morrem antes."""
    out = np.zeros(samples(seconds))
    for ratio, level in partials:
        out += level * tone(frequency * ratio, seconds) * decay(seconds, half_life / ratio**0.7)
    return out


def svf(x, cutoff, q=0.707, mode="low"):
    """Filtro de variável de estado. cutoff pode mudar a cada amostra."""
    n = len(x)
    cutoff = np.broadcast_to(np.asarray(cutoff, dtype=float), (n,))
    g = np.tan(np.pi * np.clip(cutoff, 10.0, SR * 0.45) / SR)
    k = 1.0 / q
    a1 = 1.0 / (1.0 + g * (g + k))
    a2 = g * a1
    a3 = g * a2
    out = np.empty(n)
    ic1 = 0.0
    ic2 = 0.0
    for i in range(n):
        v3 = x[i] - ic2
        v1 = a1[i] * ic1 + a2[i] * v3
        v2 = ic2 + a2[i] * ic1 + a3[i] * v3
        ic1 = 2.0 * v1 - ic1
        ic2 = 2.0 * v2 - ic2
        if mode == "low":
            out[i] = v2
        elif mode == "band":
            out[i] = v1 * k
        else:
            out[i] = x[i] - k * v1 - v2
    return out


def low(x, cutoff, q=0.707):
    return svf(x, cutoff, q, "low")


def high(x, cutoff, q=0.707):
    return svf(x, cutoff, q, "high")


def band(x, center, q=1.0):
    return svf(x, center, q, "band")


def at(x, seconds):
    """Atrasa o som, para montar sequências."""
    return np.concatenate([np.zeros(samples(seconds)), x])


def mix(*parts):
    n = max(len(p) for p in parts)
    out = np.zeros(n)
    for part in parts:
        out[: len(part)] += part
    return out


def grains(seconds, count, make, density_curve=1.0):
    """Espalha count sons curtos pela duração, mais densos no começo."""
    out = np.zeros(samples(seconds))
    for _ in range(count):
        start = seconds * _rng.random() ** density_curve
        grain = make()
        begin = samples(start)
        end = min(begin + len(grain), len(out))
        out[begin:end] += grain[: end - begin]
    return out


def echo(x, delay_seconds, feedback, wet, repeats=4):
    """Eco com o fim mais abafado, como o eco do Super Nintendo."""
    step = samples(delay_seconds)
    out = np.pad(x, (0, step * repeats))
    tap = x
    for i in range(1, repeats + 1):
        tap = low(tap, 5000.0) * feedback
        out[i * step : i * step + len(tap)] += wet * tap
    return out


def crush(x, amount):
    """Saturação leve, que engrossa explosões e pancadas."""
    return np.tanh(x * amount) / np.tanh(amount)


def finish(x, peak=0.89):
    """O abafado do chip do Super Nintendo, sem graves inaudíveis, sem estalo
    no fim, e o volume."""
    x = high(low(low(x, 11000.0), 13000.0), 30.0)
    fade = min(len(x), samples(0.004))
    if fade:
        x[-fade:] *= np.linspace(1.0, 0.0, fade)
    top = np.max(np.abs(x))
    return x * (peak / top) if top > 0 else x


# Peças que vários sons usam ------------------------------------------------


def thud(frequency_from, frequency_to, seconds, half_life):
    body = tone(ramp(frequency_from, frequency_to, seconds), seconds)
    return body * decay(seconds, half_life)


def click(seconds=0.004, cutoff=6000.0):
    return high(noise(seconds), cutoff) * decay(seconds, seconds / 4.0)


def burst(seconds, cutoff, half_life):
    return low(noise(seconds), cutoff) * decay(seconds, half_life)


def gust(center_from, center_to, seconds, attack, half_life, drive):
    """O ar de um estouro: ruído que desce de tom, engrossado. Fica no meio, que toda caixa toca:
    um estouro só de grave some no alto-falante de um notebook."""
    air = band(noise(seconds), ramp(center_from, center_to, seconds), 0.65)
    return crush(air / np.max(np.abs(air)) * attack_decay(seconds, attack, half_life), drive)


def blast(pitch, seconds, half_life):
    """Estouro em dois tempos: o estalo e, logo atrás, o ar que volta, por cima do grave."""
    boom = crush(thud(pitch, 0.42 * pitch, seconds, half_life), 2.7)
    strike = gust(17.5 * pitch, 3.4 * pitch, 0.35 * seconds, 0.004, 0.28 * half_life, 2.4)
    swell = gust(7.0 * pitch, 1.8 * pitch, 0.82 * seconds, 0.05, 0.9 * half_life, 1.8)
    return mix(0.5 * boom, 0.9 * strike, at(0.7 * swell, 0.035))


def whoosh(seconds, center_from, center_to, q=1.4, peak=0.3):
    center = ramp(center_from, center_to, seconds)
    return band(noise(seconds), center, q) * hump(seconds, peak)


def ping(frequency, seconds, half_life):
    return bell(frequency, seconds, half_life, ((1.0, 1.0), (2.32, 0.5), (4.25, 0.25)))


def crackle(seconds, count, low_hz=600.0, high_hz=3000.0, curve=1.6):
    def make():
        length = _rng.uniform(0.004, 0.02)
        center = _rng.uniform(low_hz, high_hz)
        return band(noise(length), center, 2.0) * decay(length, length / 3.0) * _rng.uniform(0.3, 1.0)

    return grains(seconds, count, make, curve)


def yelp(seconds, notes, dark, clean):
    """Ganido do Giorgino: um cão pequeno e rouco, com um fio de voz limpa por dentro (clean), mais
    agudo que qualquer inimigo. notes são os pontos da curva do tom, e dark, o corte de quem geme de
    boca quase fechada. Só a voz limpa soaria a pato de borracha, e só a rouca se perderia na briga."""
    jaw = hump(seconds, 0.35)
    pitch = curve(seconds, *notes)
    mouth = ((620.0 + 400.0 * jaw, 1.0, 2.2), (1500.0 + 420.0 * jaw, 0.7, 3.0), (3000.0, 0.3, 4.0))
    pure = tone(pitch, seconds) + 0.5 * tone(2.0 * pitch, seconds)
    voice = low(mix(throat(pitch, mouth, 0.3, 0.05, 0.3), clean * pure), dark)
    return voice * curve(seconds, (0.0, 0.1), (0.2, 1.0), (0.55, 0.7), (1.0, 0.0))


def struck(frequencies, seconds, half_life, damping, slope):
    """Corpo batido: a soma dos modos em que ele vibra. Os altos morrem antes (damping) e soam
    mais fracos (slope). Cada um começa numa fase, o que dá a pancada."""
    t = times(seconds)
    out = np.zeros(len(t))
    for frequency in frequencies:
        ratio = frequency / frequencies[0]
        swing = np.sin(2.0 * np.pi * (frequency * t + _rng.random()))
        out += ratio**-slope * swing * 0.5 ** (t * ratio**damping / half_life)
    return out * np.clip(t / 0.0004, 0.0, 1.0) * tail(len(t))


def roar(pitch, seconds, mouth, grit, rasp, loose=1.0, q=2.2, chest=0.0):
    """Rugido e rosnado: as pregas da garganta batem com força desigual (rasp), a boca abre e
    fecha (mouth, a curva e a força de cada tom dela) e o ar arranha junto (grit). loose é o quanto
    o tom treme, q o aperto da boca, que deixa a voz mais limpa, e chest o corpo por baixo."""
    wobble = np.clip(1.0 + loose * 9.0 * low(noise(seconds), 45.0), 0.82, 1.2)
    turns = np.cumsum(pitch * wobble) / SR
    fold = turns % 1.0
    force = _rng.uniform(1.0 - rasp, 1.0, int(turns[-1]) + 2)[turns.astype(int)]
    throat = (np.exp(-5.0 * fold) - 0.2) * force
    throat += grit * noise(seconds) * (0.35 + 0.65 * np.exp(-3.0 * fold))
    voice = mix(*(level * band(throat, curve, q) for curve, level in mouth), chest * low(throat, 420.0))
    return np.tanh(1.6 * voice / np.max(np.abs(voice)))


def pulses(rate, loose):
    """Batidas em fila, cada uma com o tamanho dela. Devolve, em cada amostra, o número da batida e
    quanto dela já passou, de 0 a 1. rate são as batidas por segundo e loose, o quanto o tamanho de
    cada uma foge do certo."""
    edges = [0.0]
    while edges[-1] < len(rate):
        edges.append(edges[-1] + SR / rate[int(edges[-1])] * _rng.uniform(1.0 - loose, 1.0 + loose))
    edges, now = np.array(edges), np.arange(len(rate))
    index = np.searchsorted(edges, now, side="right") - 1
    return index, (now - edges[index]) / np.diff(edges)[index]


def throat(pitch, mouth, grit, loose=0.12, uneven=0.45, chest=0.6):
    """Garganta de bicho: nenhuma batida das pregas é igual à outra, nem no tamanho (loose) nem na
    força (uneven), e de vez em quando uma falha, o que põe a rouquidão embaixo do tom. mouth são os
    tons da boca, com a força e o aperto de cada um, grit o ar que arranha e chest o corpo."""
    index, fold = pulses(pitch, loose)
    force = _rng.uniform(1.0 - uneven, 1.0, index[-1] + 1)
    force[1::2] *= np.where(_rng.random(len(force[1::2])) < 0.6, 0.45, 1.0)
    air = grit * noise(len(pitch) / SR) * (0.3 + 0.7 * np.exp(-3.0 * fold))
    folds = (np.exp(-5.0 * fold) - 0.2 + air) * force[index]
    voice = mix(*(level * band(folds, center, q) for center, level, q in mouth))
    voice = mix(voice, chest * low(folds, 1.6 * float(np.median(pitch))))
    return np.tanh(1.6 * voice / np.max(np.abs(voice)))


def snarl(seconds, notes, gape, size=1.0):
    """Rosnado de fera: a garganta bate baixo e desigual, a voz sobe e cai com a boca, que se abre
    mais em gape, e o ar chia entre os dentes. size é o tamanho do focinho. Se o tom só subir, com
    batidas iguais, soa a motor."""
    jaw = hump(seconds, gape)
    mouth = (
        ((300.0 + 330.0 * jaw) * size, 1.0, 2.4),
        ((950.0 + 450.0 * jaw) * size, 0.8, 3.2),
        (2300.0 * size, 0.3, 4.0),
    )
    voice = low(throat(curve(seconds, *notes), mouth, 0.7, 0.24, 0.65), 2600.0)
    teeth = band(noise(seconds), 1500.0 + 500.0 * jaw, 0.9) * (0.4 + 0.6 * jaw)
    return mix(voice, 0.23 * teeth) * curve(seconds, (0.0, 0.25), (0.45, 1.0), (0.75, 0.8), (1.0, 0.0))


def yowl(seconds, notes):
    """Miado de gato bravo: a voz arranha, a garganta rosna duas oitavas abaixo, e ele bufa no
    fim. Só o miado, sem o rosnado, soaria a brinquedo."""
    jaw = hump(seconds, 0.4)
    pitch = curve(seconds, *notes)
    mouth = ((560.0 + 480.0 * jaw, 1.0), (1500.0 + 250.0 * jaw, 0.6), (2700.0, 0.3))
    chest = ((430.0 + 260.0 * jaw, 1.0, 2.2), (1100.0 + 300.0 * jaw, 0.5, 3.0))
    voice = roar(pitch, seconds, mouth, 0.35, 0.5, 0.12, 2.4, 0.35)
    growl = low(throat(0.27 * pitch, chest, 0.6, 0.2, 0.7, 0.5), 2200.0)
    voice = low(mix(voice, 1.2 * growl), 3800.0)
    voice *= curve(seconds, (0.0, 0.2), (0.2, 1.0), (0.6, 0.8), (1.0, 0.0))
    spit = hush(0.15, ((2800.0, 0.8, 1.4), (4600.0, 0.8, 1.4)), 0.015, 0.03, 0.03, 0.4)
    return mix(voice, at(0.35 * spit, seconds - 0.07))


def chatter(*calls):
    """Macaco: gritos roucos em fila. Cada um tem o instante, o tom, a duração e a força."""

    def call(pitch, seconds):
        jaw = hump(seconds, 0.4)
        line = curve(seconds, (0.0, 0.8 * pitch), (0.4, 1.05 * pitch), (1.0, 0.82 * pitch))
        mouth = (
            (540.0 + 0.7 * pitch * jaw, 1.0, 2.6),
            (1350.0 + 200.0 * jaw, 0.55, 3.5),
            (2500.0, 0.2, 4.0),
        )
        voice = low(throat(line, mouth, 0.45, 0.08, 0.35, 0.5), 3400.0)
        return voice * curve(seconds, (0.0, 0.1), (0.25, 1.0), (0.6, 0.8), (1.0, 0.0))

    return mix(*(at(level * call(pitch, seconds), when) for when, pitch, seconds, level in calls))


def shudder(seconds, rate, depth):
    """O ronco por cima da voz: a garganta solta e prende umas rate vezes por segundo, fora de
    compasso, e depth é o quanto ela prende."""
    index, fold = pulses(np.full(samples(seconds), rate), 0.3)
    force = _rng.uniform(0.35, 1.0, index[-1] + 1)[index]
    swell = np.minimum(fold / 0.12, 1.0) * np.exp(-2.8 * np.maximum(fold - 0.12, 0.0))
    soft = np.hanning(131)
    return np.convolve(1.0 - depth + depth * swell * force, soft / soft.sum(), mode="same")


def beast(seconds, notes, shut, wide, grit=1.6, dark=3600.0):
    """Rugido de fera, largo e rouco: a boca abre no primeiro terço e fecha no fim. notes são os
    pontos da curva do tom, shut e wide os três tons da boca fechada e aberta, e dark o corte de
    quem ruge de dentro de alguma coisa."""
    jaw = curve(seconds, (0.0, 0.1), (0.3, 1.0), (0.65, 0.8), (1.0, 0.0))
    tones = (closed + (opened - closed) * jaw for closed, opened in zip(shut, wide))
    mouth = tuple(zip(tones, (1.0, 0.95, 0.5), (2.2, 2.6, 3.0)))
    voice = throat(curve(seconds, *notes), mouth, grit, 0.26, 0.8, 0.7) * shudder(seconds, 45.0, 0.45)
    return np.tanh(1.8 * low(voice, dark)) * curve(seconds, (0.0, 0.2), (0.22, 1.0), (0.62, 0.9), (1.0, 0.0))


def bark(top, size, seconds=0.17, puff=0.35):
    """Latido: a boca abre de uma vez, a voz sobe até top e despenca, e o ar estala na frente
    (puff). size é o tamanho do focinho, e quanto menor, mais fundo o cão."""
    jaw = hump(seconds, 0.4)
    pitch = curve(seconds, (0.0, 0.72 * top), (0.35, top), (1.0, 0.58 * top))
    mouth = (
        ((430.0 + 420.0 * jaw) * size, 1.0),
        ((1080.0 + 420.0 * jaw) * size, 0.9),
        ((2500.0 + 300.0 * jaw) * size, 0.35),
    )
    voice = roar(pitch, seconds, mouth, 0.3, 0.3, 0.14, 2.8, 0.25) * hump(seconds, 0.3) ** 0.7
    air = puff * band(noise(seconds), 1500.0 * size, 0.7) * attack_decay(seconds, 0.006, 0.018)
    return mix(voice, air)


def hush(seconds, bands, attack, hold, half_life, flutter=0.0):
    """Sopro de garganta: ar sem voz. bands são o tom, a força e o aperto de cada faixa, e
    flutter, o quanto o ar cospe."""
    t = times(seconds)
    swell = np.sin(np.clip(t / attack, 0.0, 1.0) * np.pi / 2.0)
    swell *= 0.5 ** (np.maximum(t - attack - hold, 0.0) / half_life)
    spit = np.clip(1.0 + flutter * 8.0 * low(noise(seconds), 38.0), 0.3, 2.0)
    air = mix(*(level * band(noise(seconds), center, q) for center, level, q in bands))
    return air * swell * spit * tail(len(t))


def iron(frequency, seconds, half_life):
    """Ferro batido: muitos modos próximos e tortos, que somem quase juntos."""
    ratios = (1.0 + 0.47 * k + 0.055 * k * k for k in range(14))
    modes = [frequency * ratio * _rng.uniform(0.97, 1.03) for ratio in ratios]
    return 0.3 * struck([mode for mode in modes if mode < 9000.0], seconds, half_life, 0.35, 0.25)


def clang(frequency, seconds, half_life):
    """Ferro maciço: o corpo não vibra, quem canta são os modos agudos, tortos e quase sem
    amortecer."""
    modes = [
        frequency * ratio * _rng.uniform(0.98, 1.02) for ratio in (1.0, 1.47, 2.09, 2.56, 3.39, 4.08, 5.23)
    ]
    ring = 0.4 * struck([mode for mode in modes if mode < 9500.0], seconds, half_life, 0.25, 0.15)
    strike = 0.9 * band(noise(0.03), 2600.0, 0.6) * decay(0.03, 0.005)
    return mix(ring, strike)


def wood(frequency, seconds, half_life):
    """Madeira batida: poucos modos, secos e ocos, e o estalo da pancada."""
    modes = [frequency * ratio for ratio in (1.0, 1.83, 2.76, 3.9, 5.4)]
    knock = band(noise(0.018), min(frequency * 5.0, 3200.0), 0.8) * decay(0.018, 0.004)
    return mix(0.55 * struck(modes, seconds, half_life, 0.9, 0.4), 1.1 * knock)


def weight(pitch, cutoff, seconds, half_life):
    """Peso que bate no chão: o ar empurrado e um grave quase parado. Um grave que cai muito
    de tom, como o do thud, vira bolha nos sons curtos."""
    air = 3.0 * low(high(noise(seconds), 90.0), cutoff) * decay(seconds, half_life)
    body = tone(ramp(pitch * 1.12, pitch * 0.94, seconds), seconds) * decay(seconds, half_life * 1.2)
    return mix(air, 0.4 * body)


def scrape(seconds, center_from, center_to, q=1.2, grip=40.0):
    """Atrito: um chiado que raspa aos trancos, grip vezes por segundo."""
    catch = 0.3 + np.abs(low(noise(seconds), grip)) * 7.0
    return band(noise(seconds), ramp(center_from, center_to, seconds), q) * catch


def creak(seconds, rate_from, rate_to, body, q=7.0):
    """Rangido: o atrito prende e solta a folha, e cada soltura bate no corpo dela. rate é
    quantas vezes por segundo, body os tons em que a folha responde."""
    sway = 1.0 + 12.0 * low(noise(seconds), 9.0)
    turns = np.cumsum(ramp(rate_from, rate_to, seconds) * np.clip(sway, 0.5, 1.6)) / SR
    slips = (np.diff(np.floor(turns), prepend=0.0) > 0).astype(float)
    slips *= _rng.uniform(0.4, 1.0, len(slips))
    grit = noise(0.005) * decay(0.005, 0.0015)
    slips = np.convolve(slips, grit)[: len(slips)]
    return mix(*(1.6 * band(slips, frequency, q) for frequency in body))


def chitter(seconds, rate_from, rate_to, body, q=4.0, loose=7.0):
    """Casca e junta que chocalham: batidas secas, de rate_from a rate_to por segundo, fora de
    compasso (loose), e cada uma acorda os tons do corpo (body, com a força de cada um)."""
    wander = np.clip(1.0 + loose * low(noise(seconds), 14.0), 0.4, 1.8)
    turns = np.cumsum(ramp(rate_from, rate_to, seconds) * wander) / SR
    taps = (np.diff(np.floor(turns), prepend=0.0) > 0).astype(float)
    taps *= _rng.uniform(0.45, 1.0, len(taps))
    taps = np.convolve(taps, noise(0.005) * decay(0.005, 0.0015))[: len(taps)]
    return np.tanh(2.1 * mix(*(level * band(taps, frequency, q) for frequency, level in body)))


def flake(low_hz, high_hz):
    """Uma lasca de gelo que salta."""
    seconds = _rng.uniform(0.008, 0.026)
    ice = band(noise(seconds), _rng.uniform(low_hz, high_hz), 1.3)
    return ice * decay(seconds, seconds / 4.0) * _rng.uniform(0.3, 1.0)


def straw(seconds, count, curve=1.0, low_hz=1600.0, high_hz=4200.0):
    """Palha que roça: muitos fiapos secos."""

    def stalk():
        length = _rng.uniform(0.005, 0.03)
        return band(noise(length), _rng.uniform(low_hz, high_hz), 0.8) * hump(length) * _rng.uniform(0.2, 1.0)

    return grains(seconds, count, stalk, curve)


def teeth(rate):
    """Broca que morde a pedra: um tranco por dente. rate são os dentes por segundo, em cada
    amostra."""
    seconds = len(rate) / SR
    bite = np.exp(-5.0 * ((np.cumsum(rate) / SR) % 1.0))
    grit = 1.4 * band(noise(seconds), 1300.0, 0.7) + 0.35 * band(noise(seconds), 3100.0, 3.0)
    return (grit + 1.6 * low(noise(seconds), 260.0)) * bite


def rubble(seconds, count, half_life, low_hz=250.0, high_hz=2000.0):
    """Pedras que caem e o ronco delas no chão."""
    rumble = low(noise(seconds), 180.0) * attack_decay(seconds, 0.01, half_life) * 2.0
    return mix(crackle(seconds, count, low_hz, high_hz, 1.8), rumble)


def stones(seconds, count, low_hz, high_hz, curve=1.6):
    """Pedaços de pedra do tamanho da pata, que batem um a um."""

    def make():
        length = _rng.uniform(0.02, 0.055)
        chunk = band(noise(length), _rng.uniform(low_hz, high_hz), 0.9) * decay(length, length / 5.0)
        return mix(1.4 * chunk, 0.3 * click(0.003, 2500.0)) * _rng.uniform(0.25, 1.0)

    return grains(seconds, count, make, curve)


def flame(seconds, attack, hold, half_life, bright=1.0):
    """Labareda: o ar é puxado em attack, o fogo abre e ronca por hold, e some. O ronco sobe
    junto com a chama, e bright diz até onde."""
    n = samples(seconds)
    t = times(seconds)
    swell = np.sin(np.clip(t / attack, 0.0, 1.0) * np.pi / 2.0) ** 2
    swell *= 0.5 ** (np.maximum(t - attack - hold, 0.0) / half_life)
    flutter = np.clip(1.0 + 5.0 * low(noise(seconds), 13.0), 0.6, 1.4)
    roar = band(high(noise(seconds), 70.0), bright * (210.0 + 460.0 * swell), 1.1)
    air = 0.5 * low(high(noise(seconds), 200.0), bright * (500.0 + 900.0 * swell))
    return (2.0 * roar + air) * flutter * swell * tail(n)


def knocks(hit):
    """Três batidas que morrem: a ferramenta errada, em qualquer material."""
    return mix(hit, at(0.45 * hit, 0.05), at(0.2 * hit, 0.1))


# Espada e combate ------------------------------------------------------------


@recipe
def sword_swing():
    return finish(whoosh(0.16, 900.0, 3400.0, 1.3, 0.35) + 0.3 * whoosh(0.16, 3000.0, 6000.0, 2.0, 0.3))


@recipe
def sword_charged():
    """Golpe carregado: o mesmo som da estocada, tocado mais devagar, o que o
    deixa mais grave e mais longo (pedido de Marcelo em 2026-12-03). O volume
    maior fica em audio/sfx.gd."""
    swing = render("sword_swing")
    slow = 0.7
    positions = np.arange(int(len(swing) / slow)) * slow
    return finish(np.interp(positions, np.arange(len(swing)), swing))


@recipe
def sword_denied():
    """Espada presa na gosma: puxa, gruda e volta."""
    grip = 0.4 + 6.0 * np.abs(low(noise(0.16), 70.0))
    pull = band(noise(0.16), ramp(420.0, 1150.0, 0.16), 3.0) * grip * hump(0.16, 0.6)
    pop = tone(ramp(520.0, 210.0, 0.05), 0.05) * attack_decay(0.05, 0.003, 0.014)
    return finish(mix(1.2 * pull, at(0.6 * pop, 0.11), 0.35 * weight(130.0, 700.0, 0.06, 0.012)))


@recipe
def sword_lock():
    """A gosma prende a espada: o tapa molhado, três voltas que apertam e a trava surda."""
    goo = low(noise(0.12), ramp(2400.0, 320.0, 0.12)) * decay(0.12, 0.03)
    turns = (low(noise(0.07), 900.0 - 180.0 * k) * hump(0.07, 0.4) for k in range(3))
    wrap = mix(*(at((0.8 + 0.32 * k) * turn, 0.09 + 0.085 * k) for k, turn in enumerate(turns)))
    clamp = mix(thud(190.0, 120.0, 0.12, 0.03), 0.4 * burst(0.08, 700.0, 0.015))
    return finish(mix(goo, wrap, at(0.8 * clamp, 0.34)))


@recipe
def immune():
    metal = bell(1840.0, 0.35, 0.09, ((1.0, 1.0), (1.48, 0.6), (2.26, 0.45), (3.04, 0.25)))
    return finish(mix(metal, 0.5 * click(0.003, 4000.0)))


@recipe
def deny():
    """Golpe errado na pedra: a lâmina tine, a pedra responde seca, e cai um farelo."""
    steel = struck([2350.0 * ratio for ratio in (1.0, 1.51, 2.27, 2.92)], 0.16, 0.02, 0.3, 0.2)
    scratch = band(noise(0.03), 1700.0, 0.7) * decay(0.03, 0.005)
    face = mix(0.9 * weight(150.0, 1700.0, 0.07, 0.012), scratch)
    return finish(mix(face, 0.42 * steel, at(0.45 * stones(0.22, 5, 700.0, 2200.0, 1.5), 0.05)))


@recipe
def deny_iron():
    """Golpe errado no ferro: as estacas da cerca e a muralha."""
    return finish(mix(clang(980.0, 0.4, 0.05), 0.9 * weight(120.0, 1100.0, 0.09, 0.016)))


@recipe
def deny_wood():
    """Golpe errado nas tábuas."""
    knock = mix(
        1.2 * wood(174.0, 0.2, 0.03), 0.5 * wood(131.0, 0.2, 0.034), 0.6 * weight(98.0, 900.0, 0.09, 0.016)
    )
    return finish(knocks(knock))


@recipe
def deny_ice():
    """Golpe errado no gelo: o vidro grosso tine, abafado, e três lascas pulam."""
    voice = ((1.0, 1.0), (2.76, 0.4), (5.4, 0.15))
    glass = mix(
        *(
            level * bell(pitch, 0.16, life, voice)
            for pitch, level, life in ((1870.0, 0.3, 0.012), (2640.0, 0.24, 0.009))
        )
    )
    crack = 1.2 * band(noise(0.05), 3600.0, 0.5) * decay(0.05, 0.007)
    chips = ((3300.0, 0.2, 0.045), (4100.0, 0.17, 0.08), (3700.0, 0.1, 0.125))
    loose = mix(*(at(level * ping(pitch, 0.05, 0.007), time) for pitch, level, time in chips))
    return finish(mix(crack, glass, weight(150.0, 1500.0, 0.07, 0.013), loose))


@recipe
def deny_fire():
    """Golpe que a parede de fogo engole: a chama se abre e volta."""
    return finish(flame(0.6, 0.1, 0.06, 0.055, 1.35))


@recipe
def bump():
    """Batida na parede, que também responde ao item sem carga: seca, oca e sem brilho."""
    body = 0.7 * mix(thud(150.0, 70.0, 0.1, 0.025), thud(300.0, 170.0, 0.09, 0.02))
    dust = 0.9 * low(high(noise(0.05), 200.0), 1300.0) * decay(0.05, 0.01)
    return finish(mix(body, dust))


# Giorgino -------------------------------------------------------------------


@recipe
def step():
    """Passo da corrida: a almofada da pata bate no chão, com um toque de
    unha. Mais encorpado desde 2026-11-08, quando Marcelo não ouvia o passo."""
    pad = thud(190.0, 95.0, 0.07, 0.018)
    scuff = 0.6 * burst(0.05, 1400.0, 0.01)
    claw = 0.45 * click(0.003, 5500.0)
    return finish(mix(pad, scuff, at(claw, 0.005)))


@recipe
def dash():
    claws = mix(*(at(0.35 * burst(0.02, 3600.0, 0.004), d) for d in (0.0, 0.025, 0.05)))
    air = low(band(high(noise(0.3), 180.0), ramp(420.0, 1000.0, 0.3), 0.9), 2200.0) * attack_decay(
        0.3, 0.05, 0.05
    )
    return finish(mix(claws, 1.5 * air))


@recipe
def hurt():
    """Dano: a pancada no corpo e o ganido curto, em duas sílabas, a segunda de boca quase fechada. Quem
    diz que doeu é a pancada: um ganido mais longo cansa onde ele apanha várias vezes seguidas, e um mais
    abafado some atrás do chefe."""
    cry = yelp(0.1, ((0.0, 640.0), (0.28, 790.0), (1.0, 550.0)), 3300.0, 0.55)
    sob = yelp(0.12, ((0.0, 530.0), (0.25, 540.0), (1.0, 370.0)), 2300.0, 0.45)
    blow = mix(weight(115.0, 920.0, 0.13, 0.025), 0.7 * burst(0.05, 2100.0, 0.01))
    return finish(mix(blow, at(0.58 * cry, 0.02), at(0.3 * sob, 0.115)))


@recipe
def low_health():
    """Aviso de vida baixa: dois toques curtos e secos, como um monitor."""
    beep = tone(1760.0, 0.05) * attack_decay(0.05, 0.003, 0.02)
    return finish(mix(beep, at(beep, 0.11)))


@recipe
def down():
    """Derrota: a pancada, dois ganidos que descem, um tom abaixo do ferimento, e o corpo no chão."""
    blow = mix(weight(110.0, 1000.0, 0.14, 0.025), 0.8 * burst(0.05, 2000.0, 0.01))
    cry = yelp(0.24, ((0.0, 540.0), (0.25, 700.0), (1.0, 460.0)), 3400.0, 0.35)
    sob = yelp(0.42, ((0.0, 440.0), (0.2, 510.0), (1.0, 250.0)), 2300.0, 0.35)
    cries = mix(0.5 * cry, at(0.42 * sob, 0.27))
    body = mix(weight(70.0, 600.0, 0.26, 0.038), 0.5 * burst(0.08, 1100.0, 0.016))
    return finish(mix(blow, at(cries, 0.03), at(0.8 * body, 0.66)))


@recipe
def jump():
    """Pulo da mola: só o som dela, sem estalo no acionamento (pedido de Marcelo em 2026-12-26)."""
    rise = ramp(230.0, 560.0, 0.12)
    held = np.full(samples(0.23), 560.0) * (1.0 + 0.06 * tone(18.0, 0.23) * decay(0.23, 0.08))
    pitch = np.concatenate([rise, held])
    coil = tone(pitch, 0.35) + 0.25 * tone(pitch * 2.0, 0.35)
    return finish(coil * attack_decay(0.35, 0.008, 0.1))


@recipe
def jump_strong():
    """Pulo da mola forte: a mola é maior, então o som é mais grave e mais longo."""
    rise = ramp(150.0, 440.0, 0.16)
    held = np.full(samples(0.3), 440.0) * (1.0 + 0.07 * tone(14.0, 0.3) * decay(0.3, 0.1))
    pitch = np.concatenate([rise, held])
    coil = tone(pitch, 0.46) + 0.3 * tone(pitch * 2.0, 0.46) + 0.12 * tone(pitch * 0.5, 0.46)
    return finish(coil * attack_decay(0.46, 0.008, 0.13))


@recipe
def land():
    return finish(mix(burst(0.08, 600.0, 0.02), 0.8 * thud(120.0, 70.0, 0.08, 0.02)))


@recipe
def ledge_drop():
    return finish(whoosh(0.14, 1400.0, 500.0, 1.2, 0.4))


def leaves(seconds, low_hz, high_hz):
    """Folhas que roçam: os fiapos da palha por cima do ar que elas empurram."""
    flutter = np.clip(1.0 + 7.0 * low(noise(seconds), 26.0), 0.3, 1.8)
    breath = 0.5 * band(noise(seconds), 0.55 * (low_hz + high_hz), 0.5) * flutter
    return mix(straw(seconds, 20, 1.0, low_hz, high_hz), breath)


def brush_past(low_hz, high_hz, peak):
    """O corpo empurra as folhas da moita, e elas voltam atrás dele, mais finas."""
    push = leaves(0.16, low_hz, high_hz) * curve(0.16, (0.0, 0.0), (0.4, 1.0), (1.0, 0.0))
    back = leaves(0.18, 1.15 * low_hz, 1.15 * high_hz) * curve(0.18, (0.0, 0.0), (0.3, 1.0), (1.0, 0.0))
    return finish(low(mix(push, at(0.7 * back, 0.1)), 3800.0), peak)


@recipe
def bush_rustle():
    """O Giorgino por dentro de uma moita. O som se repete enquanto ele anda lá dentro, então tem três
    tomadas que se revezam (TAKES em audio/sfx.gd): esta, uma mais funda e uma mais clara."""
    return brush_past(1200.0, 4300.0, 0.6)


@recipe
def bush_rustle_2():
    return brush_past(1080.0, 3900.0, 0.89)


@recipe
def bush_rustle_3():
    return brush_past(1320.0, 4700.0, 0.59)


def bubble(radius, rise):
    """Bolha de ar presa na água, que é o que faz a água soar: quanto maior ela é, em milímetros, mais
    grave canta e mais demora a calar. O tom sobe enquanto ela chega à tona."""
    damping = 130.0 / radius + 228.0 * radius**-1.5
    seconds = min(6.5 / damping, 0.25)
    pitch = 3000.0 / radius * (1.0 + rise * damping * times(seconds))
    return radius**1.2 * tone(pitch, seconds) * decay(seconds, 0.693 / damping) * np.clip(times(seconds) / 0.0008, 0.0, 1.0)


def bubbles(seconds, count, small, large, when, lean=1.5, rise=0.1):
    """Uma nuvem de bolhas, mais miúdas que graúdas. when leva um número de 0 a 1 ao instante de cada
    uma, também de 0 a 1."""
    out = np.zeros(samples(seconds))
    near, far = small ** (1.0 - lean), large ** (1.0 - lean)
    for _ in range(count):
        radius = (near + (far - near) * _rng.random()) ** (1.0 / (1.0 - lean))
        one = (0.2 + 0.8 * _rng.random() ** 2) * bubble(radius, rise * (0.4 + 1.4 * _rng.random()))
        begin = samples(seconds * min(when(_rng.random()), 0.99))
        end = min(begin + len(one), len(out))
        out[begin:end] += one[: end - begin]
    return out / np.max(np.abs(out))


@recipe
def splash():
    """Cair na água: o tapa, o ar que afunda com o corpo e volta num gole, e a nuvem de bolhas, cerrada
    no começo e rala no fim."""
    cloud = bubbles(0.75, 240, 1.0, 8.0, lambda u: 0.02 + 0.9 * u**1.8)
    slap = 0.4 * burst(0.05, 2600.0, 0.009)
    jet = low(high(noise(0.4), 500.0), 4500.0) * attack_decay(0.4, 0.015, 0.045)
    return finish(mix(cloud, slap, at(0.45 * gulp(170.0, 340.0, 0.12, 1.0), 0.05), 0.5 * jet))


@recipe
def splash_out():
    """Sair da água: a que sobe junto com o corpo e a que escorre do pelo, gota a gota."""
    lift = bubbles(0.25, 80, 0.9, 6.0, lambda u: 0.1 + 0.4 * (u + _rng.random()))
    run = bubbles(0.5, 40, 0.7, 3.5, lambda u: 0.95 * u**1.2, 1.3, 0.2)
    return finish(mix(lift, at(0.55 * run, 0.16)))


def slosh(seconds, small, large):
    """A água que o corpo empurra a cada passo."""
    cloud = bubbles(seconds, 100, small, large, lambda u: 0.1 + 0.35 * (u + _rng.random()), 1.6)
    return finish(low(cloud, 3500.0), 0.7)


@recipe
def wade():
    """O Giorgino anda dentro da água. O som se repete com os passos, então tem três tomadas que se
    revezam, como o da moita: esta, uma mais funda e uma mais clara."""
    return slosh(0.36, 1.2, 8.0)


@recipe
def wade_2():
    return slosh(0.4, 1.4, 9.5)


@recipe
def wade_3():
    return slosh(0.33, 1.0, 7.0)


@recipe
def ears_flap():
    """Batida das orelhas de voo: um sopro curto de pano e um toque leve."""
    flap = 2.4 * low(high(noise(0.2), 180.0), ramp(500.0, 1100.0, 0.2)) * attack_decay(0.2, 0.032, 0.028)
    tick = tone(880.0, 0.05) * attack_decay(0.05, 0.003, 0.008)
    return finish(mix(flap, at(0.08 * tick, 0.02)))


@recipe
def ears_flap_strong():
    """Batida das Orelhas x2: o mesmo pano no dobro do tamanho, que empurra mais ar, demora mais a
    passar e tem um corpo grave."""
    air = low(high(noise(0.36), 120.0), curve(0.36, (0.0, 320.0), (0.3, 1250.0), (1.0, 380.0)))
    flap = 2.4 * air * attack_decay(0.36, 0.055, 0.05)
    return finish(mix(flap, at(0.5 * thud(170.0, 85.0, 0.2, 0.045), 0.02)))


@recipe
def ears_warning():
    """O voo está no último segundo: um toque curto e agudo a cada batida, como o tique
    de um metrônomo."""
    return finish(mix(ping(1760.0, 0.05, 0.01), 0.3 * click(0.002, 5000.0)), 0.6)


@recipe
def ears_spent():
    """O tempo de voo das orelhas acabou: dois tons que descem, desafinados, e o
    sopro que perde a força."""
    first = tone(ramp(620.0, 520.0, 0.08), 0.08, "triangle") * attack_decay(0.08, 0.005, 0.04)
    second = tone(ramp(440.0, 300.0, 0.16), 0.16, "triangle") * attack_decay(0.16, 0.005, 0.07)
    sigh = whoosh(0.18, 1600.0, 500.0, 1.2, 0.2)
    return finish(mix(first, at(second, 0.09), 0.4 * sigh))


@recipe
def fall():
    """Queda num buraco: um assobio que desce e some no fundo."""
    pitch = ramp(900.0, 140.0, 0.4)
    whistle = tone(pitch, 0.4) * attack_decay(0.4, 0.01, 0.18)
    return finish(mix(0.6 * whistle, 0.4 * whoosh(0.3, 1200.0, 300.0, 1.2, 0.3)))


@recipe
def fall_through():
    """Queda para o andar de baixo: o escorregão na borda, o ar passando e um assobio que
    desce, mais grave e mais solto que o da queda que fere."""
    slip = 0.5 * mix(burst(0.05, 1100.0, 0.012), at(burst(0.05, 900.0, 0.012), 0.06))
    air = 0.7 * low(noise(0.85), ramp(1700.0, 320.0, 0.85)) * attack_decay(0.85, 0.2, 0.22)
    pitch = ramp(740.0, 175.0, 0.8) * (1.0 + 0.01 * tone(6.0, 0.8))
    whistle = (tone(pitch, 0.8) + 0.08 * tone(2.0 * pitch, 0.8)) * attack_decay(0.8, 0.06, 0.26)
    return finish(mix(slip, at(air, 0.04), at(0.75 * whistle, 0.07)))


@recipe
def sucked():
    """Engolido por um buraco negro: o ar que roda cada vez mais depressa, o assobio que desce com
    ele e, no fim, um gole surdo lá no fundo."""
    whirl = tone(ramp(2.2, 15.0, 0.95), 0.95)
    swell = curve(0.95, (0.0, 0.0), (0.12, 0.65), (0.72, 1.0), (1.0, 0.0))
    air = band(noise(0.95), ramp(1500.0, 260.0, 0.95) * (1.0 + 0.3 * whirl), 1.2)
    whistle = tone(ramp(840.0, 105.0, 0.95) * (1.0 + 0.045 * whirl), 0.95)
    whole = (1.5 * air + 0.42 * whistle) * swell * (0.72 + 0.28 * whirl)
    return finish(mix(whole, at(0.55 * thud(150.0, 62.0, 0.24, 0.06), 0.84)))


def soft_paws(pitch, cutoff, seconds, half_life, body):
    """Patas no chão: o ar abafado que elas empurram, com a entrada arredondada, e o corpo que pesa
    atrás dele."""
    air = low(high(noise(seconds), 130.0), cutoff) * attack_decay(seconds, 0.004, half_life)
    fall = thud(1.25 * pitch, 0.85 * pitch, seconds, 1.2 * half_life)
    return mix(air / np.max(np.abs(air)), body * fall)


@recipe
def land_strong():
    """Pouso do pulo da mola forte, do dobro da altura: as patas da frente, as de trás e a poeira que se
    abre dos lados."""
    front = crush(soft_paws(78.0, 460.0, 0.16, 0.028, 0.9), 1.6)
    back = 0.45 * soft_paws(98.0, 600.0, 0.09, 0.015, 0.6)
    dust = 0.2 * low(high(noise(0.28), 200.0), ramp(1100.0, 450.0, 0.28)) * attack_decay(0.28, 0.055, 0.055)
    return finish(mix(front, at(back, 0.036), at(dust, 0.024)))


@recipe
def land_deep():
    """Chegada ao andar de baixo: as quatro patas no chão e a poeira em volta."""
    body = mix(weight(68.0, 620.0, 0.3, 0.036), 0.7 * burst(0.09, 1700.0, 0.014))
    dust = 0.4 * low(noise(0.45), ramp(1500.0, 500.0, 0.45)) * attack_decay(0.45, 0.07, 0.09)
    paws = mix(*(at(0.6 * burst(0.05, 1500.0, 0.01), time) for time in (0.018, 0.04, 0.075)))
    return finish(echo(mix(body, paws, at(dust, 0.03)), 0.1, 0.3, 0.16, 2))


def mutter(seconds, *notes):
    """Resmungo do Giorgino, de boca fechada."""
    shut = ((330.0, 1.0, 2.0), (900.0, 0.35, 3.0))
    voice = low(throat(curve(seconds, *notes), shut, 0.5, 0.12, 0.6, 0.6), 1400.0)
    return voice * curve(seconds, (0.0, 0.0), (0.4, 1.0), (1.0, 0.7))


def grouch(peak, *line):
    """Latido do Giorgino que reclama: ele resmunga, abre a boca no tick 6 e a fecha resmungando. line é a
    curva do tom enquanto a boca está aberta. A garganta raspa também uma oitava abaixo, porque só a voz de
    cima soaria a brinquedo."""
    seconds = 0.26
    jaw = curve(seconds, (0.0, 0.1), (0.2, 1.0), (0.6, 0.7), (1.0, 0.0))
    pitch = curve(seconds, *line)
    mouth = (
        (580.0 + 570.0 * jaw, 1.0, 3.0),
        (1460.0 + 570.0 * jaw, 1.0, 3.9),
        (3380.0 + 400.0 * jaw, 0.25, 4.8),
    )
    pure = tone(pitch, seconds) + 0.5 * tone(2.0 * pitch, seconds)
    under = low(throat(0.5 * pitch, mouth[:2], 0.5, 0.15, 0.6, 0.5), 2600.0)
    voice = mix(throat(pitch, mouth, 0.5, 0.07, 0.3, 0.2), 0.3 * pure, 0.15 * under)
    voice *= curve(seconds, (0.0, 0.0), (0.06, 0.95), (0.4, 1.0), (0.75, 0.6), (1.0, 0.0))
    air = 0.15 * band(noise(seconds), 2000.0, 0.7) * attack_decay(seconds, 0.006, 0.018)
    before = 0.32 * mutter(0.13, (0.0, 205.0), (1.0, 270.0))
    after = 0.2 * mutter(0.16, (0.0, 350.0), (1.0, 255.0))
    return finish(mix(before, at(mix(voice, air), 0.1), at(after, 0.31)), peak)


@recipe
def hero_bark():
    """O Giorgino parado, que olha para a tela e reclama da demora: a voz ondula, como a de quem discute. É
    o único latido dele no jogo. A outra tomada (TAKES em audio/sfx.gd) sobe, como a de quem pergunta."""
    return grouch(0.726, (0.0, 450.0), (0.2, 640.0), (0.45, 540.0), (0.62, 595.0), (1.0, 320.0))


@recipe
def hero_bark_2():
    return grouch(0.89, (0.0, 385.0), (0.45, 640.0), (0.7, 590.0), (1.0, 385.0))


@recipe
def paw_tap():
    """A pata que bate no chão de impaciência, na mesma espera: a almofada e as três unhas, mais leve que o
    passo da corrida."""
    nails = ((0.0, 0.6), (0.008, 0.42), (0.015, 0.27))
    claws = (at(level * high(noise(0.004), 2200.0) * decay(0.004, 0.0009), when) for when, level in nails)
    return finish(mix(soft_paws(150.0, 1500.0, 0.05, 0.008, 0.2), *claws))


# Ferramentas ------------------------------------------------------------------


@recipe
def fire_shoot():
    """Bola de fogo que sai: a labareda curta e o ar que ela empurra."""
    return finish(mix(flame(0.5, 0.06, 0.07, 0.055, 1.6), 0.4 * whoosh(0.3, 700.0, 1700.0, 1.2, 0.3)))


@recipe
def fire_hit():
    """Bola de fogo que se desfaz: um sopro surdo."""
    return finish(mix(flame(0.4, 0.014, 0.03, 0.045, 1.5), 0.5 * weight(96.0, 900.0, 0.1, 0.018)))


def fuse(seconds, level_from, level_to, center_from, center_to):
    """O chiado de um pavio, que treme enquanto queima."""
    flutter = 0.55 + 0.45 * np.clip(np.abs(low(noise(seconds), 45.0)) * 9.0, 0.0, 1.4)
    hiss = band(high(noise(seconds), 2200.0), ramp(center_from, center_to, seconds), 0.6)
    return hiss * flutter * ramp(level_from, level_to, seconds)


def spit():
    """Uma faísca que o pavio cospe."""
    return band(noise(0.008), _rng.uniform(2600.0, 5200.0)) * decay(0.008, 0.002) * _rng.uniform(0.4, 1.0)


@recipe
def bomb_place():
    """Bomba no chão: a bola de ferro bate na pedra, e o pavio pega e fica chiando baixo até o aviso."""
    shell = struck([310.0, 684.0, 1130.0, 1790.0], 0.1, 0.012, 0.5, 0.5)
    drop = mix(0.7 * thud(170.0, 95.0, 0.1, 0.025), 0.35 * shell, 0.8 * weight(130.0, 1500.0, 0.08, 0.012))
    burning = fuse(0.95, 0.42, 0.24, 4900.0, 4000.0) * attack_decay(0.95, 0.05, 2.0)
    return finish(mix(drop, at(mix(burning, 0.26 * grains(0.95, 15, spit, 1.0)), 0.05)))


@recipe
def bomb_hiss():
    """O aviso da bomba: no meio segundo em que ela pisca (WARNING_TIME em items/bomb.gd) o
    chiado cresce, e uma batida curta sobe de tom a cada pisca, até a explosão."""
    seconds = 0.5
    burning = fuse(seconds, 0.4, 0.9, 3900.0, 6000.0)
    beats = mix(*(at((0.35 + 0.13 * i) * bell(620.0 * 1.09**i, 0.05, 0.009), i * 0.1) for i in range(5)))
    return finish(mix(0.8 * burning, 0.4 * grains(seconds, 18, spit, 0.7), 0.55 * beats))


@recipe
def explosion():
    """Bomba: o estouro redondo, que rola na sala, e as pedras que caem. O ataque leva 30 ms: com
    um estalo na frente, soaria a tiro."""
    air = mix(
        low(noise(1.0), ramp(1500.0, 170.0, 1.0)),
        0.8 * band(noise(1.0), ramp(675.0, 238.0, 1.0), 0.8),
    )
    roll = crush(air / np.max(np.abs(air)) * attack_decay(1.0, 0.03, 0.17), 1.6)
    boom = tone(ramp(84.0, 42.0, 0.8), 0.8) * attack_decay(0.8, 0.03, 0.16)
    debris = crackle(1.0, 26, 260.0, 1100.0, 1.1)
    return finish(echo(mix(roll, 0.55 * boom, at(0.25 * debris, 0.19)), 0.09, 0.35, 0.22, 3))


# Baús, chaves e portas --------------------------------------------------------


@recipe
def chest_open():
    """Baú que abre: o fecho salta, a tampa range, passa do ponto e bate atrás no nono tick, como no
    desenho (o clipe open de tools/pixel/sprites/objects.py)."""
    clasp = mix(
        0.35 * click(0.004, 2400.0), 0.35 * iron(860.0, 0.05, 0.007), at(0.25 * click(0.003, 3000.0), 0.018)
    )
    lid = creak(0.15, 85.0, 190.0, (420.0, 690.0, 1120.0, 1750.0), 4.0) * hump(0.15, 0.7)
    stop = mix(
        wood(236.0, 0.12, 0.017), 0.5 * weight(112.0, 900.0, 0.08, 0.013), 0.16 * iron(520.0, 0.07, 0.011)
    )
    return finish(mix(clasp, at(0.8 * lid, 0.008), at(0.85 * stop, 0.15)))


@recipe
def item_tool():
    notes = (523.25, 659.25, 783.99, 1046.5)
    melody = mix(*(at(0.8 * bell(f, 0.5, 0.18), i * 0.075) for i, f in enumerate(notes)))
    chord = mix(*(at(0.35 * bell(f, 0.8, 0.3), 0.3) for f in (1046.5, 1318.5, 1568.0)))
    return finish(echo(mix(melody, chord), 0.11, 0.4, 0.3, 3))


@recipe
def item_heart():
    """Coração do baú, que aumenta a vida para sempre: duas batidas do coração e o acorde que se abre
    por cima delas, com a última nota mais longa."""
    voice = ((1.0, 1.0), (2.0, 0.3), (3.0, 0.1))
    beat = weight(82.0, 420.0, 0.16, 0.035)
    climb = ((587.33, 0.0, 0.22), (739.99, 0.09, 0.22), (880.0, 0.18, 0.22), (1174.66, 0.3, 0.3))
    notes = mix(*(at(0.55 * bell(f, 1.0, half, voice), time) for f, time, half in climb))
    strings = [
        low(tone(f * off, 0.9, "saw"), 1500.0) for f in (293.66, 440.0, 587.33) for off in (0.997, 1.003)
    ]
    swell = 0.09 * mix(*strings) * hump(0.9, 0.35)
    return finish(echo(mix(0.7 * beat, at(0.5 * beat, 0.15), notes, at(swell, 0.12)), 0.12, 0.42, 0.3, 4))


@recipe
def bone_pick():
    """Ossinho que devolve vida, pego toda hora: a dentada no osso e três notas miúdas de marimba."""
    snap = mix(0.6 * click(0.003, 3200.0), 0.5 * struck((1240.0, 2010.0, 3320.0), 0.05, 0.007, 0.5, 0.5))
    hollow = 0.5 * low(high(noise(0.03), 500.0), 2600.0) * decay(0.03, 0.006)
    bite = mix(snap, hollow, at(0.6 * snap, 0.035))
    voice = ((1.0, 1.0), (4.0, 0.22), (9.2, 0.05))
    climb = ((739.99, 0.7), (880.0, 0.8), (1174.66, 0.8))
    notes = mix(*(at(level * bell(f, 0.2, 0.05, voice), 0.055 * i) for i, (f, level) in enumerate(climb)))
    return finish(mix(0.45 * bite, at(notes, 0.02)))


@recipe
def item_key():
    """Chave que tilinta na argola."""

    def tooth(frequency):
        modes = [frequency * ratio for ratio in (1.0, 1.51, 2.24, 2.87)]
        return mix(0.5 * struck(modes, 0.2, 0.024, 0.35, 0.5), 0.3 * click(0.002, 4000.0))

    hits = (
        (2150.0, 0.0, 1.0),
        (2890.0, 0.05, 0.55),
        (2390.0, 0.085, 0.8),
        (3120.0, 0.14, 0.4),
        (2230.0, 0.185, 0.5),
        (2760.0, 0.25, 0.25),
    )
    return finish(mix(*(at(level * tooth(frequency), time) for frequency, time, level in hits)))


@recipe
def door_locked():
    """Porta trancada: o ombro na madeira, a folha que bate no ferrolho e volta, e a corrente
    do cadeado que chacoalha."""
    push = mix(wood(104.0, 0.24, 0.03), weight(70.0, 700.0, 0.14, 0.022))
    bolt = mix(0.5 * iron(330.0, 0.12, 0.016), 0.4 * click(0.004, 2200.0))

    def link():
        return iron(_rng.uniform(700.0, 1250.0), 0.05, 0.006) * _rng.uniform(0.3, 1.0)

    chain = 0.35 * grains(0.16, 9, link, 1.3)
    rebound = mix(0.5 * push, 0.6 * bolt)
    return finish(mix(push, at(bolt, 0.02), at(rebound, 0.115), at(chain, 0.03)))


@recipe
def gate_open():
    """Portão que abre: a chave gira, o ferrolho sai e as duas folhas correm e param na parede,
    logo que somem do vão (14 ticks)."""
    key = mix(click(0.004, 3000.0), 0.4 * iron(900.0, 0.05, 0.008), at(0.8 * click(0.004, 2500.0), 0.035))
    bolt = mix(
        0.8 * iron(185.0, 0.16, 0.026), 0.9 * wood(130.0, 0.14, 0.024), 0.7 * weight(88.0, 900.0, 0.1, 0.02)
    )
    roll = low(scrape(0.24, 320.0, 220.0, 0.7, 24.0), 1200.0) * hump(0.24, 0.45)
    groan = creak(0.24, 50.0, 76.0, (310.0, 520.0, 830.0)) * hump(0.24, 0.5)
    stop = mix(wood(118.0, 0.2, 0.034), 1.1 * weight(74.0, 800.0, 0.2, 0.034), 0.25 * iron(210.0, 0.12, 0.02))
    return finish(
        mix(
            0.7 * key,
            at(0.9 * bolt, 0.05),
            at(2.1 * roll, 0.075),
            at(1.1 * groan, 0.075),
            at(0.8 * stop, 0.29),
        )
    )


@recipe
def boss_gate_open():
    """Portão do chefe: o ferrolho enorme corre, a caveira se parte, as folhas gemem e batem na
    parede quando somem do vão (21 ticks), e fica o eco da sala que espera do outro lado."""
    bolt = mix(iron(112.0, 0.45, 0.06), 0.9 * wood(92.0, 0.2, 0.03), weight(64.0, 1100.0, 0.2, 0.034))
    skull = mix(*(at(0.6 * burst(0.05, 3200.0, 0.008), time) for time in (0.0, 0.03, 0.05)))
    groan = creak(0.3, 30.0, 52.0, (190.0, 330.0, 560.0, 910.0), 4.0) * hump(0.3, 0.6)
    grind = low(high(scrape(0.3, 420.0, 260.0, 0.6, 22.0), 110.0), 1300.0) * hump(0.3, 0.65)
    slam = crush(
        mix(weight(52.0, 800.0, 0.6, 0.085), 0.6 * wood(82.0, 0.3, 0.045), 0.35 * iron(128.0, 0.5, 0.06)), 1.4
    )
    parts = (
        0.8 * bolt,
        at(0.6 * bolt, 0.075),
        at(skull, 0.08),
        at(0.9 * groan, 0.07),
        at(2.2 * grind, 0.07),
        at(slam, 0.36),
    )
    return finish(echo(mix(*parts), 0.14, 0.46, 0.27, 5))


@recipe
def boss_gate_locked():
    """Portão do chefe sem a chave grande: um baque só, fundo, de ferro e madeira grossa, e as
    argolas balançando."""
    knock = mix(wood(92.0, 0.32, 0.05), 0.8 * iron(118.0, 0.34, 0.05), 1.1 * weight(62.0, 900.0, 0.18, 0.032))
    swings = ((392.0, 0.05, 0.36), (430.0, 0.11, 0.26), (392.0, 0.18, 0.17), (430.0, 0.26, 0.09))
    rings = mix(*(at(level * iron(pitch, 0.13, 0.02), time) for pitch, time, level in swings))
    return finish(echo(mix(knock, rings), 0.12, 0.3, 0.14, 2))


@recipe
def enter_dungeon():
    """Entrada na dungeon: três passos que ecoam lá dentro e o ar frio que desce."""
    pace = mix(1.2 * burst(0.05, 1500.0, 0.01), 0.8 * weight(112.0, 700.0, 0.08, 0.014))
    draft = 0.8 * low(noise(0.8), ramp(1300.0, 240.0, 0.8)) * hump(0.8, 0.35)
    paces = mix(pace, at(0.8 * pace, 0.17), at(0.6 * pace, 0.34))
    return finish(echo(mix(paces, at(draft, 0.05)), 0.14, 0.5, 0.5, 4))


@recipe
def leave_dungeon():
    """Saída para o ar livre: três passos, cada um mais claro e com menos eco, e uma brisa."""
    paces = []
    for i, (cutoff, pitch) in enumerate(((750.0, 92.0), (1250.0, 108.0), (2000.0, 126.0))):
        sole = 1.5 * band(noise(0.09), cutoff, 0.8) * attack_decay(0.09, 0.004, 0.013)
        paw = mix(sole, weight(pitch, 0.7 * cutoff + 200.0, 0.1, 0.016))
        paces.append(at(echo(paw, 0.11, 0.4, 0.4 - 0.18 * i, 2), 0.15 * i))
    breeze = band(high(noise(1.1), 350.0), ramp(620.0, 1000.0, 1.1), 1.0) * attack_decay(1.1, 0.42, 0.17)
    return finish(mix(*paces, at(0.24 * breeze, 0.1)))


def flight(brightness, force):
    """Quatro passos de pata numa escada de pedra: a almofada, um pouco de areia e as unhas, no
    eco do vão. brightness diz até que frequência se ouve cada passo, que é o que conta se ele se
    afasta ou chega, e force, a força dele."""
    steps = []
    for cutoff, level, time in zip(brightness, force, (0.0, 0.138, 0.256, 0.384)):
        pad = 2.4 * low(high(noise(0.1), 70.0), 230.0) * attack_decay(0.1, 0.008, 0.017)
        sand = 0.25 * band(noise(0.07), 3300.0, 0.6) * attack_decay(0.07, 0.012, 0.011)
        nails = (
            at(nail * high(noise(0.004), 2600.0) * decay(0.004, 0.0009), when)
            for when, nail in ((0.0, 0.85), (0.013, 1.1), (0.027, 0.75), (0.038, 0.45))
        )
        steps.append(at(level * low(mix(pad, sand, *nails), cutoff), time))
    walk = mix(*steps)
    # Três ecos curtos, de tempos que não casam, fazem a pedra em volta.
    walls = mix(*(echo(walk, delay, 0.7, 1.0, 9) for delay in (0.029, 0.041, 0.053)))
    walls -= 3.0 * np.pad(walk, (0, len(walls) - len(walk)))
    return finish(mix(walk, 0.24 * low(high(walls, 200.0), 4600.0)))


@recipe
def stairs_down():
    """Escada para o andar de baixo: cada passo mais abafado e mais longe."""
    return flight((5200.0, 3900.0, 2900.0, 2100.0), (1.0, 0.92, 0.8, 0.66))


@recipe
def stairs_up():
    """Escada para o andar de cima: cada passo mais claro."""
    return flight((2100.0, 2800.0, 3600.0, 4400.0), (0.75, 0.88, 0.92, 0.64))


# Bloqueios ----------------------------------------------------------------------


@recipe
def wall_break():
    crack = 0.5 * high(noise(0.03), 1200.0) * decay(0.03, 0.006)
    rubble = crackle(0.8, 55, 250.0, 2200.0, 1.7)
    rumble = low(noise(0.8), 180.0) * attack_decay(0.8, 0.01, 0.2) * 2.0
    return finish(mix(crack, rubble, 0.8 * rumble))


def split(pitch, level):
    """Uma tábua que racha: o estalo seco, o corpo dela, que quase não soa, e as fibras que
    rasgam atrás."""

    def fiber():
        tear = band(noise(0.006), _rng.uniform(1300.0, 4800.0), 1.0) * decay(0.006, 0.0014)
        return tear * _rng.uniform(0.25, 1.0)

    modes = sorted(_rng.uniform(420.0, 2400.0) for _ in range(6))
    snap = mix(
        0.55 * struck(modes, 0.07, 0.0055, 0.2, 0.15),
        1.3 * band(noise(0.012), 2600.0, 0.5) * decay(0.012, 0.0022),
        0.45 * weight(150.0, 1200.0, 0.05, 0.007),
    )
    board = mix(0.55 * wood(pitch, 0.08, 0.009), 0.5 * weight(120.0, 900.0, 0.07, 0.012))
    return level * mix(snap, board, at(grains(0.15, int(24 * level), fiber, 1.7), 0.006))


@recipe
def boards_break():
    """Tábuas que se partem: quatro rachaduras fora de compasso, que passam da explosão que
    sai junto, e as ripas que caem, sem tom de tambor."""

    def slat():
        knock = 0.5 * band(noise(0.012), 2000.0, 0.6) * decay(0.012, 0.0025)
        return mix(0.5 * wood(_rng.uniform(300.0, 620.0), 0.06, 0.007), knock) * _rng.uniform(0.25, 0.75)

    cracks = ((310.0, 0.0, 0.8), (262.0, 0.12, 1.0), (350.0, 0.25, 0.9), (294.0, 0.39, 0.6))
    breaks = mix(*(at(split(pitch, level), time) for pitch, time, level in cracks))
    return finish(crush(mix(breaks, at(0.8 * grains(0.5, 9, slat, 1.1), 0.46)), 1.3))


@recipe
def crate_break():
    """Caixote que cede a um golpe: a caixa oca, as tábuas que racham juntas e três pedaços que
    caem no chão, nos ticks 14, 18 e 23 do desenho."""

    def piece(pitch):
        knock = 0.6 * band(noise(0.012), 2000.0, 0.6) * decay(0.012, 0.0026)
        return mix(0.6 * wood(pitch, 0.08, 0.01), knock, 0.35 * weight(140.0, 800.0, 0.05, 0.009))

    hollow = mix(0.9 * wood(196.0, 0.14, 0.022), 0.5 * band(noise(0.1), 420.0, 2.2) * decay(0.1, 0.018))
    crack = mix(split(350.0, 0.9), at(0.6 * split(280.0, 0.7), 0.03))
    falls = ((430.0, 0.233, 0.42), (520.0, 0.3, 0.3), (380.0, 0.383, 0.24))
    pieces = mix(*(at(level * piece(pitch), time) for pitch, time, level in falls))
    return finish(crush(mix(hollow, at(crack, 0.006), pieces), 1.25))


@recipe
def iron_break():
    """Muralha de ferro que cede: a chapa estoura, dobra e cai batendo no chão."""
    sheet = mix(iron(98.0, 0.9, 0.13), 0.7 * iron(151.0, 0.8, 0.1), 0.9 * clang(870.0, 0.8, 0.1))
    blow = mix(1.3 * weight(58.0, 900.0, 0.4, 0.05), 0.9 * burst(0.12, 3600.0, 0.018))

    def plate(frequency):
        return mix(
            0.7 * clang(frequency, 0.3, 0.035),
            0.5 * iron(frequency / 6.0, 0.2, 0.03),
            weight(80.0, 1000.0, 0.1, 0.018),
        )

    falls = (
        (1130.0, 0.26, 0.6),
        (890.0, 0.37, 0.5),
        (1310.0, 0.43, 0.35),
        (1010.0, 0.55, 0.28),
        (1190.0, 0.59, 0.18),
    )
    plates = mix(*(at(level * plate(frequency), time) for frequency, time, level in falls))
    return finish(
        echo(mix(crush(mix(sheet, blow), 1.2), plates, 0.5 * rubble(0.75, 22, 0.14)), 0.11, 0.3, 0.14, 2)
    )


@recipe
def fan_blow():
    """Sopro da ventarola: ar macio, que sobe e desce. Repete enquanto o
    sopro dura."""
    return finish(low(whoosh(0.42, 480.0, 1250.0, 0.9, 0.4), 2600.0))


@recipe
def fire_out():
    """Fogo apagado pelo sopro: o ar bate na chama e sobra a fumaça chiando."""
    gust = flame(0.5, 0.08, 0.04, 0.05, 1.2)
    steam = 0.5 * low(high(noise(0.7), 1900.0), 6500.0) * attack_decay(0.7, 0.1, 0.1)
    return finish(mix(gust, at(steam, 0.06)))


@recipe
def bazooka_shot():
    """Disparo da bazuca: a pancada no oco do tubo e o chiado do foguete saindo."""
    kick = mix(0.6 * thud(140.0, 60.0, 0.18, 0.05), 0.7 * burst(0.05, 2600.0, 0.01))
    tube = mix(
        0.4 * struck([196.0, 404.0, 617.0, 980.0], 0.24, 0.035, 0.4, 0.5),
        0.6 * gust(900.0, 260.0, 0.16, 0.003, 0.024, 2.0),
    )
    hiss = 0.8 * whoosh(0.35, 2400.0, 900.0, 1.2, 0.2)
    return finish(mix(kick, tube, at(hiss, 0.02)))


@recipe
def big_explosion():
    """Explosão da bazuca: a da bomba mais grave, longa e com mais destroços."""
    debris = crackle(1.4, 80, 300.0, 2600.0, 1.6)
    return finish(echo(mix(blast(60.0, 1.4, 0.26), 0.45 * debris), 0.12, 0.4, 0.3, 4))


def gulp(low_hz, high_hz, seconds, level):
    """Bolha grossa que incha e estoura: a nota sobe depressa."""
    pitch = ramp(low_hz, high_hz, seconds)
    body = tone(pitch, seconds) + 0.45 * tone(2.0 * pitch, seconds) + 0.2 * tone(3.0 * pitch, seconds)
    return level * body * curve(seconds, (0.0, 0.0), (0.25, 0.7), (0.7, 1.0), (1.0, 0.0))


@recipe
def lava_bubble():
    """Bolha de lava que anda: um gole só, mole, com o ar quente que sai dele e o fogo que fica."""
    air = 2.2 * band(high(noise(0.2), 120.0), ramp(260.0, 900.0, 0.2), 2.6) * hump(0.2, 0.55)
    burn = 0.3 * flame(0.42, 0.05, 0.05, 0.06, 1.3)
    return finish(mix(gulp(160.0, 360.0, 0.14, 0.7), 0.6 * air, at(burn, 0.12)))


@recipe
def ice_melt():
    rough = 0.4 + np.abs(low(noise(0.6), 90.0)) * 8.0
    sizzle = high(noise(0.6), 3200.0) * rough * attack_decay(0.6, 0.02, 0.18)
    drips = mix(*(at(0.5 * tone(ramp(1200.0, 2600.0, 0.025), 0.025) * hump(0.025), d) for d in (0.32, 0.45)))
    return finish(mix(sizzle, drips))


def split_ice(top, level):
    """Um estalo por dentro do gelo grosso, em que o agudo chega antes do grave."""
    chirp = 0.7 * tone(ramp(top, 380.0, 0.08), 0.08, "triangle") * decay(0.08, 0.016)
    return level * mix(
        0.9 * band(noise(0.05), 2600.0, 0.5) * decay(0.05, 0.007), chirp, weight(140.0, 1300.0, 0.09, 0.018)
    )


@recipe
def ice_strain():
    """Gelo eterno que cede ao Fogo x3: três estalos fundos que apressam até ele ceder."""
    return finish(
        mix(
            *(
                at(split_ice(top, level), beat)
                for beat, level, top in ((0.0, 0.7, 3400.0), (0.19, 0.85, 3900.0), (0.34, 1.0, 4500.0))
            )
        )
    )


def icicle(pitch, level):
    """Caco fino de gelo, que tine e logo se cala."""
    ring = struck((pitch, 2.3 * pitch, 3.7 * pitch), 0.08, 0.01, 0.35, 0.35)
    return level * mix(0.6 * ring, 0.5 * high(noise(0.004), 2500.0) * decay(0.004, 0.001))


def fracture(beats, pitch, peak):
    """O gelo do chão que racha sem quebrar, pelos 8 ticks em que o desenho abre a rachadura: três
    estalos nas horas de beats, cada um mais fraco, e entre eles os fios que correm e uns cacos finos,
    em volta de pitch. Toca a cada pulo no gelo, então é curto e sem o agudo mais áspero, e o pico de
    cada tomada deixa as três com a mesma força."""

    def snap(level, center):
        crisp = high(noise(0.02), center) * decay(0.02, 0.0028)
        return level * mix(crisp, 0.5 * band(noise(0.03), 0.55 * center, 1.2) * decay(0.03, 0.005))

    snaps = mix(snap(1.0, 1500.0), at(snap(0.6, 2000.0), beats[0]), at(snap(0.45, 2500.0), beats[1]))
    lines = grains(0.15, 9, lambda: flake(1300.0, 3600.0), 1.3)
    chips = ((0.018, 1.0, 0.6), (0.066, 1.23, 0.5), (0.118, 1.11, 0.4), (0.17, 1.4, 0.25))
    ticks = mix(*(at(icicle(ratio * pitch, level), when) for when, ratio, level in chips))
    whole = mix(snaps, lines, 0.5 * ticks, 0.3 * weight(210.0, 1500.0, 0.06, 0.01))
    return finish(low(whole, 4500.0), peak)


@recipe
def ice_crack():
    """O primeiro pulo numa casa de gelo: ela racha, junto com o som do pouso. São três tomadas que se
    revezam, porque o som se repete a cada pulo."""
    return fracture((0.045, 0.1), 2350.0, 0.7)


@recipe
def ice_crack_2():
    return fracture((0.06, 0.092), 2080.0, 0.89)


@recipe
def ice_crack_3():
    return fracture((0.034, 0.112), 2560.0, 0.675)


@recipe
def ice_break():
    """O segundo pulo na mesma casa: a placa se parte em três lances, e os pedaços viram e afundam por
    14 ticks. A água é o splash, que toca no tick seguinte."""

    def slab(level, center):
        crack = 1.5 * band(noise(0.06), center, 0.45) * decay(0.06, 0.009)
        return level * mix(crack, 0.5 * weight(92.0, 1100.0, 0.18, 0.026))

    plate = mix(slab(1.0, 2200.0), at(slab(0.75, 2800.0), 0.034), at(slab(0.45, 3300.0), 0.08))
    turns = ((1580.0, 0.8, 0.06), (1260.0, 0.8, 0.115), (1890.0, 0.55, 0.17), (1430.0, 0.4, 0.225))
    lumps = mix(*(at(ice_lump(pitch, level), when) for pitch, level, when in turns))
    falls = ((1750.0, 0.9, 0.012), (2350.0, 0.8, 0.048), (1980.0, 0.75, 0.09), (2780.0, 0.55, 0.13))
    shards = mix(*(at(icicle(pitch, level), when) for pitch, level, when in falls))
    chips = 0.9 * grains(0.3, 30, lambda: flake(1500.0, 4800.0), 1.7)
    return finish(crush(mix(plate, 0.8 * lumps, 0.8 * shards, at(chips, 0.01)), 1.2))


@recipe
def freeze():
    """Ele volta da água congelado: a geada corre e se fecha num estalo em 6 ticks, os do desenho, e o
    bloco tine. Fica acima do ganido do ferimento, que toca junto."""
    seconds = 0.1
    frost = 1.6 * grains(seconds, 40, lambda: flake(1300.0, 4800.0), 0.55)
    air = 0.5 * band(noise(seconds), ramp(1500.0, 4200.0, seconds), 2.0)
    pitches = (1480.0, 1730.0, 1610.0, 2050.0, 2380.0, 2260.0, 2840.0)
    needles = mix(*(at(icicle(pitch, 0.2 + 0.04 * i), 0.014 * i) for i, pitch in enumerate(pitches)))
    grow = mix(mix(frost, air) * ramp(0.3, 1.0, seconds, "lin"), needles)
    crunch = 2.0 * low(high(noise(0.07), 600.0), 4200.0) * decay(0.07, 0.01)
    again = 1.2 * low(high(noise(0.05), 700.0), 3000.0) * decay(0.05, 0.008)
    lock = mix(crunch, at(again, 0.016), 0.6 * weight(170.0, 1300.0, 0.08, 0.012))
    block = 0.25 * struck((2480.0, 3170.0, 3710.0, 4390.0), 0.36, 0.045, 0.3, 0.4)
    settle = 0.4 * grains(0.3, 12, lambda: flake(1700.0, 4600.0), 1.5)
    return finish(low(mix(grow, at(mix(lock, block, at(settle, 0.03)), seconds)), 8000.0))


@recipe
def thaw():
    """O gelo que o prendia estoura, e os cacos se espalham e tinem no chão. É leve, sem o peso das
    cascas dos chefes, porque aqui ele se solta."""
    blow = mix(1.3 * high(noise(0.05), 700.0) * decay(0.05, 0.008), 0.5 * weight(150.0, 1300.0, 0.1, 0.016))
    pop = mix(blow, at(0.7 * high(noise(0.04), 1100.0) * decay(0.04, 0.006), 0.018))
    fly = grains(0.22, 24, lambda: flake(1500.0, 4600.0), 1.8)
    falls = (
        (1560.0, 0.8, 0.02),
        (2080.0, 0.7, 0.055),
        (1310.0, 0.75, 0.1),
        (1840.0, 0.55, 0.155),
        (2350.0, 0.4, 0.2),
        (1480.0, 0.4, 0.265),
        (1980.0, 0.25, 0.33),
        (1690.0, 0.15, 0.41),
    )
    shards = mix(*(at(icicle(pitch, level), when) for pitch, level, when in falls))
    return finish(low(crush(mix(1.3 * pop, fly, 0.8 * shards), 1.6), 7000.0))


# Mecanismos ---------------------------------------------------------------------


@recipe
def fence_down():
    """Estacas que descem: o ferro corre na soleira, cada vez mais grave, e some no chão, uma
    atrás da outra."""
    run = mix(*(band(noise(0.2), ramp(f, f * 0.55, 0.2), 6.0) for f in (1300.0, 2100.0, 3300.0)))
    slide = 0.42 * mix(run, 0.3 * scrape(0.2, 1500.0, 700.0, 0.8, 55.0)) * attack_decay(0.2, 0.05, 0.05)

    def post(frequency):
        return mix(
            0.4 * clang(frequency, 0.24, 0.026),
            0.5 * iron(frequency / 5.0, 0.2, 0.03),
            weight(80.0, 800.0, 0.14, 0.024),
        )

    sinks = ((1240.0, 0.105, 0.75), (1090.0, 0.145, 0.8), (930.0, 0.19, 0.95))
    return finish(mix(slide, *(at(level * post(frequency), time) for frequency, time, level in sinks)))


@recipe
def fence_up():
    """Estacas que sobem: o ferro corre na pedra, cada vez mais forte, e cada uma trava com um
    tranco quando para de subir (10 ticks)."""
    run = mix(*(band(noise(0.21), frequency, 7.0) for frequency in (560.0, 980.0, 1640.0, 2500.0)))
    slide = 0.42 * mix(run, 0.35 * scrape(0.21, 800.0, 1500.0, 0.8, 55.0)) * hump(0.21, 0.8)
    stops = ((220.0, 0.165, 1.0), (247.0, 0.2, 0.72), (277.0, 0.235, 0.52), (311.0, 0.27, 0.32))

    def post(frequency):
        return mix(
            iron(frequency, 0.26, 0.036), 0.7 * weight(92.0, 900.0, 0.09, 0.016), 0.25 * click(0.004, 2500.0)
        )

    return finish(mix(slide, *(at(level * post(frequency), time) for frequency, time, level in stops)))


@recipe
def fence_knock():
    """A ponta de duas estacas salta do buraco e cai de volta nele: a grade avisa que vai subir, ou quer
    subir com alguém na passagem."""

    def tip(frequency, level):
        knock = mix(
            0.75 * iron(frequency, 0.09, 0.013),
            0.6 * weight(112.0, 900.0, 0.06, 0.011),
            0.2 * click(0.003, 2600.0),
        )
        return level * low(knock, 6500.0)

    rise = mix(at(tip(294.0, 0.5), 0.014), at(tip(330.0, 0.5), 0.03))
    drop = mix(at(tip(220.0, 1.0), 0.112), at(tip(247.0, 0.7), 0.134))
    return finish(mix(rise, drop))


# Modos da casca de um guizo, aos pares, porque a fenda separa cada um em dois: a relação com o
# primeiro e a força.
SHELL = (
    (1.0, 1.0),
    (1.045, 0.8),
    (1.47, 0.75),
    (1.56, 0.5),
    (2.03, 0.8),
    (2.17, 0.55),
    (2.71, 0.5),
    (2.93, 0.4),
    (3.55, 0.3),
    (4.2, 0.22),
    (4.9, 0.15),
)
# Os balanços do guizo: o instante, a força e quantas vezes a bolinha toca a casca antes de parar.
# São os do desenho, nos ticks 0, 6, 13, 21 e 30.
SWINGS = ((0.0, 1.0, 3), (0.1, 0.66, 3), (0.217, 0.44, 2), (0.35, 0.25, 2), (0.5, 0.12, 1))


def chime(frequency):
    """Um toque da bolinha na casca. Ela nunca pega o mesmo ponto, e a mistura dos modos muda."""
    touch = 0.24 * band(noise(0.005), 4200.0, 0.7) * decay(0.005, 0.001)
    for ratio, level in SHELL:
        mode = struck((frequency * ratio,), 0.4, 0.058 * ratio**-0.55, 0.0, 0.0)
        touch = mix(touch, level / ratio * _rng.uniform(0.35, 1.0) * mode)
    return touch


def jingle(frequency, swings):
    """Guizo grande batido: a pancada no metal e a bolinha que corre lá dentro, quicando cada vez
    mais depressa, a cada balanço mais fraca."""
    touches = []
    for time, level, bounces in swings:
        step = 0.034 * _rng.uniform(0.9, 1.1)
        for bounce in range(bounces):
            touches.append(at(level * 0.66**bounce * _rng.uniform(0.85, 1.0) * chime(frequency), time))
            time += step
            step *= 0.74 * _rng.uniform(0.95, 1.05)
    knock = mix(0.7 * weight(190.0, 1300.0, 0.06, 0.01), 0.35 * click(0.004, 2600.0))
    return low(mix(0.55 * knock, 0.3 * mix(*touches)), 5400.0)


@recipe
def jingle_orange():
    """Guizo que passa a laranja: a nota de cima."""
    return finish(jingle(1318.51, SWINGS))


@recipe
def jingle_blue():
    """Guizo que passa a azul: o mesmo toque, uma quarta abaixo."""
    return finish(jingle(987.77, SWINGS))


@recipe
def jingle_spent():
    """Guizo de uma vez só, que abre a porta e se apaga: o metal se cala enquanto ele fica cinza, e
    nos dois últimos balanços a bolinha já bate surda."""
    ring = jingle(1174.66, SWINGS[:3])
    shut = np.clip((times(len(ring) / SR) - 0.2) / 0.14, 0.0, 1.0)
    ring = low(ring, 5400.0 * (700.0 / 5400.0) ** shut) * (1.0 - 0.8 * shut)
    dull = mix(
        0.5 * struck((587.33, 863.4, 1192.3), 0.09, 0.012, 0.8, 0.6),
        0.5 * weight(200.0, 900.0, 0.07, 0.012),
    )
    return finish(mix(ring[: samples(0.5)], at(0.32 * dull, 0.35), at(0.18 * dull, 0.5)))


@recipe
def pinwheel_turn():
    """Cata-vento no sopro: as pás de papel batem na vareta, cada vez mais depressa, pelo
    segundo que ele leva para travar (SPIN_TIME em mechanics/pinwheel.gd)."""
    seconds = 1.02
    turns = np.cumsum(ramp(7.0, 24.0, seconds)) / SR
    beats = (np.diff(np.floor(turns), prepend=0.0) > 0).nonzero()[0] / SR
    flaps = []
    for i, time in enumerate(beats):
        paper = 0.9 * band(noise(0.016), 1500.0 + 320.0 * (i % 2), 1.4) * decay(0.016, 0.004)
        flaps.append(at((0.55 + 0.45 * time) * mix(paper, 0.32 * wood(720.0, 0.03, 0.005)), time))
    sway = 0.3 + 0.7 * (0.5 + 0.5 * np.sin(2.0 * np.pi * turns))
    sails = 0.4 * band(noise(seconds), 700.0, 1.0) * sway * hump(seconds, 0.8)
    return finish(mix(sails, *flaps))


@recipe
def pinwheel_lock():
    """Cata-vento que pega embalo e não para mais: o estalo da vareta, duas notas de caixinha
    de música e o pano das pás que segue batendo."""
    catch = mix(wood(440.0, 0.1, 0.02), 0.5 * click(0.003, 3500.0))
    notes = mix(0.7 * ping(880.0, 0.4, 0.09), at(0.9 * ping(1318.5, 0.5, 0.12), 0.08))
    seconds = 1.1
    pace = ramp(13.0, 8.0, seconds) * np.clip(1.0 + 7.0 * low(noise(seconds), 5.0), 0.75, 1.3)
    turn = 0.5 + 0.5 * np.sin(2.0 * np.pi * np.cumsum(pace) / SR)
    sails = low(band(noise(seconds), 380.0 + 330.0 * turn, 0.9), 1500.0) * (0.45 + 0.55 * turn)
    music = echo(mix(catch, at(notes, 0.03)), 0.1, 0.35, 0.25, 3)
    return finish(mix(music, 0.75 * sails * hump(seconds, 0.12) ** 1.5))


@recipe
def torch_lit():
    """Braseiro que pega fogo: o ar puxado, a labareda que abre e o fogo que se assenta."""
    burn = 0.22 * flame(1.2, 0.25, 0.4, 0.13, 1.7)
    return finish(mix(flame(0.9, 0.17, 0.12, 0.07), at(burn, 0.12)))


@recipe
def torch_out():
    """Braseiro que apaga sozinho: um sopro mole e a fumaça que sobe."""
    sigh = 1.6 * low(high(noise(0.8), 120.0), ramp(1500.0, 420.0, 0.8)) * attack_decay(0.8, 0.12, 0.1)
    steam = 0.22 * low(high(noise(1.0), 2200.0), 6000.0) * attack_decay(1.0, 0.2, 0.17)
    return finish(mix(sigh, at(steam, 0.05)))


def tock(pitch):
    """Tique seco de um relógio de parede."""
    case = 0.7 * struck([pitch * ratio for ratio in (1.0, 1.74, 2.79, 4.19)], 0.06, 0.007, 0.4, 0.2)
    return finish(mix(case, 0.7 * click(0.003, 2800.0), 0.5 * weight(210.0, 1200.0, 0.03, 0.006)))


@recipe
def plate_read():
    """Placa de mensagem pisada: a laje cede três pixels e o ouro dela acende. Quase só um toque,
    porque há várias no caminho."""
    slab = mix(weight(104.0, 700.0, 0.09, 0.014), 0.35 * burst(0.02, 1800.0, 0.004))
    glow = bell(1174.66, 0.35, 0.09, ((1.0, 1.0), (2.0, 0.3), (3.0, 0.1)))
    return finish(mix(slab, at(0.2 * glow * np.clip(times(0.35) / 0.02, 0.0, 1.0), 0.05)))


@recipe
def plate_tick():
    """Marca do mostrador da placa que se apaga."""
    return tock(620.0)


@recipe
def plate_last():
    """As três últimas marcas: a pedra bate dos dois lados, e a grade já vai fechar."""

    def side(pitch, level):
        stone = 1.6 * low(high(noise(0.04), 250.0), 1900.0) * decay(0.04, 0.006)
        return level * mix(0.8 * tock(pitch), stone, 0.6 * weight(150.0, 900.0, 0.04, 0.008))

    return finish(mix(side(840.0, 1.0), at(side(690.0, 0.85), 0.085)))


@recipe
def fan_gust():
    """Ventilador que sopra sem parar: uma lufada que emenda na seguinte."""
    air = band(high(noise(2.0), 120.0), 420.0 + 130.0 * hump(2.0, 0.5), 0.9)
    return finish(low(air, 1300.0) * hump(2.0, 0.5))


@recipe
def void_pull():
    """Buraco negro que puxa sem parar: o ar que roda no funil, uma volta por segundo, e uma pilha
    de quintas que desce sem nunca chegar ao fundo, porque a voz de cima toma o lugar da que some
    embaixo. Emenda na seguinte, que começa um segundo depois."""
    t = times(2.0)
    air = band(noise(2.0), 400.0 + 190.0 * np.sin(2.0 * np.pi * t), 1.5)
    fifths = np.zeros(len(t))
    for step in range(-3, 6):
        pitch = 165.0 * 1.5 ** (step - t)
        fifths += np.exp(-((np.log2(pitch / 300.0) / 0.9) ** 2)) * tone(pitch, 2.0)
    return finish((air + 0.13 * fifths) * hump(2.0, 0.5))


@recipe
def solved():
    """Charada resolvida: seis notas que sobem e fecham o acorde. Começa depois de um respiro,
    para o som do que se moveu aparecer antes."""
    notes = ((440.0, 0.0), (587.33, 0.085), (739.99, 0.17), (659.25, 0.27), (880.0, 0.36), (1174.66, 0.47))
    voice = ((1.0, 1.0), (2.0, 0.35), (3.0, 0.14), (4.0, 0.06))
    melody = mix(*(at(0.8 * bell(f, 0.55, 0.16, voice), time) for f, time in notes))
    chord = mix(*(at(0.3 * bell(f, 0.8, 0.26, voice), 0.47) for f in (587.33, 739.99)))
    return finish(at(echo(mix(melody, chord), 0.12, 0.4, 0.3, 3), 0.22))


@recipe
def room_clear():
    """Sala sem inimigos: a fanfarrinha de duas cornetas com surdina, sol, dó, ré, si e sol, que
    chama e fecha em menos de um segundo. A segunda corneta acompanha em quartas, como as trompas de
    caça. Começa depois de um respiro, para o estouro do último inimigo aparecer antes. A vinheta das
    portas e as dos baús são sinos que sobem, em ré e em dó. Esta é de metal, desce primeiro e fica
    mais grave que elas, porque toca em quase toda sala e o prêmio é menor."""

    def cornet(frequency, seconds, force):
        """A surdina reforça os harmônicos perto de 1300 e de 2500 Hz, que passam por cima da música
        e saem até na caixa do celular. Quanto mais forte o sopro, mais brilho."""
        t = times(seconds)
        breath = force * np.clip(t / 0.014, 0.0, 1.0) * np.clip(4.5 * (1.0 - t / seconds), 0.0, 1.0)
        breath *= (0.8 + 0.2 * 0.5 ** (t / 0.035)) * (1.0 - 0.5 * t)
        sway = 8.0 * np.clip((t - 0.12) / 0.15, 0.0, 1.0) * np.sin(2.0 * np.pi * 5.8 * t)
        pitch = frequency * 2.0 ** ((sway - 80.0 * 0.5 ** (t / 0.008)) / 1200.0)
        out = np.zeros(len(t))
        for k in range(1, int(9000.0 / frequency) + 1):
            high_note = k * frequency
            mute = 1.0 + 2.0 * np.exp(-(((high_note - 1300.0) / 420.0) ** 2))
            mute += 1.4 * np.exp(-(((high_note - 2500.0) / 600.0) ** 2))
            level = mute / (1.0 + (high_note / 2200.0) ** 3)
            out += level * breath ** (0.65 + 0.35 * k) * tone(k * pitch, seconds)
        tongue = 0.18 * force * band(noise(0.012), 2200.0, 0.8) * decay(0.012, 0.003)
        return mix(out, tongue)

    call = (
        ((783.99, 587.33), 0.0, 0.156, 1.0),
        ((523.25, 392.0), 0.17, 0.156, 0.84),
        ((587.33, 440.0), 0.34, 0.078, 0.88),
        ((493.88, 392.0), 0.425, 0.078, 0.9),
        ((783.99, 587.33, 493.88), 0.51, 0.4, 1.08),
    )
    parts = []
    for notes, start, seconds, force in call:
        for frequency, level in zip(notes, (1.0, 0.6, 0.5)):
            parts.append(at(level * cornet(frequency, seconds, force), start))
    return finish(at(echo(mix(*parts), 0.09, 0.36, 0.22, 3), 0.14))


@recipe
def ambush():
    """Leva de inimigos na arena: três pancadas de tambor de guerra, a última com o ferro das armas."""

    def drum(frequency, level):
        skin = 0.8 * struck([frequency * ratio for ratio in (1.0, 1.59, 2.14, 2.65, 3.5)], 0.6, 0.1, 0.5, 0.2)
        return level * mix(
            skin, 1.1 * burst(0.06, 1500.0, 0.012), 0.9 * weight(frequency * 0.7, 700.0, 0.25, 0.04)
        )

    weapons = mix(0.5 * iron(147.0, 0.7, 0.1), at(0.35 * iron(196.0, 0.6, 0.08), 0.05))
    parts = mix(drum(98.0, 0.7), at(drum(98.0, 0.85), 0.15), at(drum(73.42, 1.2), 0.3), at(weapons, 0.3))
    return finish(echo(parts, 0.12, 0.35, 0.25, 3))


# Inimigos e chefes, o que é do corpo e do lugar -----------------------------------


@recipe
def rock_fall():
    """Pedra que cai do teto: ele estala, a poeira escorre, e o ar da pedra chega cada vez mais perto.
    Acaba na batida (TICKS em enemies/boulder.gd)."""
    seconds = 0.8
    snap = mix(
        1.2 * band(noise(0.03), 1700.0, 0.7) * decay(0.03, 0.005), 0.6 * weight(120.0, 900.0, 0.1, 0.016)
    )
    crack = mix(snap, 0.6 * stones(0.2, 5, 500.0, 2200.0, 1.2))

    def dust():
        return (
            band(noise(0.02), _rng.uniform(900.0, 3200.0), 1.0) * decay(0.02, 0.005) * _rng.uniform(0.2, 0.8)
        )

    near = 0.08 + 0.92 * ramp(0.0, 1.0, seconds, "lin") ** 1.8
    air = band(high(noise(seconds), 120.0), ramp(980.0, 330.0, seconds), 1.4) * near
    trickle = grains(0.9 * seconds, 22, dust, 1.1)
    return finish(mix(0.8 * crack, 0.7 * trickle, 2.2 * air * tail(samples(seconds))))


@recipe
def rock_crash():
    """Pedra do teto que se parte no chão."""
    hit = crush(mix(weight(58.0, 900.0, 0.4, 0.055), burst(0.08, 3600.0, 0.012)), 1.8)
    return finish(mix(hit, at(1.1 * stones(0.5, 13, 260.0, 1500.0), 0.05), 0.3 * rubble(0.6, 20, 0.12)))


@recipe
def blade_fall():
    """Lâmina que cai do teto: ela escapa de onde estava presa, corta o ar cada vez mais perto, e o aço
    treme. Acaba na batida (BLADE_TICKS em enemies/iron_king.gd)."""
    seconds = 0.9
    slip = 0.9 * band(noise(0.13), ramp(3400.0, 2300.0, 0.13), 2.2) * hump(0.13, 0.25)
    slip = mix(slip, 0.35 * struck([1730.0, 2890.0, 4210.0], 0.16, 0.03, 0.3, 0.2))
    air = band(high(noise(seconds), 400.0), ramp(2600.0, 900.0, seconds), 3.0)
    notes = ((1398.0, 0.12), (2321.0, 0.09), (3710.0, 0.06))
    steel = mix(*(level * tone(note, seconds) for note, level in notes))
    steel *= 0.6 + 0.4 * tone(ramp(14.0, 27.0, seconds), seconds)
    near = 0.12 + 0.88 * ramp(0.0, 1.0, seconds, "lin") ** 1.8
    return finish(mix(0.55 * slip, mix(2.6 * air, steel) * near * tail(samples(seconds))))


@recipe
def blade_stick():
    """Lâmina que se finca no chão e fica vibrando."""
    bite = mix(
        1.3 * burst(0.05, 2600.0, 0.009), 1.2 * weight(92.0, 1000.0, 0.14, 0.024), 0.5 * click(0.004, 3000.0)
    )
    shiver = 0.35 + 0.65 * (0.5 + 0.5 * tone(ramp(31.0, 22.0, 0.6), 0.6))
    ring = iron(466.0, 0.6, 0.1) * shiver
    return finish(mix(bite, at(0.9 * ring, 0.006)))


@recipe
def wall_slam():
    """Corpo grande que bate na parede: o baque e o reboco caindo."""
    body = crush(mix(1.2 * weight(46.0, 700.0, 0.5, 0.07), 1.2 * burst(0.06, 3000.0, 0.01)), 1.8)
    return finish(mix(body, at(stones(0.55, 12, 300.0, 1700.0, 1.3), 0.09), 0.35 * rubble(0.6, 20, 0.12)))


def tooth(pitch, seconds, half_life):
    """Um dente de ferro que entra no lugar."""
    return mix(
        0.7 * iron(pitch, seconds, half_life),
        0.55 * click(0.004, 2200.0),
        0.6 * weight(120.0, 1000.0, 0.08, 0.013),
    )


@recipe
def disc_lock():
    """O frisbee entra no encaixe da parede e trava: a borracha segura o disco, um dente pega e, no
    tick 6, o ferrolho grande fecha. O disco ainda gira e perde a rotação em 0,7 s, junto com a música
    da luta (Music.BRAKE_TIME): dó e sol, do tom dela, que descem até sumir. É o que faz a parada se
    ouvir nos trechos dela que são só bateria."""
    rubber = mix(burst(0.06, 900.0, 0.012), 0.6 * disc(560.0), 0.7 * weight(92.0, 800.0, 0.14, 0.024))
    bolt = mix(tooth(290.0, 0.26, 0.03), 0.55 * clang(300.0, 0.32, 0.034), 0.6 * wood(118.0, 0.2, 0.032))
    speed = ramp(1.0, 0.04, 0.7, "linear")
    notes = ((261.63, 0.5), (392.0, 0.45), (523.25, 0.4), (784.0, 0.2))
    spin = low(
        mix(*(level * tone(pitch * speed, 0.7, "saw") for pitch, level in notes)), 2600.0 * speed + 250.0
    )
    spin *= 1.0 - np.linspace(0.0, 1.0, len(spin)) ** 3
    return finish(
        mix(0.8 * rubber, at(0.6 * tooth(410.0, 0.12, 0.014), 0.045), at(1.1 * bolt, 0.105), 0.38 * spin)
    )


@recipe
def disc_loose():
    """O frisbee treme no encaixe por 40 ticks, cada vez mais depressa e mais forte, até se soltar."""

    def rattle():
        shell = struck(
            [pitch * _rng.uniform(0.95, 1.05) for pitch in (780.0, 1264.0, 2004.0)], 0.05, 0.006, 0.5, 0.25
        )
        slot = mix(0.5 * iron(330.0 * _rng.uniform(0.95, 1.05), 0.05, 0.007), 0.35 * click(0.003, 2200.0))
        return mix(0.35 * shell, slot, 0.3 * weight(130.0, 900.0, 0.03, 0.006))

    shakes, time, gap = [], 0.0, 0.082
    while time < 0.655:
        shakes.append(at(rattle() * (0.35 + time) * _rng.uniform(0.75, 1.0), time))
        time += gap * _rng.uniform(0.88, 1.12)
        gap = max(0.032, 0.91 * gap)
    return finish(mix(*shakes))


@recipe
def disc_free():
    """O encaixe solta o frisbee: o ferrolho recua, o disco pula para fora, e a tampa corre e fecha."""
    bolt = 0.8 * tooth(410.0, 0.12, 0.014)
    pop = mix(0.7 * disc(700.0), 0.8 * band(noise(0.12), ramp(700.0, 1400.0, 0.12), 1.2) * hump(0.12, 0.3))
    lid = 1.2 * low(scrape(0.14, 420.0, 300.0, 0.8, 26.0), 1500.0) * hump(0.14, 0.6)
    close = mix(0.9 * tooth(250.0, 0.24, 0.028), 0.5 * wood(112.0, 0.2, 0.03))
    return finish(mix(bolt, at(pop, 0.05), at(lid, 0.13), at(close, 0.27)))


def wing(seconds, deep, sweep, level, snap):
    """Asa de couro: o ar empurrado, fundo, a pele que treme, e o estalo dela no fim da batida."""
    push = curve(seconds, (0.0, 0.0), (0.28, 1.0), (0.45, 0.5), (1.0, 0.0))
    air = low(band(high(noise(seconds), 60.0), deep + sweep * hump(seconds), 0.7), 1200.0)
    skin = band(noise(seconds), 900.0, 0.8) * shudder(seconds, 44.0, 0.9)
    skin *= curve(seconds, (0.0, 0.0), (0.3, 1.0), (0.6, 0.3), (1.0, 0.0))
    pop = snap * band(noise(0.04), 1100.0, 0.8) * decay(0.04, 0.007)
    return level * mix(1.7 * air * push, 0.45 * skin, at(pop, 0.24 * seconds))


@recipe
def wing_beat():
    """Decolagem da gárgula: a asa se abre no salto e, quando desce, dá a batida mais funda e mais
    forte de todas."""
    opens = wing(0.3, 150.0, 260.0, 0.7, 0.35)
    beat = wing(0.4, 104.0, 280.0, 1.0, 0.55)
    return finish(mix(opens, at(beat, 0.19)))


@recipe
def wing_flap():
    """Gárgula no ar: uma batida de asa. Ela soa de novo a cada volta do desenho (WING_TICKS em
    enemies/gargoyle.gd), em três tomadas que se revezam (TAKES em audio/sfx.gd)."""
    return finish(wing(0.3, 130.0, 260.0, 1.0, 0.35), 0.81)


@recipe
def wing_flap_2():
    return finish(wing(0.3, 118.0, 235.0, 1.0, 0.3), 0.69)


@recipe
def wing_flap_3():
    return finish(wing(0.32, 142.0, 285.0, 0.9, 0.42))


@recipe
def perch_land():
    """Pouso na plataforma: o corpo de pedra e as garras."""
    body = mix(1.2 * weight(66.0, 900.0, 0.24, 0.034), burst(0.05, 2400.0, 0.009))
    claws = 0.8 * scrape(0.16, 1500.0, 900.0, 1.4, 55.0) * attack_decay(0.16, 0.01, 0.035)
    return finish(
        echo(mix(body, at(claws, 0.02), at(0.9 * stones(0.32, 6, 400.0, 1500.0), 0.05)), 0.1, 0.3, 0.14, 2)
    )


@recipe
def burrow():
    """Toupeira que some no chão: a broca segue no mesmo giro, e é a terra que vai abafando ela, com
    a que ela joga para cima."""
    seconds = 0.9
    left = ramp(1.0, 0.0, seconds, "lin")
    turns = 104.0 * (1.0 + 0.03 * tone(9.0, seconds))
    spin = drill_motor(turns, 320.0 + 3600.0 * left**1.6)
    spin *= curve(seconds, (0.0, 0.5), (0.08, 1.0), (0.6, 0.8), (1.0, 0.0))
    scoops = (scrape(0.13, 1300.0 - 200.0 * i, 650.0 - 80.0 * i, 0.9, 55.0) for i in range(5))
    dirt = mix(*(at(scoop * hump(0.13, 0.35), 0.15 * i) for i, scoop in enumerate(scoops)))
    clods = 0.9 * stones(seconds, 18, 260.0, 1300.0, 1.2)
    ground = 1.3 * low(high(noise(seconds), 55.0), 200.0) * hump(seconds, 0.35)
    return finish(mix(0.75 * spin, 0.6 * dirt, clods, ground))


@recipe
def tunnel():
    """Toupeira que corre debaixo do chão: a broca abafada, e a terra que rola por cima do monte. Soa
    de novo enquanto ela corre (TUNNEL_TICKS em enemies/drill_mole.gd), uma volta por cima da outra."""
    seconds = 0.8
    spin = drill_motor(104.0 * (1.0 + 0.03 * tone(7.0, seconds)), 520.0)
    ground = 1.7 * low(high(noise(seconds), 55.0), 230.0) * (0.75 + 0.25 * tone(13.0, seconds))
    clods = 0.9 * stones(seconds, 14, 260.0, 1200.0)
    swell = np.sin(np.pi * np.linspace(0.0, 1.0, samples(seconds))) ** 2
    return finish(mix(1.1 * spin, ground, clods) * swell)


def drill(pitch_from, pitch_to, seconds):
    """Broca girando: um motor de dentes tortos."""
    pitch = ramp(pitch_from, pitch_to, seconds)
    motor = tone(pitch, seconds, "saw") + 0.7 * tone(pitch * 1.52, seconds, "square")
    teeth = 0.6 + 0.4 * tone(pitch / 4.0, seconds, "square")
    return band(motor, pitch * 5.0, 0.7) * teeth


def drill_motor(turns, bright):
    """Broca ligada: o ronco do motor, um fio de engrenagem e o dente que morde a pedra. turns são
    as voltas por segundo e bright, o corte do som, os dois em cada amostra."""
    seconds = len(turns) / SR
    hum = tone(turns, seconds, "saw") + 0.5 * tone(2.0 * turns, seconds, "square")
    gear = 0.1 * tone(7.03 * turns, seconds) + 0.07 * tone(11.1 * turns, seconds)
    bite = band(noise(seconds), 1700.0, 0.7) * np.exp(-4.0 * ((np.cumsum(turns / 2.0) / SR) % 1.0))
    return low(mix(0.45 * high(hum, 160.0), gear, 1.9 * bite), bright)


@recipe
def drill_warn():
    """A broca vem subindo debaixo do chão: gira cada vez mais depressa e mais perto."""
    seconds = 0.95
    near = ramp(0.0, 1.0, seconds, "lin")
    bit = low(teeth(ramp(17.0, 72.0, seconds)), 500.0 + 3000.0 * near)
    clods = 0.8 * stones(seconds, 16, 280.0, 1300.0, 0.6)
    ground = 1.6 * low(high(noise(seconds), 60.0), ramp(150.0, 380.0, seconds))
    return finish(mix(bit, clods, ground) * (0.18 + 0.82 * near**1.4) * tail(samples(seconds)))


@recipe
def drill_burst():
    """A toupeira rompe o chão com a broca."""
    boom = crush(
        mix(
            weight(56.0, 900.0, 0.6, 0.08), 0.8 * low(noise(0.8), ramp(3600.0, 260.0, 0.8)) * decay(0.8, 0.08)
        ),
        2.0,
    )
    whine = 0.6 * low(drill(330.0, 90.0, 0.6), 3200.0) * attack_decay(0.6, 0.01, 0.16)
    return finish(mix(boom, whine, at(0.9 * stones(0.6, 14, 280.0, 1600.0), 0.05)))


@recipe
def yank():
    """Guia que arranca a toupeira da parede: a correia estica e range, a pedra estala e ela voa."""
    stretch = creak(0.17, 70.0, 190.0, (420.0, 760.0, 1300.0)) * hump(0.17, 0.85)
    pop = crush(mix(weight(84.0, 1300.0, 0.16, 0.028), burst(0.05, 4200.0, 0.009)), 1.6)
    away = 1.2 * low(noise(0.3), ramp(700.0, 2200.0, 0.3)) * hump(0.3, 0.35)
    return finish(
        mix(0.9 * stretch, at(pop, 0.16), at(0.5 * stones(0.3, 7, 400.0, 1700.0), 0.18), at(0.6 * away, 0.18))
    )


@recipe
def ring_relight():
    """Anel do espantalho que volta a pegar fogo: uma chama acende a outra em volta dele, cada
    vez mais depressa, pelos 40 ticks que ele leva para queimar (RELIGHT_TICKS em
    enemies/scarecrow.gd), a volta fecha, e o anel fica estalando."""

    def catch(level, bright):
        puff = flame(0.24, 0.022, 0.02, 0.045, bright)
        sparks = 0.35 * crackle(0.16, 5, 1200.0, 3600.0, 1.2)
        return level * mix(puff, 0.4 * weight(120.0, 420.0, 0.1, 0.02), sparks)

    catches = (
        (0.0, 0.35),
        (0.14, 0.42),
        (0.26, 0.5),
        (0.36, 0.58),
        (0.445, 0.68),
        (0.52, 0.78),
        (0.585, 0.9),
    )
    around = mix(*(at(catch(level, 0.95 + 0.09 * i), time) for i, (time, level) in enumerate(catches)))
    close = mix(1.1 * flame(1.0, 0.05, 0.12, 0.2, 1.35), 0.45 * weight(88.0, 420.0, 0.25, 0.05))
    pops = 1.1 * crackle(1.0, 30, 1000.0, 3600.0, 0.9) * ramp(1.0, 0.35, 1.0)
    sway = np.clip(1.0 + 5.0 * low(noise(1.0), 11.0), 0.5, 1.5)
    bed = 0.5 * low(high(noise(1.0), 90.0), 620.0) * hump(1.0, 0.15) * sway
    return finish(mix(around, at(mix(close, pops, bed), 0.64)))


# Itens de lançar -----------------------------------------------------------------


@recipe
def boomerang_throw():
    """Frisbee que sai da pata: o ar batido pelo giro."""
    seconds = 0.6
    turn = tone(ramp(11.0, 9.0, seconds), seconds)
    air = band(band(noise(seconds), 760.0 * (1.0 + 0.32 * turn), 2.4), 760.0 * (1.0 + 0.32 * turn), 1.2)
    return finish(air * (0.25 + 0.75 * (0.5 + 0.5 * turn) ** 1.3) * attack_decay(seconds, 0.05, 0.16))


@recipe
def boomerang_catch():
    """O disco de volta: a palma fecha na borda e cala o plástico."""
    palm = mix(1.2 * burst(0.07, 1300.0, 0.012), weight(130.0, 850.0, 0.09, 0.016))
    rim = 0.8 * struck((520.0, 894.4, 1357.2, 1924.0), 0.08, 0.01, 0.8, 0.45)
    edge = band(noise(0.014), 1900.0, 0.7) * decay(0.014, 0.003)
    return finish(mix(palm, at(0.7 * mix(rim, edge), 0.012)))


def disc(frequency):
    """O plástico grosso do frisbee, batido."""
    shell = 0.8 * struck((frequency, frequency * 1.62, frequency * 2.57), 0.08, 0.011, 0.5, 0.2)
    return mix(shell, 0.9 * burst(0.02, 3000.0, 0.004))


@recipe
def boomerang_bounce():
    """O disco bate em coisa dura e quica: plástico grosso, seco."""

    def tap(frequency):
        return mix(disc(frequency), 0.5 * weight(140.0, 1000.0, 0.05, 0.01))

    return finish(mix(tap(830.0), at(0.55 * tap(990.0), 0.07), at(0.3 * tap(930.0), 0.115)))


def ratchet(rate_from, rate_to, seconds):
    """Carretel da guia: um dente por vez, de rate_from a rate_to por segundo, nenhum igual ao outro."""
    out = np.zeros(samples(seconds))
    time = 0.0
    while time < seconds - 0.03:
        pitch = 1420.0 * _rng.uniform(0.92, 1.08)
        tooth = mix(
            0.7 * struck((pitch, pitch * 1.78, pitch * 2.9), 0.025, 0.0035, 0.3, 0.1),
            0.5 * click(0.002, 2500.0),
        )
        start = samples(time)
        out[start : start + len(tooth)] += _rng.uniform(0.6, 1.0) * tooth
        time += 1.0 / (rate_from * (rate_to / rate_from) ** (time / seconds) * _rng.uniform(0.9, 1.1))
    return out


@recipe
def leash_throw():
    """Guia que se desenrola, cada vez mais depressa."""
    strap = band(noise(0.38), ramp(520.0, 1150.0, 0.38), 1.3) * attack_decay(0.38, 0.09, 0.09)
    return finish(mix(ratchet(20.0, 34.0, 0.36), 0.7 * strap))


@recipe
def leash_snap():
    """O mosquetão da guia prende: a mola abre e fecha."""

    def clip(frequency):
        return mix(
            0.9 * iron(frequency, 0.05, 0.007),
            0.8 * click(0.004, 2200.0),
            0.5 * weight(190.0, 1500.0, 0.03, 0.006),
        )

    return finish(mix(0.6 * clip(620.0), at(clip(510.0), 0.045)))


@recipe
def leash_reel():
    """Guia que se recolhe e puxa o Giorgino."""
    strap = band(noise(0.46), ramp(1100.0, 480.0, 0.46), 1.3) * attack_decay(0.46, 0.06, 0.12)
    stop = mix(
        0.9 * iron(520.0, 0.07, 0.01), 0.6 * click(0.004, 2200.0), 0.6 * weight(150.0, 1300.0, 0.05, 0.01)
    )
    return finish(mix(ratchet(36.0, 19.0, 0.42), 0.7 * strap, at(stop, 0.43)))


# Blocos ---------------------------------------------------------------------------


@recipe
def block_drop():
    """Bloco pesado que assenta na casa."""
    drop = crush(mix(weight(54.0, 700.0, 0.34, 0.045), 1.1 * burst(0.05, 2600.0, 0.008)), 1.7)
    return finish(mix(drop, at(0.45 * stones(0.25, 5, 350.0, 1500.0), 0.04)))


@recipe
def switch_lock():
    """Botão do chão travado pelo bloco: afunda até o fim e o ferrolho entra."""
    press = mix(weight(78.0, 900.0, 0.14, 0.022), 0.8 * burst(0.04, 2600.0, 0.007))
    latch = mix(
        0.9 * iron(330.0, 0.14, 0.02), 0.7 * click(0.004, 2500.0), 0.5 * weight(110.0, 1000.0, 0.06, 0.012)
    )
    return finish(mix(press, at(latch, 0.1)))


# Inimigos -----------------------------------------------------------------------


@recipe
def enemy_hit():
    return finish(mix(thud(320.0, 120.0, 0.14, 0.03), 0.6 * burst(0.06, 1800.0, 0.012), 0.3 * click()))


@recipe
def enemy_die():
    pop = thud(520.0, 90.0, 0.08, 0.025)
    poof = low(noise(0.4), ramp(4000.0, 200.0, 0.4)) * attack_decay(0.4, 0.01, 0.08)
    return finish(mix(pop, 0.8 * poof))


@recipe
def cat_yowl():
    """Minion: o miado curto e bravo do gato, que acaba numa bufada. Três tomadas que se revezam:
    esta, uma mais curta e uma mais longa e funda."""
    return finish(yowl(0.33, ((0.0, 430.0), (0.25, 660.0), (1.0, 350.0))), 0.683)


@recipe
def cat_yowl_2():
    return finish(yowl(0.3, ((0.0, 400.0), (0.3, 610.0), (1.0, 370.0))), 0.715)


@recipe
def cat_yowl_3():
    return finish(yowl(0.41, ((0.0, 320.0), (0.3, 460.0), (0.5, 520.0), (1.0, 310.0))))


@recipe
def wolf_growl():
    """Lobo: o rosnado fundo, que abre a boca, cai e acaba no bote. Três tomadas que se revezam, e a
    terceira é a mais funda."""
    return finish(snarl(0.66, ((0.0, 112.0), (0.25, 154.0), (0.6, 122.0), (1.0, 82.0)), 0.45))


@recipe
def wolf_growl_2():
    return finish(snarl(0.64, ((0.0, 104.0), (0.35, 164.0), (1.0, 88.0)), 0.42, 1.04), 0.782)


@recipe
def wolf_growl_3():
    return finish(snarl(0.66, ((0.0, 120.0), (0.3, 142.0), (1.0, 70.0)), 0.3, 0.93), 0.76)


@recipe
def ice_rattle():
    """Cubo de gelo: a pressão que cresce por dentro do bloco até ele estalar. Abafado e com poucas lascas:
    agudo e miúdo, lembrava talher num copo."""
    seconds = 0.6
    squeeze = ramp(0.5, 1.0, seconds, "lin")
    strain = creak(seconds, 11.0, 44.0, (480.0, 1040.0, 1950.0, 3000.0), 7.0) * squeeze
    ground = grains(seconds, 10, lambda: flake(1100.0, 2800.0), 0.6) * squeeze
    crack = 0.7 * high(noise(0.03), 1000.0) * decay(0.03, 0.005)
    chip = mix(crack, 0.4 * struck((1160.0, 1830.0, 2790.0), 0.09, 0.012, 0.5, 0.4))
    return finish(low(mix(strain * tail(samples(seconds)), 0.6 * ground, at(chip, 0.5)), 4200.0))


@recipe
def walrus_grunt():
    """Morsa: ela bufa pelo focinho e solta um mugido curto, que abre a boca e desaba. Com um tremor
    regular por cima, lembrava motor."""
    seconds = 0.56
    jaw = hump(seconds, 0.3)
    pitch = curve(seconds, (0.0, 136.0), (0.22, 205.0), (0.55, 168.0), (1.0, 92.0))
    mouth = ((320.0 + 300.0 * jaw, 1.0, 2.4), (820.0 + 260.0 * jaw, 0.75, 3.4), (1750.0, 0.3, 4.5))
    voice = low(throat(pitch, mouth, 0.45, 0.13, 0.5), 2300.0)
    voice *= curve(seconds, (0.0, 0.1), (0.15, 1.0), (0.55, 0.7), (1.0, 0.0))
    snort = 0.6 * band(noise(0.09), 900.0, 0.9) * hump(0.09, 0.4)
    return finish(mix(snort, at(voice, 0.06)))


@recipe
def monkey_cry():
    """Atirador: o macaco grita em dois ou três tempos, e a última voz é a mais alta. Três tomadas
    que se revezam, e a terceira começa pelo grito alto."""
    return finish(chatter((0.0, 300.0, 0.11, 0.7), (0.15, 420.0, 0.26, 1.0)), 0.83)


@recipe
def monkey_cry_2():
    return finish(chatter((0.0, 270.0, 0.1, 0.6), (0.13, 310.0, 0.1, 0.75), (0.26, 450.0, 0.22, 1.0)), 0.84)


@recipe
def monkey_cry_3():
    return finish(chatter((0.0, 430.0, 0.17, 1.0), (0.21, 350.0, 0.11, 0.8), (0.35, 300.0, 0.1, 0.6)))


@recipe
def bat_screech():
    """Morcego: três guinchos curtos e ásperos, e cada um despenca."""

    def squeak(top, level):
        seconds = 0.08
        pitch = curve(seconds, (0.0, 0.8 * top), (0.25, top), (1.0, 0.55 * top))
        voice = roar(pitch, seconds, ((3000.0, 1.0), (4800.0, 0.7)), 0.5, 0.4, 0.3, 2.0)
        return level * voice * hump(seconds, 0.25)

    return finish(mix(squeak(2500.0, 0.7), at(squeak(2950.0, 1.0), 0.1), at(squeak(2650.0, 0.85), 0.2)))


@recipe
def snake_hiss():
    """Cobra: o silvo longo, com o chocalho da cauda por baixo."""
    seconds = 0.62
    shake = np.exp(-6.0 * ((np.cumsum(ramp(26.0, 34.0, seconds)) / SR) % 1.0))
    seeds = band(noise(seconds), 3600.0, 1.4) * shake * hump(seconds, 0.5)
    hiss = hush(seconds, ((5200.0, 1.0, 1.4), (7600.0, 0.9, 1.2)), 0.09, 0.3, 0.07, 0.15)
    return finish(mix(hiss, 0.9 * seeds))


@recipe
def enemy_lunge():
    """Bote: o corpo corta o ar."""
    sweep = 300.0 + 560.0 * hump(0.3, 0.35)
    air = low(band(high(noise(0.3), 200.0), sweep, 1.5), 2000.0) * attack_decay(0.3, 0.07, 0.04)
    return finish(air)


@recipe
def grenade_throw():
    """Granada girando no ar."""
    seconds = 0.34
    turn = tone(ramp(13.0, 10.0, seconds), seconds)
    sway = 620.0 * (1.0 + 0.3 * turn)
    air = band(band(noise(seconds), sway, 2.0), sway, 1.1)
    return finish(air * (0.3 + 0.7 * (0.5 + 0.5 * turn)) * attack_decay(seconds, 0.05, 0.1))


@recipe
def grenade_burst():
    """Bola de gosma que estoura: o tapa molhado e os pingos."""

    def drop():
        pitch = _rng.uniform(260.0, 640.0)
        seconds = _rng.uniform(0.022, 0.05)
        glide = ramp(pitch, pitch * _rng.uniform(1.5, 2.3), seconds)
        return tone(glide, seconds) * hump(seconds, 0.6) * _rng.uniform(0.3, 1.0)

    slap = low(noise(0.16), ramp(4200.0, 420.0, 0.16)) * decay(0.16, 0.022)
    gurgle = 0.4 + 6.0 * np.abs(low(noise(0.26), 60.0))
    squelch = (
        band(noise(0.26), 520.0 + 900.0 * hump(0.26, 0.25), 2.4) * gurgle * attack_decay(0.26, 0.012, 0.05)
    )
    drops = 0.45 * grains(0.45, 11, drop, 1.3)
    return finish(mix(1.2 * slap, 0.8 * squelch, 0.6 * weight(95.0, 700.0, 0.12, 0.022), at(drops, 0.06)))


@recipe
def coconut_crack():
    """Coco que parte no chão: a casca estala, a fibra rasga, e as duas metades rolam."""

    def fiber():
        return band(noise(0.007), _rng.uniform(900.0, 3800.0), 1.1) * decay(0.007, 0.0018)

    snap = 0.5 * high(noise(0.008), 1400.0) * decay(0.008, 0.002)
    shell = mix(
        1.2 * wood(410.0, 0.14, 0.02), 0.7 * wood(655.0, 0.1, 0.013), 0.6 * weight(130.0, 700.0, 0.08, 0.015)
    )
    crunch = grains(0.12, 26, fiber, 1.3)
    halves = mix(at(0.6 * wood(540.0, 0.1, 0.015), 0.15), at(0.5 * wood(615.0, 0.1, 0.014), 0.235))
    last = at(0.35 * wood(560.0, 0.09, 0.012), 0.3)
    return finish(mix(snap, shell, at(crunch, 0.012), halves, last))


# Chefes -------------------------------------------------------------------------


def ice_lump(pitch, level):
    """Pedaço de gelo grosso que cai no chão."""
    ice = 1.3 * low(high(noise(0.1), 250.0), 2600.0) * decay(0.1, 0.014)
    ring = 0.45 * struck((pitch, 1.63 * pitch, 2.41 * pitch), 0.09, 0.012, 0.6, 0.4)
    return level * mix(ice, ring, 0.5 * weight(120.0, 900.0, 0.1, 0.018))


def ice_split(level):
    """Gelo grosso que racha, com o peso do bicho embaixo dele."""
    crack = 1.4 * high(noise(0.05), 600.0) * decay(0.05, 0.009)
    chips = 0.6 * grains(0.35, 12, lambda: flake(1200.0, 4200.0))
    return level * mix(crack, weight(80.0, 900.0, 0.2, 0.032), at(chips, 0.02))


def claw(pitch, level):
    """Pinça pesada que fecha."""
    shell = struck([pitch * ratio for ratio in (1.0, 1.58, 2.37, 3.4, 4.7)], 0.16, 0.017, 0.55, 0.3)
    snap = 0.9 * band(noise(0.012), 2400.0, 0.7) * decay(0.012, 0.003)
    return level * mix(0.55 * shell, snap, 0.8 * weight(120.0, 1100.0, 0.08, 0.014))


def crab_voice(seconds):
    """O bicho de dentro da casca de gelo."""
    notes = ((0.0, 138.0), (0.35, 224.0), (1.0, 118.0))
    return beast(seconds, notes, (470.0, 1180.0, 2700.0), (960.0, 1850.0, 3500.0), 1.6, 4600.0)


@recipe
def crab_wake():
    """Os dois guardiões de gelo acordam: o gelo racha em dois lances, as lascas caem, e o bicho
    ruge lá de dentro."""

    def shard():
        modes = (1700.0 * _rng.uniform(0.7, 1.6), 3900.0 * _rng.uniform(0.8, 1.4))
        return struck(modes, 0.05, 0.007, 0.4, 0.3)

    def pane(level):
        splinters = 0.6 * crackle(0.2, 18, 900.0, 4200.0, 1.5)
        return level * mix(ice_split(0.95), 0.22 * grains(0.26, 12, shard, 1.8), splinters)

    crumbs = 0.5 * stones(0.5, 9, 900.0, 3000.0, 1.2)
    voice = 0.6 * crab_voice(0.6)
    return finish(mix(pane(0.8), at(pane(1.0), 0.2), at(voice, 0.34), at(crumbs, 0.24)))


@recipe
def crab_warn():
    """As duas pinças batem, o gelo da casca estala, e o bicho ruge."""
    claws = mix(claw(380.0, 0.6), at(claw(330.0, 0.7), 0.11))
    return finish(crush(mix(claws, at(ice_split(0.22), 0.11), at(crab_voice(0.6), 0.18)), 1.3))


def fit(x, seconds):
    """Corta ou completa o som em seconds, para ele acabar na hora do golpe."""
    n = samples(seconds)
    return np.pad(x[:n], (0, max(0, n - len(x)))) * tail(n)


def sudden(x):
    """Faz o som atacar na hora, sem o estalo de quem começa cortado."""
    return x * np.clip(np.arange(len(x)) / SR / 0.004, 0.0, 1.0)


@recipe
def crab_charge_warn():
    """Guardião que vai investir: abaixado, ele tamborila as patas cada vez mais depressa, raspa a
    pedra, e a voz sobe. Como os outros avisos de investida, acaba quando ele parte."""
    seconds = 0.68
    shell = ((430.0, 1.0), (690.0, 0.85), (1020.0, 0.6), (1500.0, 0.3))
    legs = chitter(seconds, 13.0, 52.0, shell, 3.2, 3.0) * curve(seconds, (0.0, 0.4), (0.85, 1.0), (1.0, 0.9))
    scratch = 0.35 * scrape(seconds, 900.0, 1500.0, 1.0, 34.0) * ramp(0.2, 1.0, seconds, "lin")
    notes = ((0.0, 118.0), (0.6, 150.0), (1.0, 235.0))
    voice = beast(0.55, notes, (470.0, 1180.0, 2700.0), (640.0, 1400.0, 3000.0), 1.6, 4200.0)
    return finish(fit(mix(legs, scratch, at(0.45 * voice, 0.12)), seconds))


@recipe
def crab_snap_warn():
    """A pinça grande que se abre para quem ficou perto: a casca destrava, e a junta range cada vez
    mais fino, até o golpe. Sem rugido nem tamborilado, que são dos outros dois avisos."""
    seconds = 0.5
    climb = ramp(1.0, 2.2, seconds)
    hinge = creak(seconds, 48.0, 150.0, [pitch * climb for pitch in (430.0, 700.0, 1150.0)], 6.0)
    hinge = np.tanh(0.7 * hinge / np.std(hinge)) * ramp(0.75, 1.0, seconds, "lin")
    chips = 0.3 * grains(0.42, 7, lambda: flake(1200.0, 3800.0))
    return finish(fit(mix(0.9 * claw(360.0, 1.0), hinge, chips), seconds))


@recipe
def crab_snap():
    """A pinça grande que fecha no ar: os dois dedos estalam secos, sem o peso da pancada no chão."""

    def finger(pitch, level):
        shell = struck([pitch * ratio for ratio in (1.0, 1.58, 2.37, 3.4, 4.7)], 0.14, 0.014, 0.5, 0.25)
        return level * mix(0.6 * shell, 1.1 * band(noise(0.012), 2600.0, 0.7) * decay(0.012, 0.0028))

    air = 0.35 * band(noise(0.07), ramp(2200.0, 900.0, 0.07), 0.8) * decay(0.07, 0.014)
    rattle = at(finger(616.0, 0.18), 0.085)
    return finish(crush(mix(finger(560.0, 1.0), at(finger(795.0, 0.6), 0.016), air, rattle), 1.1))


def grind(seconds, center_from, center_to):
    """Pedra que se arrasta em pedra."""
    slab = scrape(seconds, center_from, center_to, 0.9, 30.0) + 1.6 * low(noise(seconds), 160.0)
    return low(slab, 2600.0)


@recipe
def sentinel_wake():
    """Sentinela que acorda: a pedra racha, solta farelo, e o rosnado do leão sobe de dentro."""
    seconds = 0.95
    crack = mix(1.2 * high(noise(0.05), 700.0) * decay(0.05, 0.01), 1.2 * weight(62.0, 700.0, 0.2, 0.04))
    slabs = grind(0.6, 330.0, 560.0) * hump(0.6, 0.4)
    crumbs = stones(1.1, 16, 400.0, 1800.0, 1.2)
    pitch = curve(seconds, (0.0, 96.0), (0.5, 168.0), (1.0, 118.0))
    mouth = ((290.0, 1.0, 2.5), (600.0, 0.8, 3.5), (1200.0, 0.5, 7.0))
    voice = low(throat(pitch, mouth, 0.35, chest=0.9) * shudder(seconds, 31.0, 0.85), 1800.0)
    voice *= curve(seconds, (0.0, 0.0), (0.25, 0.5), (0.55, 1.0), (1.0, 0.0))
    hall = echo(voice, 0.13, 0.35, 0.25, 2)
    return finish(mix(crack, 0.35 * slabs, 0.55 * at(crumbs, 0.03), at(hall, 0.28)))


@recipe
def sentinel_warn():
    """Sentinela que se ergue: o rugido do leão de pedra, rouco e aberto, que a sala devolve."""
    notes = ((0.0, 74.0), (0.3, 112.0), (0.6, 96.0), (1.0, 58.0))
    voice = beast(0.9, notes, (330.0, 780.0, 2050.0), (700.0, 1240.0, 2550.0))
    return finish(mix(echo(voice, 0.1, 0.35, 0.22, 2), 0.25 * stones(0.9, 8, 500.0, 1700.0, 0.8)))


def paw_scrape(center, level):
    """Pata pesada que raspa a pedra para trás, como a de um touro."""
    nails = 0.5 * scrape(0.2, 2.6 * center, 1.9 * center, 1.2, 60.0)
    return level * mix(grind(0.2, center, 0.7 * center), nails) * hump(0.2, 0.3)


@recipe
def sentinel_charge_warn():
    """Sentinela que vai investir: agachada, ela raspa a pata duas vezes, e o rosnado fica preso na
    garganta e sobe."""
    seconds = 0.66
    pitch = curve(seconds, (0.0, 62.0), (0.6, 82.0), (1.0, 116.0))
    mouth = ((250.0, 1.0, 2.5), (560.0, 0.8, 3.5), (1080.0, 0.5, 6.0))
    voice = low(throat(pitch, mouth, 0.35, chest=0.9) * shudder(seconds, 27.0, 0.9), 1900.0)
    voice *= curve(seconds, (0.0, 0.3), (0.8, 1.0), (1.0, 0.85))
    paws = mix(at(paw_scrape(390.0, 0.55), 0.03), at(paw_scrape(450.0, 0.75), 0.33))
    return finish(fit(mix(voice, paws), seconds))


@recipe
def sentinel_snap_warn():
    """A Sentinela que vai morder quem ficou perto: ela arreganha os dentes e rosna, uma oitava acima
    do rugido, já alto no começo e cada vez mais, até a mordida."""
    seconds = 0.5
    notes = ((0.0, 130.0), (0.3, 190.0), (0.65, 240.0), (1.0, 240.0))
    voice = beast(0.9, notes, (470.0, 1180.0, 2700.0), (960.0, 1850.0, 3500.0), 2.2, 5000.0)
    # O começo da fera cresce devagar e fica de fora, para o aviso atacar na hora.
    growl = fit(voice[samples(0.1) :], seconds) * ramp(0.7, 1.0, seconds, "lin")
    return finish(sudden(growl))


@recipe
def sentinel_snap():
    """A mordida da Sentinela: o arranco de voz e, logo atrás, os dentes que batem no ar."""
    seconds = 0.15
    jaw = curve(seconds, (0.0, 0.5), (0.25, 1.0), (1.0, 0.1))
    mouth = ((450.0 + 450.0 * jaw, 1.0, 2.2), (1100.0 + 500.0 * jaw, 0.95, 2.6), (2700.0, 0.5, 3.0))
    pitch = curve(seconds, (0.0, 158.0), (0.3, 210.0), (1.0, 105.0))
    voice = np.tanh(1.8 * low(throat(pitch, mouth, 1.5, 0.22, 0.75, 0.7), 4200.0))
    voice *= curve(seconds, (0.0, 0.7), (0.25, 1.0), (0.6, 0.6), (1.0, 0.0))

    def fang(center, level):
        return level * band(noise(0.012), center, 1.4) * decay(0.012, 0.0022)

    bites = ((2300.0, 3.4, 0.0), (3300.0, 2.7, 0.005), (1700.0, 3.0, 0.011), (2800.0, 1.7, 0.019))
    fangs = mix(*(at(fang(center, level), time) for center, level, time in bites))
    hollow = 0.7 * band(noise(0.04), ramp(1300.0, 520.0, 0.04), 1.1) * decay(0.04, 0.007)
    clap = mix(fangs, hollow, 0.6 * weight(130.0, 800.0, 0.09, 0.014))
    return finish(mix(voice, at(clap, 0.04)))


@recipe
def cerberus_wake():
    """Colosso que acorda: a pedra racha, e as três cabeças rugem, da menor à maior."""

    def head(pitch, seconds, level, size):
        jaw = hump(seconds, 0.4)
        mouth = ((size * (250.0 + 330.0 * jaw), 1.0), (size * (700.0 + 480.0 * jaw), 0.75), (2200.0, 0.25))
        return level * roar(pitch * (1.0 + 0.55 * jaw), seconds, mouth, 1.2, 0.5) * hump(seconds, 0.38)

    crack = mix(1.2 * high(noise(0.05), 700.0) * decay(0.05, 0.01), thud(130.0, 60.0, 0.14, 0.03))
    big = at(head(64.0, 0.95, 1.1, 0.88), 0.55)
    heads = mix(head(98.0, 0.5, 0.6, 1.15), at(head(82.0, 0.55, 0.75, 1.0), 0.27), big)
    hall = echo(low(heads, 3400.0), 0.12, 0.3, 0.2, 2)
    return finish(mix(0.7 * crack, 0.4 * stones(1.1, 14, 500.0, 2200.0, 1.2), at(hall, 0.06)))


@recipe
def cerberus_warn():
    """Colosso que avisa: três latidos, um de cada cabeça, da menor à maior."""
    return finish(
        mix(
            0.8 * bark(385.0, 1.04, 0.14),
            at(0.95 * bark(280.0, 0.84, 0.17), 0.19),
            at(1.15 * bark(190.0, 0.64, 0.27, 0.45), 0.41),
        )
    )


@recipe
def cerberus_charge_warn():
    """Colosso que vai investir: sem latir, as três cabeças rosnam baixo, uma por cima da outra, e as
    patas raspam a pedra."""
    seconds = 0.68

    def head(pitch, start, rate, size):
        length = seconds - start
        mouth = ((300.0 * size, 1.0, 2.4), (660.0 * size, 0.85, 3.4), (1350.0 * size, 0.5, 6.0))
        notes = curve(length, (0.0, pitch), (0.6, 1.24 * pitch), (1.0, 1.6 * pitch))
        voice = low(throat(notes, mouth, 0.4, chest=0.8) * shudder(length, rate, 0.88), 2300.0)
        return at(voice * curve(length, (0.0, 0.15), (0.75, 1.0), (1.0, 0.9)), start)

    heads = mix(head(112.0, 0.0, 39.0, 1.15), head(88.0, 0.1, 32.0, 1.0), head(66.0, 0.2, 26.0, 0.88))
    paws = mix(at(paw_scrape(380.0, 0.5), 0.05), at(paw_scrape(430.0, 0.65), 0.36))
    return finish(fit(mix(heads / np.max(np.abs(heads)), paws), seconds))


def stone_jaw(pitch, level):
    """Queixo de pedra que bate no outro: o osso, seco, e os dentes, que não chegam todos juntos."""
    bone = struck([pitch * ratio for ratio in (1.0, 1.62, 2.41, 3.5, 4.9)], 0.07, 0.006, 0.5, 0.25)
    fangs = ((2300.0, 1.6, 0.0), (3500.0, 0.8, 0.005), (1900.0, 0.9, 0.011))
    bite = decay(0.012, 0.0023)
    teeth = mix(*(at(force * band(noise(0.012), center, 1.2) * bite, when) for center, force, when in fangs))
    return level * mix(0.45 * bone, teeth, 0.5 * weight(150.0, 1000.0, 0.06, 0.01))


@recipe
def colossus_snap_warn():
    """O Colosso que vai morder quem ficou perto: os queixos batem cada vez mais depressa, e as três
    cabeças rosnam de boca aberta, da maior à menor. Sem os latidos da pancada nem o rosnado fundo da
    investida."""
    seconds = 0.5

    def head(pitch, length, size):
        jaw = hump(length, 0.45)
        notes = curve(length, (0.0, 0.7 * pitch), (0.45, 1.2 * pitch), (1.0, 0.85 * pitch))
        mouth = (
            ((380.0 + 450.0 * jaw) * size, 1.0, 2.6),
            ((1020.0 + 600.0 * jaw) * size, 0.9, 3.2),
            ((2500.0 + 400.0 * jaw) * size, 0.4, 3.6),
        )
        voice = np.tanh(1.8 * low(throat(notes, mouth, 1.0, 0.2, 0.7) * shudder(length, 40.0, 0.4), 4200.0))
        return voice * curve(length, (0.0, 0.35), (0.4, 1.0), (1.0, 0.5))

    heads = mix(0.9 * head(130.0, 0.3, 0.88), at(0.95 * head(172.0, 0.3, 1.0), 0.12))
    heads = fit(mix(heads, at(head(225.0, 0.34, 1.12), 0.24)), seconds) * ramp(0.65, 1.0, seconds, "lin")
    bites = (
        (0.0, 660.0, 1.0),
        (0.15, 780.0, 0.65),
        (0.265, 590.0, 0.75),
        (0.355, 730.0, 0.85),
        (0.425, 640.0, 0.95),
    )
    jaws = mix(*(at(stone_jaw(pitch, level), when) for when, pitch, level in bites))
    return finish(sudden(fit(mix(0.8 * heads / np.max(np.abs(heads)), 0.7 * jaws), seconds)))


@recipe
def colossus_snap():
    """A mordida do Colosso: as três cabeças fecham a boca no ar, uma logo atrás da outra."""
    seconds = 0.2

    def lunge(pitch, size):
        jaw = curve(seconds, (0.0, 0.6), (0.25, 1.0), (1.0, 0.1))
        mouth = (
            ((450.0 + 450.0 * jaw) * size, 1.0, 2.2),
            ((1100.0 + 500.0 * jaw) * size, 0.95, 2.6),
            (2700.0 * size, 0.5, 3.0),
        )
        notes = curve(seconds, (0.0, 0.8 * pitch), (0.3, pitch), (1.0, 0.5 * pitch))
        voice = np.tanh(1.8 * low(throat(notes, mouth, 1.5, 0.22, 0.75, 0.7), 4200.0))
        return voice * curve(seconds, (0.0, 0.8), (0.2, 1.0), (0.6, 0.5), (1.0, 0.0))

    voices = mix(0.7 * lunge(230.0, 1.12), lunge(150.0, 0.9))
    bites = ((0.0, 700.0, 1.0), (0.05, 825.0, 0.85), (0.11, 600.0, 1.1))
    jaws = mix(*(at(stone_jaw(pitch, level), when) for when, pitch, level in bites))
    return finish(crush(mix(0.35 * voices / np.max(np.abs(voices)), jaws), 1.4))


def ape(seconds, notes, jaw, grit=1.6, dark=3600.0, loose=0.26, uneven=0.8):
    """Voz do gorila: a garganta larga e desigual, o peito que ressoa por baixo e a boca, que vai do u
    ao a. notes são os pontos da curva do tom, e jaw, os da boca, de 0, fechada, a 1, aberta. Com as
    batidas mais iguais, ou um tremor regular por cima, soa a motosserra."""
    gape = curve(seconds, *jaw)
    shut, wide = (310.0, 740.0, 2050.0), (800.0, 1250.0, 2600.0)
    tones = (closed + (opened - closed) * gape for closed, opened in zip(shut, wide))
    mouth = tuple(zip(tones, (1.0, 0.95, 0.5), (2.2, 2.6, 3.0)))
    voice = throat(curve(seconds, *notes), mouth, grit, loose, uneven, 0.7)
    return np.tanh(1.8 * low(mix(voice, 0.4 * band(voice, 220.0, 2.5)), dark))


def chest_beat(pitch, level):
    """Mão em concha no peito: a pele estala, e o peito responde oco."""
    skin = 0.9 * band(noise(0.02), 1050.0, 0.7) * decay(0.02, 0.004)
    drum = struck((pitch, 1.52 * pitch, 2.3 * pitch, 3.4 * pitch), 0.14, 0.021, 0.6, 0.3)
    return level * mix(skin, 0.7 * drum, 0.7 * weight(98.0, 700.0, 0.1, 0.014))


@recipe
def ape_wake():
    """Gorila que acorda: ele bate no peito, uma mão de cada vez e cada vez mais depressa, e ruge de boca
    aberta. beats são o tick, o tom e a força de cada batida, e o rugido sai no tick 35."""
    beats = (
        (2, 215.0, 0.7),
        (8, 250.0, 0.75),
        (14, 215.0, 0.85),
        (19, 250.0, 0.9),
        (24, 215.0, 0.95),
        (29, 250.0, 1.0),
        (33, 215.0, 1.0),
    )
    chest = mix(*(at(chest_beat(pitch, level), tick / 60.0) for tick, pitch, level in beats))
    grow = ape(0.6, ((0.0, 52.0), (1.0, 84.0)), ((0.0, 0.1), (1.0, 0.35)), 0.8, 1700.0)
    grow *= curve(0.6, (0.0, 0.0), (0.8, 1.0), (1.0, 0.8))
    seconds = 0.66
    notes = ((0.0, 100.0), (0.25, 162.0), (0.6, 138.0), (1.0, 80.0))
    out = ape(seconds, notes, ((0.0, 0.05), (0.28, 1.0), (0.65, 0.8), (1.0, 0.0)))
    out *= curve(seconds, (0.0, 0.4), (0.2, 1.0), (0.62, 0.9), (1.0, 0.0))
    return finish(mix(0.9 * chest, 0.35 * grow, at(sudden(out), 35.0 / 60.0)))


@recipe
def ape_throw_warn():
    """Gorila que vai jogar a pedra: ela raspa no chão, ele a agarra com um grunhido curto e a ergue com
    outro, que sobe até ele soltar."""
    lift = 0.245
    half_open, open_wide = ((0.0, 0.1), (0.4, 0.5), (1.0, 0.0)), ((0.0, 0.1), (0.7, 0.7), (1.0, 0.7))
    grab = ape(0.15, ((0.0, 112.0), (0.4, 140.0), (1.0, 102.0)), half_open, 1.1, 2600.0)
    grab *= curve(0.15, (0.0, 0.5), (0.3, 1.0), (1.0, 0.0))
    heave = ape(lift, ((0.0, 116.0), (0.6, 176.0), (1.0, 188.0)), open_wide, 1.1, 3000.0)
    heave *= curve(lift, (0.0, 0.4), (0.35, 1.0), (1.0, 1.0))
    drag = 0.45 * grind(0.15, 420.0, 620.0) * hump(0.15, 0.25)
    return finish(sudden(fit(mix(0.7 * grab, drag, at(heave, 0.155)), 0.4)))


@recipe
def ape_throw():
    """Gorila que solta o que tem na mão: o braço corta o ar, com um sopro de voz."""
    seconds = 0.24
    sweep = 280.0 + 780.0 * hump(seconds, 0.3)
    air = low(band(high(noise(seconds), 160.0), sweep, 1.2), 2600.0) * attack_decay(seconds, 0.04, 0.032)
    jaw = ((0.0, 0.5), (0.3, 1.0), (1.0, 0.1))
    huff = ape(0.13, ((0.0, 190.0), (0.3, 170.0), (1.0, 95.0)), jaw, 1.6, 2600.0)
    huff *= curve(0.13, (0.0, 0.7), (0.2, 1.0), (1.0, 0.0))
    return finish(mix(air / np.max(np.abs(air)), 0.3 * sudden(huff)))


@recipe
def ape_coco_warn():
    """Gorila que vai jogar os três cocos: um grito para cada um, mais alto que o esforço da pedra, e o
    último dura até ele soltar. A voz de baixo o deixa maior que o macaco."""
    calls = ((0.0, 300.0, 0.075, 0.75), (0.095, 355.0, 0.075, 0.85), (0.185, 430.0, 0.215, 1.0))
    deep = ((when, 0.5 * pitch, seconds, 0.35 * level) for when, pitch, seconds, level in calls)
    return finish(fit(mix(chatter(*calls), chatter(*deep)), 0.4))


@recipe
def ape_leap():
    """Gorila que salta para outro pilar: as pernas empurram a pedra, a voz sai com o esforço, e o corpo
    corta o ar."""
    push = mix(0.8 * weight(84.0, 800.0, 0.16, 0.026), 0.35 * burst(0.04, 1500.0, 0.008))
    crumbs = at(0.5 * stones(0.2, 5, 500.0, 1700.0, 1.4), 0.02)
    jaw = ((0.0, 0.1), (0.45, 0.9), (1.0, 0.2))
    voice = ape(0.21, ((0.0, 150.0), (0.4, 300.0), (1.0, 180.0)), jaw, 0.5, 3000.0, 0.08, 0.4)
    voice *= curve(0.21, (0.0, 0.4), (0.3, 1.0), (0.6, 0.8), (1.0, 0.0))
    seconds = 0.34
    sweep = 320.0 + 620.0 * hump(seconds, 0.5)
    air = low(band(high(noise(seconds), 180.0), sweep, 1.2), 2200.0) * attack_decay(seconds, 0.1, 0.06)
    return finish(mix(push, crumbs, sudden(voice), at(0.7 * air / np.max(np.abs(air)), 0.03)))


@recipe
def ape_land():
    """Gorila que cai no alto do pilar: os pés e, logo atrás, as mãos. É seco e curto, sem o ronco da
    pancada que solta onda."""
    feet = mix(1.3 * weight(60.0, 750.0, 0.26, 0.034), 0.7 * burst(0.05, 1500.0, 0.009))
    hands = 0.65 * mix(weight(80.0, 850.0, 0.16, 0.022), 0.6 * burst(0.03, 1500.0, 0.007))
    slab = 0.5 * struck((176.0, 297.0, 455.0, 690.0, 1040.0), 0.14, 0.014, 0.6, 0.35)
    body = crush(mix(feet, at(hands, 0.055), slab), 1.6)
    return finish(mix(body, at(0.8 * stones(0.28, 7, 320.0, 1400.0, 1.5), 0.05)))


@recipe
def ape_tired():
    """Gorila cansado: ele solta o ar com a voz que desce, e o corpo assenta no tick 18."""
    seconds = 0.4
    gape = curve(seconds, (0.0, 0.7), (0.25, 1.0), (1.0, 0.0))
    bands = ((430.0, 290.0, 1.0), (880.0, 300.0, 0.8), (2200.0, 300.0, 0.35))
    air = mix(*(level * band(noise(seconds), shut + more * gape, 1.8) for shut, more, level in bands))
    air *= curve(seconds, (0.0, 0.35), (0.18, 1.0), (0.5, 0.55), (1.0, 0.0))
    jaw = ((0.0, 0.6), (0.25, 0.8), (1.0, 0.0))
    sigh = ape(seconds, ((0.0, 150.0), (0.2, 140.0), (1.0, 72.0)), jaw, 0.9, 2000.0, 0.14, 0.5)
    sigh *= curve(seconds, (0.0, 0.3), (0.22, 1.0), (0.6, 0.6), (1.0, 0.0))
    seat = 0.7 * mix(weight(72.0, 520.0, 0.16, 0.026), 0.4 * burst(0.04, 1100.0, 0.008))
    return finish(mix(air / np.max(np.abs(air)), 0.8 * sigh, at(seat, 0.3)))


def snort_in(seconds, pitch_from, pitch_to):
    """O ar que entra no ronco: o céu da boca bate solto, e a boca se abre."""
    gape = curve(seconds, (0.0, 0.0), (0.8, 1.0), (1.0, 0.9))
    mouth = ((370.0 + 130.0 * gape, 1.0, 2.4), (940.0 + 260.0 * gape, 0.85, 3.0), (1950.0, 0.4, 3.4))
    voice = throat(ramp(pitch_from, pitch_to, seconds), mouth, 1.0, 0.22, 0.7, 0.8)
    return low(voice * shudder(seconds, 28.0, 0.9), 3000.0)


@recipe
def ape_snore():
    """Gorila que dorme: o ronco puxa o ar por meio segundo e o solta mais baixo. Acaba dentro dos 60
    ticks da volta do desenho, para um emendar no outro."""
    pull = snort_in(0.52, 56.0, 72.0) * curve(0.52, (0.0, 0.0), (0.3, 0.6), (0.82, 1.0), (1.0, 0.0))
    blow = hush(0.4, ((340.0, 1.0, 1.6), (720.0, 0.7, 1.7), (1500.0, 0.25, 1.4)), 0.07, 0.08, 0.08, 0.35)
    moan = ape(0.4, ((0.0, 92.0), (0.3, 88.0), (1.0, 62.0)), ((0.0, 0.3), (1.0, 0.0)), 0.4, 1200.0, 0.12, 0.6)
    moan *= curve(0.4, (0.0, 0.0), (0.3, 1.0), (1.0, 0.0))
    return finish(fit(mix(pull, at(mix(0.25 * blow / np.max(np.abs(blow)), 0.2 * moan), 0.58)), 1.0))


@recipe
def ape_stir():
    """Gorila que vai acordar: o ronco começa igual, engasga três vezes, e a voz sobe, de quem
    estranha."""

    def choke(center, level):
        mouth = ((440.0, 1.0, 2.2), (1150.0, 0.9, 2.6))
        catch = low(throat(np.full(samples(0.055), 92.0), mouth, 1.2, 0.3, 0.7, 0.6), 2800.0)
        gulp_of_air = 1.6 * band(noise(0.055), center, 1.0) * decay(0.055, 0.011)
        return level * mix(gulp_of_air, catch * decay(0.055, 0.02))

    pull = 1.6 * snort_in(0.26, 58.0, 82.0) * curve(0.26, (0.0, 0.0), (0.35, 0.8), (1.0, 1.0))
    chokes = mix(choke(1050.0, 1.0), at(choke(1250.0, 0.85), 0.08), at(choke(950.0, 1.0), 0.15))
    jaw = ((0.0, 0.3), (0.8, 0.8), (1.0, 0.6))
    what = ape(0.24, ((0.0, 100.0), (0.45, 120.0), (1.0, 200.0)), jaw, 0.8, 3000.0, 0.12, 0.5)
    what *= curve(0.24, (0.0, 0.4), (0.4, 1.0), (1.0, 0.0))
    return finish(crush(mix(pull, at(chokes, 0.262), at(0.7 * what, 0.5)), 1.6))


@recipe
def ape_snap_warn():
    """Gorila que engatilha o tapa em quem ficou perto: cinco tossidas roucas, de dentes à mostra, cada vez
    mais altas e mais juntas, por cima de um rosnado que cresce."""
    seconds = 0.5
    starts = (0.0, 0.15, 0.27, 0.365, 0.44, 0.51)

    def cough(when, length):
        pitch = 150.0 + 217.0 * when
        jaw = hump(length, 0.35)
        mouth = (
            (460.0 + 430.0 * jaw, 1.0, 2.3),
            (1200.0 + 480.0 * jaw, 0.95, 2.7),
            (2700.0 + 300.0 * jaw, 0.45, 3.0),
        )
        notes = curve(length, (0.0, 0.75 * pitch), (0.35, 1.1 * pitch), (1.0, 0.6 * pitch))
        voice = np.tanh(1.8 * low(throat(notes, mouth, 1.3, 0.2, 0.7), 4200.0))
        puff = 0.25 * band(noise(length), 1500.0, 0.7) * decay(length, 0.012)
        return mix(voice, puff) * curve(length, (0.0, 0.6), (0.3, 1.0), (0.65, 0.75), (1.0, 0.0))

    coughs = (
        at((0.75 + 0.5 * when) * sudden(cough(when, 1.35 * (after - when))), when)
        for when, after in zip(starts, starts[1:])
    )
    tones = ((500.0, 1250.0, 2700.0), (900.0, 1750.0, 3200.0))
    growl = beast(0.9, ((0.0, 90.0), (1.0, 200.0)), *tones, 1.8, 4600.0)[samples(0.1) :]
    growl = 0.5 * fit(growl, seconds) * ramp(0.6, 1.0, seconds, "lin")
    return finish(sudden(fit(mix(*coughs, growl), seconds)))


@recipe
def ape_snap():
    """O tapa do gorila: o braço varre o ar em volta, com um arranco de voz, e a mão aberta estala."""
    arm = band(high(noise(0.2), 90.0), ramp(1200.0, 320.0, 0.2), 0.85) * attack_decay(0.2, 0.014, 0.032)
    skin = 1.5 * band(noise(0.035), 1500.0, 0.45) * decay(0.035, 0.0055)
    fingers = 0.7 * band(noise(0.03), 1050.0, 0.6) * decay(0.03, 0.005)
    palm = mix(skin, at(fingers, 0.009), 0.8 * weight(118.0, 900.0, 0.12, 0.016))
    jaw = ((0.0, 0.6), (0.25, 1.0), (1.0, 0.1))
    voice = ape(0.2, ((0.0, 190.0), (0.25, 240.0), (1.0, 110.0)), jaw, 1.0, 3800.0)
    voice *= curve(0.2, (0.0, 0.8), (0.2, 1.0), (0.6, 0.5), (1.0, 0.0))
    return finish(crush(mix(1.4 * arm, at(2.6 * palm, 0.035), 0.25 * sudden(voice)), 1.3))


@recipe
def ape_rock_burst():
    """A pedra de ruína que o gorila jogou se parte no chão: o estalo, e quatro pedaços que caem um a um.
    É menor que a do teto e não tem o ronco da pancada que solta onda."""

    def lump(center, level):
        chunk = 1.3 * band(noise(0.06), center, 0.9) * decay(0.06, 0.011)
        return level * mix(chunk, 0.5 * weight(130.0, 900.0, 0.08, 0.012))

    crack = 1.4 * band(noise(0.04), 1700.0, 0.5) * decay(0.04, 0.008)
    ring = 0.5 * struck((318.0, 521.0, 803.0, 1290.0, 1890.0), 0.12, 0.011, 0.55, 0.25)
    falls = ((620.0, 0.8, 0.055), (880.0, 0.65, 0.12), (740.0, 0.45, 0.2), (980.0, 0.3, 0.29))
    lumps = mix(*(at(lump(center, level), when) for center, level, when in falls))
    body = crush(mix(crack, weight(80.0, 1000.0, 0.24, 0.032), ring, lumps), 1.5)
    return finish(mix(body, at(stones(0.36, 12, 350.0, 1900.0, 1.4), 0.03)))


def panther(seconds, notes, gape=0.42, grit=1.7):
    """Felino grande de boca aberta: menos fundo que o leão da Sentinela, a boca mais larga e o ar
    que arranha. notes são os pontos da curva do tom, e gape, quando a boca se abre mais."""
    jaw = curve(seconds, (0.0, 0.1), (gape, 1.0), (0.75, 0.7), (1.0, 0.0))
    shut, wide = (420.0, 1080.0, 2500.0), (900.0, 1680.0, 3200.0)
    tones = (closed + (opened - closed) * jaw for closed, opened in zip(shut, wide))
    mouth = tuple(zip(tones, (1.0, 0.95, 0.5), (2.3, 2.7, 3.0)))
    voice = throat(curve(seconds, *notes), mouth, grit, 0.24, 0.75, 0.6) * shudder(seconds, 45.0, 0.45)
    return np.tanh(1.8 * low(voice, 4200.0)) * curve(seconds, (0.0, 0.2), (0.25, 1.0), (0.6, 0.9), (1.0, 0.0))


def rumble(seconds, pitch_from, pitch_to, rate):
    """O rosnado de boca fechada, que bate dentro do peito e cresce até ela abrir."""
    mouth = ((310.0, 1.0, 2.4), (690.0, 0.7, 3.2), (1350.0, 0.35, 4.0))
    voice = throat(ramp(pitch_from, pitch_to, seconds), mouth, 0.6, 0.2, 0.6, 0.8)
    return low(voice * shudder(seconds, rate, 0.85), 2400.0)


def spit_out():
    """A bufada de gato, de dentes à mostra."""
    return 0.35 * hush(0.24, ((2500.0, 1.0, 1.1), (4100.0, 0.8, 1.3)), 0.02, 0.05, 0.045, 0.5)


def purr(seconds, rate):
    """Ronronar: a garganta treme rate vezes por segundo, com o ar passando."""
    mouth = ((250.0, 1.0, 2.0), (540.0, 0.7, 2.6), (1150.0, 0.3, 3.0))
    voice = throat(ramp(92.0, 84.0, seconds), mouth, 0.9, 0.16, 0.4, 0.7) * shudder(seconds, rate, 0.97)
    return low(voice, 1700.0) * hump(seconds, 0.45) ** 0.6


@recipe
def panther_wake():
    """Pantera que acorda: o rosnado cresce de boca fechada, ela a escancara e bufa. É curto, porque
    ela já avisa a primeira investida assim que se levanta."""
    grow = 0.7 * rumble(0.5, 72.0, 96.0, 27.0) * curve(0.5, (0.0, 0.1), (0.8, 1.0), (1.0, 0.7))
    roar_out = panther(0.55, ((0.0, 118.0), (0.35, 205.0), (0.65, 168.0), (1.0, 96.0)))
    return finish(low(mix(grow, at(roar_out, 0.33), at(spit_out(), 0.68)), 3600.0))


@recipe
def panther_warn():
    """Pantera de dentes à mostra: o rosnado preso vira rugido e acaba numa bufada, antes de ela
    partir."""
    grow = 0.7 * rumble(0.26, 84.0, 118.0, 28.0) * curve(0.26, (0.0, 0.3), (0.8, 1.0), (1.0, 0.6))
    roar_out = panther(0.55, ((0.0, 128.0), (0.35, 218.0), (0.65, 182.0), (1.0, 106.0)))
    return finish(low(mix(grow, at(roar_out, 0.14), at(spit_out(), 0.48)), 3400.0))


@recipe
def panther_charmed():
    """Pantera hipnotizada pelo frisbee preso: o rosnado se desfaz, e ela ronrona duas vezes."""
    fade = curve(0.34, (0.0, 0.5), (0.15, 1.0), (1.0, 0.0))
    growl = panther(0.34, ((0.0, 190.0), (0.3, 165.0), (1.0, 78.0)), 0.15, 1.2) * fade
    return finish(mix(growl, at(1.2 * purr(0.46, 24.0), 0.27), at(purr(0.4, 27.0), 0.73)))


def rake(claws, seconds, attack, half_life):
    """Garras que riscam o ar, uma logo atrás da outra. claws são o tom, a força e a hora de cada."""

    def scratch(center):
        return band(noise(seconds), ramp(center, 0.45 * center, seconds), 1.8)

    fall = attack_decay(seconds, attack, half_life)
    return mix(*(at(level * scratch(center) * fall, when) for center, level, when in claws))


@recipe
def panther_snap_warn():
    """A pantera que vai dar a patada em quem ficou perto: as garras saltam da pata, e ela sopra entre
    os dentes, de boca cada vez mais aberta. O rosnado que vira rugido é do outro aviso."""
    seconds = 0.5
    gape = ramp(0.0, 1.0, seconds, "lin")

    def nail(level):
        tick = 0.8 * band(noise(0.008), 2600.0, 1.2) * decay(0.008, 0.0018)
        return level * mix(tick, 0.35 * struck((1850.0, 2920.0, 4100.0), 0.03, 0.004, 0.3, 0.3))

    nails = mix(nail(1.0), at(nail(0.8), 0.016), at(nail(0.9), 0.031), at(nail(0.7), 0.047))
    lift = 450.0 * gape
    air = ((1100.0 + lift, 0.9, 1.2), (1900.0 + lift, 1.0, 1.4), (3000.0 + lift, 0.45, 1.5))
    hiss = hush(seconds, air, 0.025, 0.6, 0.1, 0.35)
    mouth = ((560.0 + 320.0 * gape, 1.0, 2.4), (1400.0 + 350.0 * gape, 0.95, 2.8), (2700.0, 0.5, 3.2))
    pitch = curve(seconds, (0.0, 150.0), (0.4, 215.0), (1.0, 250.0))
    growl = low(throat(pitch, mouth, 1.2, 0.22, 0.7, 0.3) * shudder(seconds, 34.0, 0.6), 4000.0)
    breath = mix(hiss / np.max(np.abs(hiss)), 0.45 * growl / np.max(np.abs(growl)))
    return finish(fit(mix(0.6 * nails, sudden(breath) * ramp(0.6, 1.0, seconds, "lin")), seconds))


@recipe
def panther_snap():
    """A patada da pantera: a pata corta o ar, com um arranco de voz, e as quatro garras riscam atrás
    dela."""
    claws = ((3300.0, 1.0, 0.0), (2700.0, 0.95, 0.013), (3000.0, 0.8, 0.027), (2400.0, 0.7, 0.042))
    paw = band(high(noise(0.15), 160.0), ramp(1900.0, 520.0, 0.15), 1.3) * attack_decay(0.15, 0.01, 0.026)
    voice = sudden(panther(0.24, ((0.0, 200.0), (0.3, 235.0), (1.0, 110.0)), 0.2, 1.4))
    hit = 0.3 * weight(140.0, 900.0, 0.1, 0.016)
    return finish(mix(1.2 * rake(claws, 0.07, 0.008, 0.012), 1.4 * paw, 0.35 * voice, hit))


def cackle(syllables):
    """Risada de garganta seca. Cada sílaba tem o tom, a duração, a força e a hora dela."""

    def heh(top, seconds, level):
        pitch = curve(seconds, (0.0, 0.92 * top), (0.3, top), (1.0, 0.78 * top))
        mouth = ((560.0, 1.0, 4.0), (1650.0, 0.8, 5.0), (2500.0, 0.5, 5.0))
        voice = throat(pitch, mouth, 0.8, 0.1, 0.5, 0.25) * attack_decay(seconds, 0.014, 0.034)
        puff = 0.7 * band(noise(0.04), 1500.0, 1.0) * hump(0.04, 0.7)
        return level * mix(puff, at(voice, 0.02))

    return mix(*(at(heh(top, seconds, level), when) for top, seconds, level, when in syllables))


@recipe
def scarecrow_wake():
    """Espantalho que acorda: a estaca estala, o fogo cresce com o anel e fecha a volta aos 40 ticks
    (RELIGHT_TICKS em enemies/scarecrow.gd), e só então a risada sai de dentro dele."""
    fire = 0.85 * flame(1.1, 0.6, 0.06, 0.13, 1.35)
    pops = 0.5 * crackle(1.0, 22, 900.0, 3200.0, 0.8)
    pole = mix(0.6 * wood(165.0, 0.2, 0.03), 0.45 * weight(80.0, 600.0, 0.16, 0.03))
    syllables = (
        (142.0, 0.18, 0.85, 0.0),
        (156.0, 0.18, 1.0, 0.17),
        (128.0, 0.24, 0.95, 0.35),
    )
    laugh = 1.3 * low(cackle(syllables), 3600.0)
    return finish(mix(pole, at(fire, 0.02), pops, at(laugh, 0.62)))


@recipe
def scarecrow_warn():
    """Espantalho que ergue os braços: ele ri, e o fogo sobe com a risada."""
    syllables = (
        (178.0, 0.17, 0.8, 0.0),
        (192.0, 0.17, 1.0, 0.19),
        (170.0, 0.17, 1.0, 0.38),
        (138.0, 0.24, 0.9, 0.57),
    )
    fire = 0.35 * flame(0.8, 0.62, 0.06, 0.05, 1.0)
    return finish(mix(low(cackle(syllables), 4200.0), 0.3 * straw(0.75, 40), fire))


@recipe
def scarecrow_charge_warn():
    """Espantalho que vai investir: a estaca se verga para trás e range, e ele puxa o ar, com a risada
    presa, cada vez mais depressa."""
    seconds = 0.69
    near = ramp(0.0, 1.0, seconds, "lin")
    breath = band(noise(seconds), ramp(620.0, 2100.0, seconds), 2.2) * (0.15 + 0.85 * near**1.3)
    syllables = (
        (150.0, 0.1, 0.7, 0.06),
        (168.0, 0.09, 0.8, 0.24),
        (188.0, 0.08, 0.9, 0.39),
        (212.0, 0.07, 1.0, 0.51),
        (240.0, 0.06, 1.0, 0.6),
    )
    stake = creak(seconds, 11.0, 40.0, (175.0, 310.0, 560.0), 5.5)
    laugh = low(cackle(syllables), 3800.0)
    return finish(fit(mix(1.6 * breath, laugh, 0.5 * stake / np.max(np.abs(stake))), seconds))


@recipe
def scarecrow_snap_warn():
    """O espantalho que vai bater com o braço em quem ficou perto: a junta de pau trava com um estalo,
    e a palha da manga chocalha cada vez mais depressa, como o rabo da cascavel. Sem a risada, que está
    nos outros dois avisos."""
    seconds = 0.5
    index, fold = pulses(ramp(15.0, 34.0, seconds), 0.1)
    force = _rng.uniform(0.7, 1.0, index[-1] + 1)[index]
    shake = np.minimum(fold / 0.08, 1.0) * np.exp(-4.2 * fold) * force
    husk = mix(band(noise(seconds), 2100.0, 0.8), 0.7 * band(noise(seconds), 3700.0, 1.1)) * shake
    stalks = 0.5 * straw(seconds, 70) * (0.35 + 0.65 * shake)
    arm = chitter(seconds, 15.0, 34.0, ((410.0, 1.0), (640.0, 0.8), (985.0, 0.5)), 6.0, 1.0)
    rattle = mix(husk / np.max(np.abs(husk)), stalks, 0.55 * arm / np.max(np.abs(arm)))
    joint = mix(0.55 * wood(405.0, 0.12, 0.018), 0.35 * wood(655.0, 0.1, 0.013))
    return finish(fit(mix(joint, rattle * ramp(0.6, 1.0, seconds, "lin")), seconds))


@recipe
def scarecrow_snap():
    """A braçada do espantalho: o pau bate seco e oco, e um tufo de palha salta da manga."""
    arm = mix(wood(248.0, 0.2, 0.034), 0.8 * wood(402.0, 0.15, 0.023))
    arm = mix(arm, 0.4 * weight(125.0, 900.0, 0.08, 0.012))
    slap = 0.5 * band(noise(0.016), 1900.0, 0.7) * decay(0.016, 0.003)
    air = 0.3 * band(noise(0.09), ramp(2200.0, 800.0, 0.09), 1.2) * decay(0.09, 0.014)
    tuft = 0.3 * straw(0.2, 26, 2.0) * decay(0.2, 0.05)
    return finish(mix(arm, slap, air, at(tuft, 0.02), at(0.35 * wood(560.0, 0.09, 0.012), 0.075)))


@recipe
def gargoyle_wake():
    """Gárgula que acorda: a pedra racha duas vezes, as lajes se arrastam, e o rugido sai rouco."""

    def crack(level):
        splinter = 1.3 * high(noise(0.05), 700.0) * decay(0.05, 0.01)
        return level * mix(splinter, 1.1 * weight(66.0, 800.0, 0.18, 0.035))

    seconds = 0.8
    slabs = 0.6 * grind(0.6, 340.0, 620.0) * hump(0.6, 0.5)
    crumbs = 0.8 * stones(0.8, 20, 450.0, 2000.0, 1.3)
    jaw = hump(seconds, 0.4)
    pitch = curve(seconds, (0.0, 140.0), (0.3, 205.0), (0.6, 176.0), (1.0, 112.0))
    mouth = ((420.0 + 330.0 * jaw, 1.0, 3.0), (980.0 + 420.0 * jaw, 0.9, 4.0), (2400.0, 0.4, 5.0))
    voice = low(throat(pitch, mouth, 0.9, 0.2, 0.65), 3000.0)
    voice *= curve(seconds, (0.0, 0.0), (0.2, 0.9), (0.6, 1.0), (1.0, 0.0))
    hall = 0.95 * echo(voice, 0.12, 0.35, 0.22, 2)
    return finish(mix(crack(0.8), at(crack(1.0), 0.15), slabs, crumbs, at(hall, 0.3)))


@recipe
def gargoyle_warn():
    """Gárgula que escolhe onde mergulhar: o guincho rachado, que treme na pedra."""
    seconds = 0.75
    jaw = hump(seconds, 0.6)
    pitch = (230.0 + 260.0 * jaw) * (1.0 + 0.05 * tone(27.0, seconds))
    mouth = ((820.0 + 560.0 * jaw, 1.0), (1950.0 + 600.0 * jaw, 0.8), (3500.0, 0.3))
    voice = roar(pitch, seconds, mouth, 1.0, 0.85) * (0.7 + 0.3 * tone(27.0, seconds))
    chest = roar(0.5 * pitch, seconds, ((420.0 + 240.0 * jaw, 1.0), (1100.0, 0.5)), 0.9, 0.7)
    return finish(mix(low(voice + 0.8 * chest, 4400.0), 0.2 * grind(seconds, 600.0, 1100.0)) * jaw)


@recipe
def gargoyle_dive():
    """Gárgula que mergulha: ela fecha as asas, e o ar assobia cada vez mais grave e mais perto."""
    seconds = 0.6
    near = ramp(0.0, 1.0, seconds, "lin")
    leather = 1.2 * low(band(high(noise(0.14), 70.0), 420.0, 0.7), 1500.0) * hump(0.14)
    fold = mix(leather, 0.3 * band(noise(0.04), 1300.0, 0.8) * decay(0.04, 0.008))
    whistle = band(high(noise(seconds), 150.0), ramp(1500.0, 420.0, seconds), 1.6)
    whistle *= (0.7 + 0.3 * tone(31.0, seconds)) * (0.3 + 0.7 * near**1.2)
    body = 0.9 * low(noise(seconds), ramp(260.0, 520.0, seconds)) * near
    return finish(mix(0.8 * fold, at((1.1 * whistle + body) * tail(samples(seconds)), 0.04)))


@recipe
def gargoyle_snap_warn():
    """A gárgula caída que vai varrer quem ficou perto: as garras fincam na laje, e a asa de pedra se
    arrasta para trás, cada vez mais depressa, com o fôlego rouco por baixo. O guincho é do mergulho."""
    seconds = 0.5
    chip = 1.1 * high(noise(0.03), 700.0) * decay(0.03, 0.006)
    ring = 0.5 * struck((640.0, 1130.0, 1790.0), 0.05, 0.006, 0.6, 0.4)
    grip = mix(chip, ring, 0.9 * weight(115.0, 1300.0, 0.1, 0.016))
    slab = scrape(seconds, 760.0, 1750.0, 1.3, 46.0)
    hide = creak(seconds, 26.0, 96.0, (470.0, 820.0, 1360.0), 5.0)
    leather = 0.35 * np.tanh(0.7 * hide / np.std(hide))
    drag = mix(slab / np.max(np.abs(slab)), leather, 1.4 * low(noise(seconds), 230.0))
    mouth = ((400.0, 1.0, 2.6), (930.0, 0.85, 3.4), (2050.0, 0.45, 4.0))
    pitch = curve(seconds, (0.0, 88.0), (0.4, 122.0), (1.0, 158.0))
    breath = low(throat(pitch, mouth, 1.1, 0.22, 0.7) * shudder(seconds, 25.0, 0.8), 3000.0)
    pull = sudden(mix(drag, 0.6 * breath)) * ramp(0.55, 1.0, seconds, "lin")
    return finish(fit(mix(0.9 * grip, pull), seconds))


@recipe
def gargoyle_snap():
    """A varrida da gárgula: a asa pesada corta o ar rente ao chão, e a ponta de pedra risca a laje."""
    sweep = band(high(noise(0.22), 90.0), ramp(1250.0, 330.0, 0.22), 0.8) * attack_decay(0.22, 0.01, 0.034)
    hide = 0.5 * band(noise(0.03), 1500.0, 0.8) * decay(0.03, 0.006)
    tip = scrape(0.13, 2300.0, 1100.0, 1.4, 80.0) * attack_decay(0.13, 0.004, 0.024)
    ring = 0.6 * struck((560.0, 1010.0, 1630.0, 2480.0), 0.08, 0.009, 0.6, 0.35)
    edge = mix(ring, 0.8 * weight(98.0, 900.0, 0.13, 0.02))
    chips = 0.8 * stones(0.2, 7, 600.0, 2200.0, 1.6) * decay(0.2, 0.09)
    return finish(crush(mix(1.5 * sweep, hide, 0.8 * tip / np.max(np.abs(tip)), at(chips, 0.02), edge), 1.2))


@recipe
def mole_wake():
    """Toupeira que acorda: a terra salta, e a broca pega em dois trancos e dispara. É curto,
    porque ela se enterra assim que se levanta."""
    seconds = 0.62
    turns = curve(
        seconds,
        (0.0, 60.0),
        (0.12, 95.0),
        (0.24, 55.0),
        (0.38, 100.0),
        (0.48, 70.0),
        (0.8, 168.0),
        (1.0, 160.0),
    )
    push = curve(
        seconds, (0.0, 0.2), (0.12, 0.9), (0.24, 0.15), (0.38, 1.0), (0.48, 0.25), (0.75, 1.0), (1.0, 0.0)
    )
    dirt = mix(0.6 * weight(66.0, 460.0, 0.16, 0.03), 0.9 * stones(0.5, 18, 250.0, 1400.0, 1.2))
    return finish(mix(0.85 * drill_motor(turns, 3800.0) * push, dirt))


@recipe
def mole_snap_warn():
    """A toupeira de barriga para cima que vai varrer quem ficou perto: ela guincha de raiva, em dois
    trancos, e afia as garras uma na outra a cada um. A broca, que avisa a saída do chão, fica calada."""
    seconds = 0.5
    jaw = curve(seconds, (0.0, 0.4), (0.3, 1.0), (0.5, 0.6), (0.8, 1.0), (1.0, 0.8))
    pitch = curve(seconds, (0.0, 400.0), (0.22, 560.0), (0.45, 440.0), (0.75, 680.0), (1.0, 640.0))
    pitch *= 1.0 + 0.05 * tone(33.0, seconds)
    mouth = ((820.0 + 380.0 * jaw, 1.0), (2050.0 + 450.0 * jaw, 0.7), (3700.0, 0.3))
    voice = roar(pitch, seconds, mouth, 0.7, 0.55, 0.4, 2.6, 0.2)
    chest = ((480.0 + 200.0 * jaw, 1.0, 2.4), (1150.0, 0.6, 3.0))
    grunt = low(throat(0.25 * pitch, chest, 0.8, 0.2, 0.6, 0.5), 2200.0)
    push = curve(seconds, (0.0, 0.8), (0.2, 1.0), (0.45, 0.6), (0.75, 1.0), (1.0, 0.95))
    squeal = low(mix(voice, 0.8 * grunt), 4600.0) * push

    def whet(length, center):
        first = band(noise(length), ramp(center, 1.7 * center, length), 4.0)
        second = 0.6 * band(noise(length), ramp(1.9 * center, 3.0 * center, length), 5.0)
        return mix(first, second) * (0.5 + 0.5 * np.abs(tone(70.0, length))) * hump(length, 0.65)

    claws = mix(whet(0.15, 1500.0), at(1.1 * whet(0.16, 1750.0), 0.21))
    return finish(fit(mix(sudden(squeal), 0.6 * claws / np.max(np.abs(claws))), seconds))


@recipe
def mole_snap():
    """A varrida das garras da toupeira: cinco garras largas riscam o ar, e um pouco de terra salta."""
    claws = (
        (2600.0, 1.0, 0.0),
        (2150.0, 0.95, 0.016),
        (2800.0, 0.85, 0.033),
        (1900.0, 0.85, 0.05),
        (2350.0, 0.65, 0.068),
    )
    paw = band(high(noise(0.16), 160.0), ramp(1500.0, 420.0, 0.16), 1.2) * attack_decay(0.16, 0.012, 0.03)
    dirt = 0.3 * stones(0.2, 9, 280.0, 1500.0, 1.8) * decay(0.2, 0.09)
    hit = 0.45 * weight(92.0, 700.0, 0.12, 0.02)
    return finish(crush(mix(1.3 * rake(claws, 0.085, 0.007, 0.017), 0.7 * paw, at(dirt, 0.03), hit), 1.1))


def mail(seconds, count):
    """Malha de ferro que sacode: argolas que raspam umas nas outras, sem nota."""

    def ring():
        length = _rng.uniform(0.006, 0.02)
        scratch = band(noise(length), _rng.uniform(1300.0, 2900.0), 2.2) * decay(length, length / 4.0)
        return scratch * _rng.uniform(0.3, 1.0)

    return grains(seconds, count, ring)


@recipe
def king_wake():
    """Rei de Ferro que se levanta: três placas batem, a ombreira range, a malha sacode, e a voz sai
    de dentro do elmo."""

    def plate(pitch, level):
        thump = mix(1.1 * weight(58.0, 420.0, 0.26, 0.05), 0.4 * burst(0.04, 2200.0, 0.008))
        return level * mix(0.6 * iron(pitch, 0.5, 0.075), thump)

    plates = mix(plate(150.0, 0.75), at(plate(172.0, 0.8), 0.21), at(plate(128.0, 1.0), 0.43))
    hinge = 0.7 * creak(0.5, 16.0, 34.0, (210.0, 455.0, 860.0, 1400.0), 9.0) * hump(0.5, 0.6)
    seconds = 0.5
    pitch = curve(seconds, (0.0, 120.0), (0.2, 150.0), (1.0, 75.0))
    mouth = ((480.0, 0.7, 2.5), (930.0, 1.0, 5.0), (1480.0, 0.7, 6.0), (2320.0, 0.4, 9.0))
    voice = low(throat(pitch, mouth, 0.35, 0.07, 0.45, 0.7), 1700.0)
    voice *= curve(seconds, (0.0, 0.0), (0.1, 1.0), (0.45, 0.75), (1.0, 0.0))
    helmet = 0.8 * echo(echo(voice, 0.014, 0.5, 0.45, 5), 0.13, 0.3, 0.2, 2)
    return finish(mix(low(plates, 3000.0), hinge, 0.6 * mail(0.7, 60), at(helmet, 0.59)))


@recipe
def king_warn():
    """Rei de Ferro que puxa o golpe: a manopla fecha no cabo, a armadura inteira se arma, e ele ruge
    dentro do elmo."""
    grip = mix(0.7 * iron(190.0, 0.3, 0.05), weight(72.0, 520.0, 0.16, 0.032))
    shoulder = mix(0.45 * iron(245.0, 0.25, 0.04), 0.3 * mail(0.4, 40))
    chest = mix(0.8 * iron(160.0, 0.4, 0.075), 0.9 * weight(64.0, 460.0, 0.2, 0.04))
    armor = 0.85 * mix(grip, at(shoulder, 0.08), at(chest, 0.21))
    notes = ((0.0, 84.0), (0.25, 142.0), (0.65, 124.0), (1.0, 64.0))
    voice = beast(0.66, notes, (380.0, 860.0, 2050.0), (680.0, 1080.0, 2400.0), 1.0, 3200.0)
    helmet = echo(echo(voice, 0.014, 0.5, 0.45, 5), 0.11, 0.3, 0.2, 2)
    return finish(mix(armor, at(helmet, 0.2)))


@recipe
def king_charge_warn():
    """Rei de Ferro que vai investir: o martelo se arrasta no chão e canta, a bota finca duas vezes, e o
    rosnado cresce dentro do elmo."""
    seconds = 0.68
    drag = scrape(seconds, 1250.0, 2100.0, 1.6, 52.0)
    drag = drag / np.max(np.abs(drag)) * curve(seconds, (0.0, 0.35), (0.85, 1.0), (1.0, 0.8))
    bend = ramp(0.97, 1.05, seconds)
    song = 0.28 * drag * mix(*(tone(pitch * bend, seconds) for pitch in (610.0, 947.0, 1483.0)))
    floor = 0.8 * low(noise(seconds), 210.0) * ramp(0.4, 1.0, seconds, "lin")
    boot = mix(weight(60.0, 500.0, 0.18, 0.034), 0.5 * iron(165.0, 0.16, 0.022))
    notes = ((0.0, 70.0), (0.6, 92.0), (1.0, 132.0))
    voice = beast(0.6, notes, (380.0, 860.0, 2050.0), (480.0, 960.0, 2200.0), 1.0, 2800.0)
    helmet = echo(0.75 * voice * curve(0.6, (0.0, 0.3), (0.85, 1.0), (1.0, 1.0)), 0.014, 0.5, 0.4, 4)
    whole = mix(0.55 * drag, song, floor, boot, at(0.8 * boot, 0.34), at(helmet, 0.08))
    return finish(fit(crush(whole, 1.2), seconds))


@recipe
def king_snap_warn():
    """O Rei de Ferro que vai varrer quem ficou perto: a manopla bate no cabo, e o martelo gira e zune,
    cada volta mais depressa que a outra. Sem voz, que é dos outros dois avisos."""
    seconds = 0.5
    turns = np.cumsum(ramp(6.5, 15.0, seconds)) / SR
    near = 0.5 - 0.5 * np.cos(2.0 * np.pi * (turns + 0.25))
    air = band(high(noise(seconds), 120.0), 620.0 * ramp(1.0, 1.7, seconds) * (0.8 + 0.45 * near), 1.5)
    air = air / np.max(np.abs(air)) * (0.12 + 0.88 * near**1.5)
    bend = ramp(1.0, 1.12, seconds) * (0.985 + 0.03 * near)
    modes = ((622.0, 1.0), (947.0, 0.8), (1483.0, 0.55), (2210.0, 0.3))
    song = mix(*(level * tone(pitch * bend, seconds) for pitch, level in modes)) * (0.15 + 0.85 * near**1.3)
    swing = mix(air, 0.21 * song, 0.25 * mail(seconds, 40)) * ramp(0.6, 1.0, seconds, "lin")
    grip = mix(0.8 * iron(330.0, 0.16, 0.022), 0.7 * weight(120.0, 1100.0, 0.09, 0.014))
    grip = mix(grip, 0.5 * burst(0.02, 4000.0, 0.004))
    return finish(fit(mix(grip, swing), seconds))


@recipe
def king_snap():
    """A varrida do martelo: o ferro bate seco e se abafa logo, sem o grave da pancada no chão."""
    head = 0.45 * struck((622.0, 1290.0, 1934.0, 2870.0, 3905.0), 0.26, 0.034, 0.3, 0.25)
    strike = 0.9 * band(noise(0.02), 2600.0, 0.6) * decay(0.02, 0.004)
    air = 0.6 * band(noise(0.11), ramp(1600.0, 500.0, 0.11), 0.9) * decay(0.11, 0.02)
    arm = mix(0.9 * weight(108.0, 1000.0, 0.12, 0.018), 0.4 * iron(240.0, 0.14, 0.018))
    return finish(crush(mix(head, strike, air, arm), 1.2))


def slam_body(snap):
    """O peso da pancada de todo chefe. É o mesmo em todos, para o ouvido saber que vem onda. O
    que muda de um para o outro é a matéria que bate."""
    boom = crush(thud(62.0, 28.0, 0.9, 0.16), 3.0)
    hit = crush(mix(1.3 * weight(58.0, 800.0, 0.5, 0.075), burst(0.07, snap, 0.012)), 1.9)
    return mix(0.6 * boom, 0.8 * hit)


@recipe
def boss_slam():
    """Pancada do chefe na pedra: a laje que cede e os pedaços que caem."""
    body = slam_body(2600.0)
    pieces = 0.8 * stones(0.55, 12, 260.0, 1400.0, 1.4)
    return finish(mix(body, at(pieces, 0.06), 0.3 * rubble(0.7, 20, 0.14)))


@recipe
def slam_ice():
    """Pancada das duas pinças de gelo: elas racham quase juntas, e as lascas saltam."""
    claws = 0.65 * mix(ice_split(1.0), at(ice_split(0.7), 0.03))
    falls = ((1250.0, 0.6, 0.13), (980.0, 0.7, 0.21), (1430.0, 0.4, 0.3), (1600.0, 0.25, 0.41))
    lumps = mix(*(at(ice_lump(pitch, level), when) for pitch, level, when in falls))
    chips = 0.6 * grains(0.55, 26, lambda: flake(1500.0, 4400.0), 1.6)
    return finish(crush(mix(slam_body(2800.0), claws, lumps, at(chips, 0.03)), 0.4))


@recipe
def slam_wood():
    """Pancada do espantalho no assoalho: uma tábua racha, o oco embaixo dela responde, as
    vizinhas pulam e a palha se espalha."""
    hollow = 0.45 * struck([88.0, 143.0, 201.0, 268.0, 352.0], 0.6, 0.085, 0.7, 0.35)
    floor = mix(0.6 * wood(92.0, 0.45, 0.07), split(150.0, 0.75))
    jumps = ((174.0, 0.1, 0.55), (139.0, 0.17, 0.45), (208.0, 0.24, 0.3), (156.0, 0.32, 0.2))
    boards = mix(
        *(
            at(level * mix(wood(pitch, 0.12, 0.018), 0.4 * weight(110.0, 900.0, 0.08, 0.012)), when)
            for pitch, when, level in jumps
        )
    )
    dry = 0.3 * straw(0.5, 60, 1.6)
    return finish(crush(mix(0.75 * slam_body(2400.0), hollow, floor, boards, at(dry, 0.03)), 0.4))


@recipe
def slam_iron():
    """Pancada do martelo do Rei: a cabeça maciça canta como bigorna, e a laje racha embaixo."""
    head = 0.32 * struck([311.0, 853.0, 1290.0, 1934.0, 2870.0], 1.0, 0.16, 0.3, 0.3)
    strike = 0.8 * band(noise(0.03), 2600.0, 0.6) * decay(0.03, 0.005)
    pieces = 0.6 * stones(0.5, 10, 260.0, 1400.0, 1.4)
    return finish(mix(slam_body(2600.0), head, strike, at(pieces, 0.07)))


@recipe
def wave_roll():
    """Onda de choque que corre pelo chão: o ronco do piso que levanta e o cascalho que ele solta,
    cada vez mais longe."""
    seconds = 2.2
    ground = 2.6 * low(noise(seconds), 130.0) + 0.75 * band(noise(seconds), 270.0, 0.7)

    def pebble():
        length = _rng.uniform(0.008, 0.04)
        stone = band(noise(length), _rng.uniform(450.0, 2400.0), 0.9) * decay(length, length / 4.0)
        return stone * (0.1 + _rng.random() ** 3)

    return finish(mix(ground, 0.9 * grains(seconds, 64, pebble)) * attack_decay(seconds, 0.15, 0.5))


@recipe
def boss_charge():
    """Investida dos cães: uma volta do galope, com as patas da frente e as de trás. Ela soa de novo
    enquanto o chefe corre (STRIDE_TICKS em enemies/boss.gd), como a corrida dos outros."""

    def paws(cutoff, level):
        flesh = 3.0 * low(high(noise(0.2), 45.0), cutoff) * attack_decay(0.2, 0.008, 0.03)
        nails = 0.3 * scrape(0.09, 1100.0, 600.0, 1.0, 70.0) * hump(0.09, 0.4)
        return level * mix(flesh, at(nails, 0.012))

    return finish(mix(paws(240.0, 1.0), at(paws(300.0, 0.6), 0.1)))


@recipe
def charge_legs():
    """Investida dos guardiões de gelo: o peso do bicho cai duas vezes por volta, e as pernas duras
    batem na pedra em volta dele, fora de compasso. Em compasso, soavam a rajada."""

    def leg(pitch, level):
        shell = struck([pitch * ratio for ratio in (1.0, 1.58, 2.37, 3.4)], 0.05, 0.0075, 0.55, 0.3)
        tip = band(noise(0.008), 2300.0, 0.7) * decay(0.008, 0.002)
        return level * mix(0.5 * shell, 0.45 * tip)

    def fall(level):
        chips = 0.3 * grains(0.06, 5, lambda: flake(1800.0, 4600.0))
        return level * mix(1.1 * weight(82.0, 640.0, 0.11, 0.02), at(chips, 0.006))

    steps = (
        (390.0, 1.0, 0.0),
        (505.0, 0.7, 0.017),
        (585.0, 0.55, 0.064),
        (430.0, 0.85, 0.131),
        (540.0, 0.6, 0.151),
        (640.0, 0.45, 0.204),
    )
    legs = mix(*(at(leg(pitch, level), when) for pitch, level, when in steps))
    return finish(crush(mix(1.15 * legs, fall(1.0), at(fall(0.8), 0.133)), 1.2))


def hop(pitch, level, skid):
    """A estaca do espantalho pisa na tábua: a madeira bate, o peso cai atrás dela, e a ponta escorrega
    um palmo (skid)."""
    knock = mix(0.75 * wood(pitch, 0.13, 0.022), 0.8 * weight(0.56 * pitch, 640.0, 0.12, 0.02))
    slip = low(scrape(0.09, 820.0, 560.0, 1.1, 46.0), 2800.0) * attack_decay(0.09, 0.012, 0.022)
    return level * mix(knock, at(skid * slip / np.max(np.abs(slip)), 0.006))


@recipe
def charge_stake():
    """Investida do espantalho, aos saltos: a estaca bate no assoalho duas vezes por volta, nos quadros
    em que pisa, e o fogo que o vento deita sopra no alto de cada salto."""
    seconds = 0.38
    hops = mix(at(hop(152.0, 0.8, 0.6), 0.045), at(hop(171.0, 0.65, 0.55), 0.178))
    fire = low(high(noise(seconds), 220.0), 1500.0) * shudder(seconds, 24.0, 0.5)
    gusts = curve(
        seconds, (0.0, 0.2), (0.12, 0.4), (0.3, 1.0), (0.48, 0.4), (0.66, 1.0), (0.85, 0.3), (1.0, 0.0)
    )
    return finish(crush(mix(hops, 0.3 * fire / np.max(np.abs(fire)) * gusts), 1.1))


@recipe
def charge_boots():
    """Investida do Rei de Ferro: dois passos por volta, nos quadros em que a bota pisa. Em cada um
    batem o calcanhar e a ponta, e a malha sacode."""

    def boot(pitch, level):
        heel = mix(1.3 * weight(58.0, 520.0, 0.16, 0.03), 0.5 * iron(pitch, 0.14, 0.019))
        toe = mix(0.5 * weight(80.0, 900.0, 0.08, 0.012), 0.38 * iron(pitch * 1.5, 0.1, 0.014))
        return level * mix(heel, at(toe, 0.034), at(0.3 * mail(0.07, 7), 0.02))

    return finish(crush(mix(at(boot(168.0, 1.0), 0.026), at(boot(190.0, 0.85), 0.159)), 1.4))


def wound(cut_from, cut_to, steel, deep, late, peak):
    """Golpe que fere o chefe: a pancada dos inimigos comuns num corpo maior, com o corte da lâmina
    à frente. Curto e com pouco ruído: repetido na velocidade da espada, um estalo longo soa a tiro."""
    cut = 0.65 * band(noise(0.1), ramp(cut_from, cut_to, 0.1), 1.5) * attack_decay(0.1, 0.009, 0.024)
    ring = 0.13 * bell(steel, 0.16, 0.045, ((1.0, 1.0), (1.5, 0.7), (2.13, 0.4)))
    body = mix(thud(deep, 0.35 * deep, 0.18, 0.04), 0.3 * thud(2.0 * deep, 0.7 * deep, 0.11, 0.02))
    return finish(mix(cut, ring, at(0.85 * body, late)), peak)


@recipe
def boss_hit():
    """Três tomadas que se revezam (TAKES em audio/sfx.gd): esta, uma mais funda e uma mais clara. O
    pico de cada uma deixa as três com a mesma força no ouvido."""
    return wound(6200.0, 1700.0, 2350.0, 214.0, 0.012, 0.765)


@recipe
def boss_hit_2():
    return wound(5200.0, 1450.0, 2090.0, 188.0, 0.01, 0.89)


@recipe
def boss_hit_3():
    return wound(7100.0, 2200.0, 2637.0, 246.0, 0.014, 0.85)


@recipe
def shell_break():
    """Casca de gelo grosso que se parte: a rachadura corre, os pedaços caem, e poucas lascas
    tinem."""

    def crack(cutoff):
        return low(high(noise(0.05), 700.0), cutoff) * decay(0.05, 0.008)

    falls = (
        (1250.0, 0.9, 0.07),
        (980.0, 1.0, 0.15),
        (1430.0, 0.6, 0.23),
        (1120.0, 0.7, 0.31),
        (1600.0, 0.35, 0.42),
    )
    cracks = mix(crack(5200.0), at(0.8 * crack(4200.0), 0.024), at(0.6 * crack(4800.0), 0.06))
    lumps = mix(*(at(ice_lump(pitch, level), when) for pitch, level, when in falls))
    chips = 0.9 * grains(0.6, 26, lambda: flake(1500.0, 4600.0), 1.7)
    tinks = ((2650.0, 0.16, 0.1), (3480.0, 0.13, 0.19), (3010.0, 0.1, 0.34))
    rings = mix(*(at(level * ping(pitch, 0.1, 0.014), when) for pitch, level, when in tinks))
    return finish(crush(mix(1.3 * cracks, lumps, chips, rings), 1.2))


@recipe
def armor_break():
    """Casca de pedra que se parte: a rachadura corre, e os pedaços grandes caem e rolam."""

    def crack(cutoff):
        return low(high(noise(0.05), 450.0), cutoff) * decay(0.05, 0.009)

    def slab(cutoff, pitch):
        stone = low(high(noise(0.14), 130.0), cutoff) * decay(0.14, 0.018)
        return mix(1.8 * stone, 0.7 * weight(pitch, 700.0, 0.14, 0.024), 0.2 * click(0.003, 2000.0))

    falls = (
        (1300.0, 92.0, 0.1, 0.75),
        (850.0, 74.0, 0.19, 1.0),
        (1500.0, 104.0, 0.3, 0.55),
        (1000.0, 82.0, 0.41, 0.7),
        (1350.0, 98.0, 0.56, 0.35),
    )
    cracks = mix(crack(2800.0), at(0.7 * crack(2200.0), 0.03), at(0.5 * crack(2500.0), 0.07))
    slabs = mix(*(at(level * slab(cutoff, pitch), time) for cutoff, pitch, time, level in falls))
    rolling = 0.8 * low(stones(0.9, 26, 380.0, 1700.0, 1.3), 3200.0)
    return finish(crush(mix(1.2 * cracks, 0.8 * weight(70.0, 600.0, 0.3, 0.05), slabs, rolling), 1.1))


@recipe
def shell_regrow():
    """Casca de gelo que se refaz: por um segundo a geada corre estalando e agulhas de gelo
    crescem, e no fim dele, com a casca de volta, o gelo grosso fecha."""

    def needle(pitch, level):
        body = struck((pitch, 2.14 * pitch, 3.31 * pitch), 0.07, 0.01, 0.4, 0.4)
        return level * mix(0.5 * body, 0.5 * high(noise(0.004), 2500.0) * decay(0.004, 0.001))

    def crunch(cutoff):
        return low(high(noise(0.06), 400.0), cutoff) * decay(0.06, 0.011)

    frost = 1.5 * grains(1.0, 80, lambda: flake(1200.0, 4200.0), 0.7) * ramp(0.4, 1.0, 1.0)
    strain = 0.7 * creak(1.0, 14.0, 46.0, (700.0, 1500.0, 2800.0), 6.0) * ramp(0.25, 1.0, 1.0)
    steps = (
        (0.12, 1480.0),
        (0.33, 1660.0),
        (0.5, 1870.0),
        (0.64, 2090.0),
        (0.76, 2350.0),
        (0.86, 2640.0),
        (0.94, 2960.0),
    )
    needles = mix(*(at(needle(pitch, 0.35 + 0.35 * when), when) for when, pitch in steps))
    close = 2.2 * mix(crunch(4200.0), at(0.8 * crunch(2800.0), 0.02), at(0.6 * crunch(3400.0), 0.045))
    body = 2.4 * low(high(noise(0.2), 110.0), 560.0) * decay(0.2, 0.026)
    lock = mix(close, body, 0.5 * needle(1980.0, 1.0))
    return finish(mix(frost, strain * tail(samples(1.0)), needles, at(lock, 1.0)))


@recipe
def stone_regrow():
    """Casca de pedra que se refaz: por um segundo os cacos tremem e três lajes se arrastam, e
    no fim dele, com a casca de volta, a última trava (_regrow_lead em enemies/boss.gd)."""

    def chip():
        return (
            band(noise(0.024), _rng.uniform(600.0, 2000.0), 1.2) * decay(0.024, 0.005) * _rng.random() ** 1.5
        )

    def slide(seconds, center, push):
        rumble = 1.5 * low(noise(seconds), center * 0.45, 1.2)
        scratch = 0.45 * band(noise(seconds), ramp(center, center * 1.35, seconds))
        return push * mix(rumble, scratch, 0.6 * grains(seconds, 5, chip)) * hump(seconds, 0.7)

    def slab(cutoff, seconds, half_life):
        stone = 1.5 * low(high(noise(seconds), 110.0), cutoff) * decay(seconds, half_life)
        return mix(stone, 0.5 * weight(cutoff / 6.0, cutoff, seconds, half_life), 0.25 * click(0.003, 2200.0))

    tremble = 1.5 * grains(1.0, 60, chip, 0.75) * ramp(0.6, 1.0, 1.0)
    ground = 1.6 * low(high(noise(1.0), 60.0), 210.0) * ramp(0.2, 0.8, 1.0)
    steps = ((0.28, 0.3, 520.0, 0.45), (0.53, 0.27, 760.0, 0.6), (0.74, 0.28, 610.0, 0.85))
    slides = mix(*(at(slide(seconds, center, push), time) for time, seconds, center, push in steps))
    knocks = mix(at(0.7 * slab(820.0, 0.09, 0.012), 0.54), at(0.85 * slab(980.0, 0.09, 0.012), 0.76))
    settle = 0.4 * rubble(0.5, 11, 0.08, 300.0, 1500.0)
    lock = mix(weight(68.0, 760.0, 0.36, 0.05), 0.9 * slab(1500.0, 0.12, 0.014), at(settle, 0.04))
    return finish(crush(mix(tremble, ground, slides, knocks, at(1.25 * lock, 1.0)), 1.2))


@recipe
def armor_forge():
    """Armadura do Rei de Ferro que se refaz: as placas voltam uma a uma, o metal pega fogo e
    fica chiando."""

    def plate(frequency):
        body = mix(0.8 * iron(frequency, 0.2, 0.017), 1.1 * weight(105.0, 1500.0, 0.09, 0.014))
        return mix(body, 0.3 * click(0.003, 2600.0))

    def spit():
        return band(noise(0.012), _rng.uniform(1300.0, 3200.0)) * decay(0.012, 0.003) * _rng.random() ** 1.5

    plates = ((0.0, 262.0, 0.5), (0.15, 311.0, 0.6), (0.23, 247.0, 0.7), (0.34, 353.0, 0.8))
    hits = mix(*(at(level * plate(frequency), time) for time, frequency, level in plates))
    lock = mix(1.1 * iron(203.0, 0.9, 0.09), weight(72.0, 700.0, 0.3, 0.045), 0.3 * clang(1180.0, 0.4, 0.045))
    heat = 0.55 * flame(1.1, 0.3, 0.2, 0.12, 1.4)
    sizzle = 0.4 * low(high(noise(1.5), 2100.0), 7000.0) * attack_decay(1.5, 0.12, 0.28)
    built = echo(mix(hits, at(lock, 0.42), at(heat, 0.2)), 0.11, 0.3, 0.18, 2)
    return finish(mix(built, at(mix(sizzle, 0.45 * grains(1.4, 16, spit, 1.6)), 0.46)))


@recipe
def armor_cool():
    """Brasa que se apaga: o chiado cai devagar, e o ferro que encolhe estala cada vez mais fraco
    e mais espaçado."""

    def tick(frequency):
        shell = struck([frequency * ratio for ratio in (1.0, 1.43, 2.17, 2.71, 3.6)], 0.07, 0.008, 0.25, 0.2)
        snap = band(noise(0.02), frequency * 1.7, 1.5) * decay(0.02, 0.003)
        return mix(0.6 * shell, 0.7 * snap, 0.7 * weight(180.0, 900.0, 0.03, 0.006))

    ticks = (
        (0.05, 1370.0, 0.9),
        (0.11, 1910.0, 0.5),
        (0.2, 1120.0, 0.75),
        (0.33, 1690.0, 0.35),
        (0.38, 1240.0, 0.55),
        (0.6, 1530.0, 0.4),
        (0.93, 1080.0, 0.28),
    )
    steam = 0.8 * low(high(noise(1.3), 1600.0), 5200.0) * attack_decay(1.3, 0.06, 0.2)
    settle = 0.55 * weight(82.0, 500.0, 0.2, 0.035)
    snaps = mix(*(at(0.8 * level * tick(frequency), time) for time, frequency, level in ticks))
    return finish(mix(settle, steam, snaps))


@recipe
def boss_die():
    """Queda do chefe: três estouros, nos ticks em que enemies/boss_fall.gd os desenha, o último
    maior, e o que sobra dele caindo."""
    parts = mix(
        0.6 * blast(86.0, 0.7, 0.12),
        at(0.65 * blast(72.0, 0.7, 0.12), 0.32),
        at(blast(54.0, 1.2, 0.21), 0.7),
    )
    pieces = 0.55 * stones(1.0, 20, 240.0, 1500.0, 1.4)
    return finish(echo(mix(parts, at(pieces, 0.8)), 0.12, 0.3, 0.2, 3))


@recipe
def relic():
    notes = (783.99, 987.77, 1174.66, 1567.98, 1975.53)
    melody = mix(*(at(bell(f, 0.9, 0.3), i * 0.09) for i, f in enumerate(notes)))

    def sparkle():
        return ping(_rng.uniform(3000.0, 7000.0), 0.08, 0.02) * 0.35

    return finish(echo(mix(melody, grains(1.1, 18, sparkle, 1.0)), 0.13, 0.45, 0.35, 4))


@recipe
def relic_leap():
    """A relíquia que salta da cabeça do Giorgino para a porta da dungeon vencida: um tom que sobe com
    o voo e um brilho a cada três ticks, os mesmos do desenho (world/overworld/relic_leap.gd)."""
    rise = tone(ramp(520.0, 1180.0, 0.5), 0.5, "triangle") * hump(0.5, 0.3)

    def spark():
        return ping(_rng.uniform(2600.0, 5200.0), 0.07, 0.016)

    trail = mix(*(at((0.4 + 0.05 * i) * spark(), 0.05 * i) for i in range(11)))
    return finish(mix(0.5 * low(rise, 2400.0), 0.5 * trail))


def gem(frequency, seconds, half_life):
    """Pedra preciosa batida: vidro grosso e claro."""
    glass = bell(frequency, seconds, half_life, ((1.0, 1.0), (2.32, 0.4), (4.25, 0.22), (6.63, 0.1)))
    return mix(glass, 0.3 * bell(frequency * 1.004, seconds, half_life * 1.2, ((1.0, 1.0),)))


@recipe
def medal_gold():
    """A relíquia bate no medalhão de pedra, que vira ouro: a pancada do cunho com a quinta e, logo
    depois, a oitava aberta, no ré em que o mundo toca, e os brilhos do aro que se abre."""

    def glint():
        return 0.2 * ping(_rng.uniform(2600.0, 5200.0), 0.08, 0.02)

    stamp = mix(0.9 * weight(128.0, 1000.0, 0.16, 0.026), 0.45 * burst(0.04, 2600.0, 0.007))
    fifth = 0.55 * gem(880.0, 0.4, 0.08)
    octave = mix(
        0.8 * gem(1174.66, 1.0, 0.24),
        0.45 * gem(1479.98, 0.9, 0.2),
        0.35 * tone(587.33, 0.9) * decay(0.9, 0.24),
    )
    ring = low(mix(fifth, at(octave, 0.1)), 5200.0)
    return finish(echo(mix(stamp, ring, at(grains(0.5, 12, glint, 1.4), 0.12)), 0.12, 0.42, 0.3, 4))


@recipe
def save():
    """Pedra de salvamento: um arpejo curto que sobe, com um brilho por cima."""
    notes = (659.25, 783.99, 987.77, 1318.5)
    melody = mix(*(at(0.8 * bell(f, 0.6, 0.2), i * 0.08) for i, f in enumerate(notes)))
    shimmer = tone(ramp(2000.0, 4000.0, 0.5), 0.5) * hump(0.5, 0.3) * 0.15
    return finish(echo(mix(melody, shimmer), 0.12, 0.4, 0.3, 3))


@recipe
def switch_press():
    """Interruptor afundando: a laje cede e encosta no fundo."""
    slab = mix(weight(88.0, 1200.0, 0.14, 0.02), 0.6 * burst(0.03, 2800.0, 0.005))
    return finish(mix(0.45 * slab, at(slab, 0.035), at(0.25 * iron(330.0, 0.12, 0.018), 0.035)))


@recipe
def block_drag():
    """Bloco pesado arrastado no chão de pedra: ronco grave de atrito com
    estalos de pedra raspando. Toca em sequência enquanto o bloco anda,
    pedido de Marcelo em 2026-11-08."""
    seconds = 0.22
    rumble = low(noise(seconds), 260.0, 1.2) * hump(seconds, 0.4) * 1.4
    grind = band(noise(seconds), 900.0, 2.0) * hump(seconds, 0.5) * 0.35
    grit = 0.5 * crackle(seconds, 9, 700.0, 2400.0)
    return finish(mix(rumble, grind, grit), 0.7)


@recipe
def switch_release():
    """Interruptor voltando: a mesma laje, mais leve, para cima."""
    slab = mix(weight(118.0, 1500.0, 0.1, 0.014), 0.5 * burst(0.025, 3200.0, 0.004))
    return finish(mix(0.7 * slab, at(0.35 * slab, 0.04)))


# Menus --------------------------------------------------------------------------


@recipe
def menu_move():
    return finish(mix(tone(1800.0, 0.05) * decay(0.05, 0.01), 0.3 * click(0.002, 5000.0)))


@recipe
def menu_confirm():
    first = bell(880.0, 0.12, 0.04, ((1.0, 1.0), (2.0, 0.25)))
    second = bell(1318.5, 0.2, 0.06, ((1.0, 1.0), (2.0, 0.25)))
    return finish(mix(first, at(second, 0.06)))


@recipe
def menu_close():
    """O contrário de menu_confirm: as duas notas descem, mais fundas."""
    first = bell(1174.7, 0.1, 0.035, ((1.0, 1.0), (2.0, 0.25)))
    second = bell(784.0, 0.18, 0.05, ((1.0, 1.0), (2.0, 0.25)))
    return finish(mix(0.8 * first, at(second, 0.06)))


# Saída -------------------------------------------------------------------------


def render(name):
    global _rng
    _rng = np.random.default_rng(zlib.crc32(name.encode()))
    return RECIPES[name]()


def write_wav(path, signal):
    data = (np.clip(signal, -1.0, 1.0) * 32767.0).astype("<i2")
    with wave.open(str(path), "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(SR)
        file.writeframes(data.tobytes())


def main(arguments):
    if arguments[:1] == ["--reel"]:
        gap = np.zeros(samples(0.5))
        reel = np.concatenate([np.concatenate([render(name), gap]) for name in RECIPES])
        write_wav(Path(arguments[1]), reel)
        print("\n".join(RECIPES))
        return 0
    names = arguments or list(RECIPES)
    OUT.mkdir(parents=True, exist_ok=True)
    for name in names:
        if name not in RECIPES:
            print(f"som desconhecido: {name}")
            return 1
        write_wav(OUT / f"{name}.wav", render(name))
        print(f"{name}.wav")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
