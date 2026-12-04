"""Paleta mestra do Giorgino: todas as cores que um desenho de art/source pode
usar. A cor do contorno é a do Giorgino, e as rampas têm de 3 a 6 tons, do
escuro ao claro. tools/check_art.py recusa cor fora desta lista.

Direção de 2026-11-10: 8-bit revisitado. Poucas cores por desenho, tons
chapados, contorno firme e formas grandes.
"""

RAMPS = {
    # Tinta do contorno e os pretos do Giorgino.
    "ink": ["#0e0b0d", "#1e181e", "#2a2329"],
    # Pedra fria, do quase preto ao quase branco. O #8b8aa8 é o piso claro do
    # castelo, perto do escuro (pedido de Marcelo em 2026-11-11).
    "stone": ["#1b1926", "#262335", "#3a3750", "#55526f", "#7c7b99", "#8b8aa8", "#a9aac2", "#d6d8e6"],
    # Meios-tons de 2026-12-04, para o acabamento de GBA dos cenários das
    # dungeons: manchas e sombras suaves pedem tons vizinhos.
    "stone_mid": ["#2f2c42", "#433f5a", "#615e7c", "#6d6a89", "#9a9ab5", "#bfc0d4"],
    "earth_mid": ["#744c38", "#a26e45", "#cfa268", "#e8c98e", "#f9ecc4"],
    "red_mid": ["#7c1d34", "#ba2e3b"],
    "yellow_mid": ["#b87a18"],
    "green_mid": ["#183f33", "#27703f", "#44a148"],
    "blue_mid": ["#203070", "#305cba", "#52a0e8"],
    "frost_mid": ["#7094c6", "#9dbbe1", "#cfe0f4"],
    "purple_mid": ["#3f2468", "#6e44b0"],
    # Ardósia azulada do chão da dungeon de pedra, lilás fosco das paredes do
    # castelo e oliva das paredes das ruínas: tons menos vivos que as rampas
    # de cima, para a parede não brigar com os personagens.
    "slate": ["#3a4259", "#465068", "#566079", "#66718b", "#77839c", "#8a95ad"],
    "lilac": ["#211a33", "#2d2440", "#40335c", "#574779", "#6f5d96", "#8b79b3", "#a999cc"],
    "olive": ["#1c2619", "#27331f", "#36472c", "#4a5f3a", "#63794b", "#7f9560", "#a0b47c"],
    # Pedra cinza-esverdeada do chão das ruínas, para conversar com o oliva.
    "ruin": ["#59625e", "#6a736e", "#7d8680", "#909891", "#a3aaa2"],
    # Brancos e cinzas do pelo do Giorgino.
    "fur": ["#8d8798", "#c7c1cf", "#f4f1ea", "#ffffff"],
    "earth": ["#3b2530", "#5c4232", "#8a5a3c", "#b9824e", "#ddb277", "#f3dfa6"],
    "red": ["#5e1830", "#9c2338", "#d83a3f", "#f0705c"],
    "pink": ["#d9578a", "#e49aa4", "#f9cfd0"],
    # Gosma do lobo.
    "magenta": ["#7a1a78", "#c038b8", "#ee7fe0"],
    "orange": ["#c85a1e", "#f08c2e"],
    "yellow": ["#d99a1c", "#f7c53a", "#fff1a8"],
    "green": ["#12332f", "#1f5a3a", "#2f8a45", "#59b84c", "#a4dc5a", "#dff29a"],
    "teal": ["#1b5e63", "#2aa198", "#7fe0c8"],
    "blue": ["#141a3c", "#1a2452", "#27409a", "#3b7bdc", "#6cc3f2", "#c6efff"],
    # Gelo fosco do chão da geleira, menos vivo que o azul.
    "frost": ["#5a7fb5", "#86a9d6", "#b4cdec"],
    "purple": ["#1f1238", "#2e1a4f", "#55308f", "#8a59d0", "#c3a0f0"],
}

COLORS = [color for ramp in RAMPS.values() for color in ramp]


def rgb(color):
    value = color.lstrip("#")
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))


def _lab(color):
    r, g, b = (c / 255.0 for c in rgb(color))

    def lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = lin(r), lin(g), lin(b)
    x = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047
    y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883

    def f(t):
        return t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116

    return (116 * f(y) - 16, 500 * (f(x) - f(y)), 200 * (f(y) - f(z)))


_LAB = {color: _lab(color) for color in COLORS}


def nearest(color):
    """Cor da paleta mestra mais próxima de uma cor qualquer, a olho humano."""
    color = color.lower()
    if color in _LAB:
        return color
    lab = _lab(color)
    return min(COLORS, key=lambda c: sum((a - b) ** 2 for a, b in zip(lab, _LAB[c])))
