"""As beiras de um buraco que não são a do norte (masonry.hole_pieces): a face dos lados e a
do sul, e as lascas da borda. É a regra das paredes das salas, virada para baixo: a câmera
olha do meio, então cada face começa na borda, escurece para dentro e encontra a vizinha
numa diagonal. Só com a do norte, o buraco parecia um quadro deitado no chão.

Tudo aqui fica dentro da casa do buraco, menos as lascas, que são rasas: a borda em que se cai
continua na divisa das casas.
"""

import numpy as np
from scipy import ndimage

from . import palette
from .ground import T, Rng, noise
from .masonry import colored
from .sides import face

# Quanto aparece da face de um lado e da do sul, e quantos tons cada uma fica abaixo da do
# norte. A do oeste dá as costas para a luz.
SIDE, NEAR = 18, 12
DROPS = {"w": 1, "e": 0, "s": 1}
# A borda da face, na luz, e a força da sombra no vinco com a do norte.
CREST = {"w": (3, 1), "e": (4, 2), "s": (2, 1)}
CREASE = ((0.05, 120), (0.12, 64))
# As peças que o abismo tem, na ordem de pieces: ele não tem a face funda. E a luz da nebulosa
# no pé delas, em pixels: a inteira e a pontilhada.
ENDLESS = (0, 1, 2, 3, 4, 7, 10, 11, 12, 13, 14)
UNDERLIGHT = (4, 7)
# As lascas de cada lado da borda: quantas versões, e a fundura e a largura delas, em pixels.
CHIPS, BITE, WIDE = 2, 5, (9, 17)


def _fallen(index, away, seed, side, glow, ramp):
    """A face que some no escuro. away é a fundura de cada ponto, de 0 na borda a 1."""
    grain = noise(index.shape, (12, 3) if side in "we" else (3, 12), seed)
    index = index - DROPS[side] - np.maximum(0, away * 4.6 + grain * 1.4 - 1.0).astype(int)
    image = colored(np.maximum(index, 0), ramp)
    if glow:
        lit = (index < 2) & (away > 0.45)
        image[lit, :3] = np.array(palette.ramp(glow), np.uint8)[np.maximum(index[lit], 0)]
    image[index < 0] = 0
    return image


def underlit(image, glow, along):
    """O pé de uma face que dá para o abismo, que se repete no eixo along: a luz que sobe dele
    pega a ponta de uma pedra ou outra, e o que ficou solto no meio do escuro some."""
    solid = np.concatenate([image[..., 3] > 0] * 3, along)
    parts, _count = ndimage.label(solid)
    border = parts[0] if along else parts[:, [0, -1]]
    solid &= np.isin(parts, border[border > 0])
    away = ndimage.distance_transform_edt(np.pad(solid, 1, mode="edge"))[1:-1, 1:-1]
    size = image.shape[along]
    solid, away = (np.take(part, range(size, 2 * size), along) for part in (solid, away))
    y, x = np.mgrid[0 : image.shape[0], 0 : image.shape[1]]
    lit = (away > 1) & ((away <= UNDERLIGHT[0]) | ((away <= UNDERLIGHT[1]) & ((x + y) % 2 == 0)))
    lit &= noise(solid.shape, (4, 14) if along else (14, 3), 5) > 0.42
    out, tones = image.copy(), np.array(palette.ramp(glow), np.uint8)
    for tone in (1, 0):
        out[lit & (image[..., :3] == tones[tone]).all(-1), :3] = tones[tone + 1]
    out[~solid] = 0
    return out


def _flank(spec, seed, side, glow, endless):
    """A face de um lado, quatro casas de comprido, com a borda na coluna 0."""
    # A parede do oeste do buraco se vê como a parede de uma sala com chão a leste dela.
    index = face(spec, seed, "e" if side == "w" else "w", SIDE)
    index = np.minimum(index if side == "w" else index[:, ::-1], 6)
    index[:, 0] = index[:, 2]
    away = np.broadcast_to((np.arange(SIDE) + 0.5) / SIDE, index.shape)
    image = _fallen(index, away, seed + 5, side, glow, spec["w"])
    image = underlit(image, glow, 0) if endless else image
    for column, tone in enumerate(CREST[side]):
        image[:, column] = (*palette.ramp(spec["w"])[tone], 255)
    return image


def _near(spec, seed, glow, endless):
    """A face do sul, que é a mais escura: a luz vem de trás dela."""
    index = np.minimum(face(spec, seed, "n", NEAR), 6)[::-1]
    index[0] = index[2]
    away = np.broadcast_to((np.arange(NEAR)[:, None] + 0.5) / NEAR, index.shape)
    image = _fallen(index, away, seed + 7, "s", glow, spec["w"])
    image = underlit(image, glow, 1) if endless else image
    for row, tone in enumerate(CREST["s"]):
        image[row] = (*palette.ramp(spec["w"])[tone], 255)
    return image[::-1]


def _creased(image, own, other):
    """Corta a face onde a vizinha é mais alta, com a sombra do vinco dos dois lados."""
    out = image.copy()
    out[own >= other] = 0
    for reach, alpha in CREASE[::-1]:
        out[(own >= other) & (own - other < reach)] = (*palette.rgb(palette.INK), alpha)
        near = (own < other) & (other - own < reach) & (out[..., 3] > 0)
        out[near, :3] = (out[near, :3] * 0.7).astype(np.uint8)
    return out


def _snap(image, ramp, glow):
    """De volta às cores das rampas, depois da sombra do vinco."""
    colors = np.array(palette.ramp(ramp) + (palette.ramp(glow) if glow else []) + [palette.rgb(palette.INK)], int)
    solid = image[..., 3] == 255
    near = ((image[solid][:, None, :3].astype(int) - colors) ** 2).sum(-1).argmin(-1)
    image[solid, :3] = colors[near]
    return image


def _chip(ramp, seed, side):
    """Um pedaço que caiu da borda do piso, no meio de um lado da casa: o corte escuro, com a
    quina clara embaixo."""
    rng = Rng(seed)
    image = np.zeros((T, T, 4), np.uint8)
    colors = palette.ramp(ramp)
    long = rng.randint(*WIDE)
    start = rng.randint(6, T - 6 - long)
    # A pedra parte torta: funda de um lado, com um degrau no meio, e rasa do outro.
    deep = np.linspace(BITE, 1.4, long) + np.repeat(rng.uniform(-1.2, 1.2, long // 4 + 1), 4)[:long]
    deep = np.clip(np.round(deep), 1, BITE).astype(int)[:: rng.choice([-1, 1])]
    for along, reach in zip(range(start, start + long), deep):
        for at in range(reach + 1):
            tone = colors[1 if side == "n" else 4] if at == reach else palette.rgb(palette.INK)
            spot = {"n": (T - 1 - at, along), "s": (at, along), "w": (along, T - 1 - at), "e": (along, at)}[side]
            image[spot] = (*tone, 255)
    return image


def pieces(spec, seed, glow=None, endless=False):
    """As casas das beiras, na ordem de TileAtlas.BRINKS. As dos lados trazem a do oeste na
    esquerda da casa e a do leste na direita. endless é o abismo."""
    ramp = spec["w"]
    flanks = {side: _flank(spec, seed + turn, side, glow, endless) for turn, side in enumerate("we")}
    near = _near(spec, seed + 2, glow, endless)

    def pair(cut):
        """Junta numa casa a peça dos dois lados. cut recebe a face e corta o que não é dela."""
        image = np.zeros((T, T, 4), np.uint8)
        for side, flank in flanks.items():
            piece = _snap(cut(flank), ramp, glow)
            image[:, : SIDE if side == "w" else -SIDE - 1 : 1 if side == "w" else -1] = piece
        return image

    y, x = np.mgrid[0:T, 0:SIDE] + 0.5
    across = x / SIDE
    straight = [pair(lambda flank, phase=phase: flank[phase * T : (phase + 1) * T]) for phase in range(4)]
    corners = [pair(lambda flank, far=far, at=at: _creased(flank[at * T : (at + 1) * T], across, (y + at * T) / far)) for far, at in ((T, 0), (2 * T, 0), (2 * T, 1))]
    foot = pair(lambda flank: _creased(flank[:T], across, (T - y) / NEAR))
    # Onde o piso faz quina para dentro do buraco, a face do lado acaba na diagonal, e a do
    # norte da casa vizinha segue até ela.
    bends = [pair(lambda flank, far=far, at=at: _bend(flank, across, (y + at * T) / far, ramp)) for far, at in ((T, 0), (2 * T, 0), (2 * T, 1))]
    south = []
    for phase in range(4):
        image = np.zeros((T, T, 4), np.uint8)
        image[-NEAR:] = near[:, phase * T : (phase + 1) * T]
        south.append(image)
    chips = [_chip(spec["f"], seed + 11 + i * 7 + turn, side) for turn, side in enumerate("nesw") for i in range(CHIPS)]
    return straight + corners + bends + [foot] + south + chips


def _bend(flank, across, down, ramp):
    """A quina do piso para dentro do buraco: do lado de fora da diagonal, a face do lado, e do
    lado de dentro, a do norte, um tom mais clara que ela."""
    out = flank[:T].copy()
    north = across < down
    away = np.clip(down, 0, 1)
    # No ritmo em que a face do norte some, para as duas acabarem juntas. Longe dela some
    # antes, para a face acabar em ponta e não num bloco.
    index = np.maximum(-1, 3 - (away * 6.0 + across * north).astype(int))
    face_of = colored(np.maximum(index, 0), ramp)
    face_of[index < 0] = 0
    out[north] = face_of[north]
    edge = north & (down - across < 0.06) & (index > 0)
    out[edge] = (*palette.ramp(ramp)[3], 255)
    out[down >= 1] = 0
    return out
