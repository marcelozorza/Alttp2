"""Paleta mestra do Giorgino.

Cada material tem uma rampa do escuro ao claro. A matiz anda junto com a luz:
a sombra puxa para o azul e o violeta, e a luz puxa para o amarelo. É isso que
faz desenhos diferentes parecerem banhados pela mesma luz. Todo desenho usa só
estas cores, e tools/check_art.py recusa qualquer outra.
"""

INK = "#120d18"

RAMPS = {
    # Personagens e objetos.
    "fur": ["#4d4664", "#7d7596", "#aca4c0", "#d5cedd", "#f1ebec", "#fffdf6"],
    "coat": ["#140f18", "#211a24", "#322730", "#4b3639", "#70493b", "#996440"],
    "nose": ["#120d18", "#1d1722", "#3a3242", "#6e6680"],
    "pink": ["#5a1c46", "#8f2f5f", "#c94d7d", "#ec7c9b", "#fbb4bd", "#ffe0dc"],
    "steel": ["#232843", "#3e4a70", "#66779e", "#97abc9", "#c9d9ea", "#f6fcff"],
    "iron": ["#17151f", "#282736", "#403f54", "#5d5f7a", "#8386a1", "#b2b7cb"],
    "cement": ["#1e1c23", "#36343b", "#525057", "#717073", "#939192", "#b4b1ad", "#d4d1ca"],
    "gold": ["#4a2320", "#80431f", "#b97322", "#e6a531", "#fbd45e", "#fff4b8"],
    "wood": ["#2a1822", "#45272a", "#6b3f33", "#965f3c", "#be8a50", "#e2b77b", "#f6deab"],
    "red": ["#360f28", "#651633", "#9e2439", "#d43d40", "#f27057", "#ffae86"],
    "wine": ["#260c1f", "#3f142a", "#5e1830", "#7c2a3c", "#a04b4e", "#c97f6f"],
    "fire": ["#611a2b", "#a92c22", "#e5571d", "#ff942a", "#ffcf52", "#fff5b4"],
    "blue_fire": ["#1b1f5c", "#2b3fa8", "#3a78e0", "#5cb8f5", "#a5e8ff", "#f0ffff"],
    "green": ["#0e2632", "#143c3b", "#1f5c40", "#378243", "#62ab4a", "#9ed05a", "#d9ee88"],
    "teal": ["#0f2a3f", "#15505c", "#1f7f7c", "#3cb09a", "#7edabb", "#cdf7dc"],
    "blue": ["#141a42", "#1d2f70", "#2a53a8", "#3f84d8", "#6fbaf1", "#b4e4ff", "#ecfbff"],
    "frost": ["#3a7bd0", "#5399e0", "#74b7ef", "#97d0f8", "#bde5fd", "#e0f5ff", "#ffffff"],
    "ice": ["#1f3a72", "#33629f", "#5a93c8", "#8bc0e4", "#bfe2f5", "#ecfaff"],
    # O gelo dos bichos: do sulco fundo pula para a crista branca. Os tons do meio são os do
    # lago e da neve da geleira, e com eles o corpo sumia no chão.
    "rime": ["#182450", "#1f3a72", "#38599c", "#cee0f0", "#ecfaff", "#ffffff"],
    "purple": ["#1b1036", "#321d5b", "#52338c", "#7c53bd", "#aa83e2", "#d9bcfb"],
    # O buraco negro: do escuro do meio à luz que gira em volta dele.
    "void": [INK, "#1b1036", "#321d5b", "#52338c", "#7c53bd", "#aa83e2", "#d9bcfb", "#ffffff"],
    "magenta": ["#3c0f45", "#6d1a6e", "#a92c9c", "#dd55c6", "#f796e4", "#ffd4f4"],
    "orange": ["#4a1a24", "#7d2f28", "#b5522d", "#de8037", "#f7b159", "#ffdf9b"],
    # O laranja do guizo e das estacas dele, em brasa: longe do ouro e do fogo, que há em
    # toda sala, e do vermelho da porta trancada.
    "ember": ["#4a1a24", "#7d2f28", "#b5522d", "#e5571d", "#ff942a", "#ffae86"],
    "tan": ["#3f2430", "#69403a", "#97694a", "#c1965f", "#dfbf85", "#f6e3b6"],
    "brown": ["#221420", "#3a2228", "#573530", "#7b4e39", "#a37249", "#c99a64"],
    "bone": ["#4b3f52", "#80706f", "#b5a48c", "#dccfab", "#f5edcf", "#fffbec"],
    "marrow": ["#432640", "#7f4866", "#b8748d", "#dfa9a6", "#fff0cf", "#fffdf0"],
    "paper": ["#4a2c2a", "#7c5136", "#a67b50", "#c29c6c", "#d4b485", "#e2c89d", "#edd9b4"],
    "slate": ["#181b2e", "#282f4a", "#3e486a", "#5b688b", "#8290ac", "#b2bfd0"],
    "leaf_dry": ["#3a2420", "#6a4526", "#9d702c", "#cfa03b", "#f0cd5f", "#fdf0a8"],
    "clay": ["#2d1d28", "#452d33", "#62433f", "#81604e", "#a08164", "#bfa480", "#dcc7a2"],
    # Cenário: chão, topo de parede e face de parede de cada tema.
    "stone_floor": ["#1d2036", "#2a2f49", "#3a415e", "#4c5573", "#606b89", "#7985a1", "#98a4bb"],
    # A parede das salas de pedra é de um cinza quente, para se separar da ardósia do chão.
    # stone_wall segue no mundo e nos móveis.
    "stone_brick": ["#141527", "#20223a", "#38364e", "#675f62", "#857d7d", "#a9a19e", "#d3ccc6"],
    "stone_wall": ["#141527", "#20223a", "#30334f", "#454a69", "#606786", "#838ca7", "#aeb8cb"],
    "castle_floor": ["#241f3a", "#342e51", "#474069", "#5c5582", "#736d9a", "#8f8bb3", "#b2b0cd"],
    "castle_wall": ["#1c1230", "#2d1e4a", "#432f67", "#5d4586", "#7c62a6", "#a088c3", "#c9b6df"],
    "ice_floor": ["#24406f", "#37608f", "#5283b0", "#74a5cb", "#9bc5de", "#c2dfee", "#e6f5fa"],
    "ice_wall": ["#182450", "#253c77", "#38599c", "#547fbe", "#7ba7d8", "#abcfec", "#def3fb"],
    # O chão das ruínas é quase cinza, e o verde fica para a parede. moss_floor segue nas
    # peças de pedra delas: o mosaico, as colunas e os ídolos.
    "moss_slab": ["#1b2227", "#2b3435", "#414a48", "#555f59", "#6c7568", "#8c937c", "#b4b698"],
    "moss_floor": ["#1f2c30", "#2f3f3f", "#43564f", "#5c6f60", "#7a8a74", "#9ca68c", "#c1c6a9"],
    "moss_wall": ["#14211f", "#1f332b", "#304a37", "#476544", "#658455", "#8ba56c", "#b8c98d"],
    "kennel_floor": ["#241a23", "#3c3034", "#5b4a45", "#79665a", "#998473", "#bba88d", "#dbccad"],
    "kennel_wall": ["#23131f", "#3a1f2a", "#572f34", "#784640", "#9b6550", "#be8a67", "#deb38a"],
    "windmill_floor": ["#33221f", "#50352a", "#725036", "#957046", "#b7925b", "#d4b479", "#ecd6a2"],
    "windmill_wall": ["#2c2028", "#4a3738", "#6f5649", "#977a5f", "#bda27c", "#dcc9a2", "#f4e9cb"],
    "sky": ["#2a53a8", "#3265ba", "#3f7ccd", "#5a9be0", "#84bdf0", "#b2dcfa", "#daf0fe", "#f8fdff"],
    "sky_floor": ["#33406c", "#4d5f8f", "#6d83ae", "#90a8c9", "#b4cade", "#d5e4ee", "#f3fafb"],
    "sky_wall": ["#262f5e", "#3c4a85", "#586da9", "#7c95c8", "#a5bcdf", "#cee0f0", "#f4fbff"],
    # As salas da torre: mármore de dois azuis quase iguais e, na parede, a pedra clara da
    # fachada, de sombra azul. sky_floor e sky_wall seguem nas peças, no mundo e no pé das ilhas.
    "sky_marble": ["#33406c", "#4d5f8f", "#6d83ae", "#7b91b9", "#94aaca", "#bccfe0", "#ecf4f8"],
    "sky_stone": ["#262f5e", "#3c4a85", "#8089b2", "#b0b7cb", "#c7ccd8", "#dee0e3", "#f0efe9"],
    # Na mina, terra fria e escura embaixo de rocha ocre. mine_floor e mine_wall seguem na
    # terra e na pedra do mundo, dos objetos e da toupeira.
    "mine_earth": ["#1c141c", "#30252c", "#45383d", "#524243", "#64514d", "#80695e", "#a38b77"],
    "mine_rock": ["#1e1319", "#3a2422", "#593a2d", "#7e573c", "#a27850", "#c29c6a", "#dfc38f"],
    "mine_floor": ["#21171f", "#33232a", "#4a3435", "#644a41", "#80634f", "#9d8064", "#bba181"],
    "mine_wall": ["#1a1119", "#2b1c24", "#412b30", "#5b3f3c", "#77574a", "#96755c", "#b89a78"],
    "keep_floor": ["#17151f", "#252431", "#383747", "#4e4d61", "#68677c", "#86869a", "#ababb9"],
    "keep_wall": ["#180d1b", "#2b1529", "#442037", "#632f45", "#854655", "#a86a6d", "#cb988f"],
    "grass": ["#123038", "#1a4a43", "#276849", "#3d8a4c", "#5fa950", "#8dc75c", "#c3e27a"],
    "dirt": ["#3e2a34", "#5f4240", "#85614e", "#aa835f", "#c9a677", "#e3c899", "#f6e6c0"],
    "water": ["#152750", "#1c3f78", "#25609f", "#3488c2", "#56b1dc", "#93d9ee", "#dcf8fb"],
    # A água parada embaixo das ruínas, quase breu. Com a tinta do contorno no meio, que é roxa,
    # as manchas dela pareciam camuflagem.
    "sump": ["#0b1116", "#0e1a1f", "#12262a", "#1a3638", "#2a4f4b"],
}

BLACK = "#08060c"
WHITE = "#ffffff"
COLORS = sorted({c for ramp in RAMPS.values() for c in ramp} | {INK, BLACK, WHITE})


def rgb(color):
    value = color.lstrip("#")
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))


def ramp(name):
    """A rampa como lista de cores RGB."""
    return [rgb(c) for c in RAMPS[name]]
