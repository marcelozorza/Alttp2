"""Confere os dados de um capítulo sem abrir o Godot.

Lê o arquivo de dados em GDScript (MAP, BLOCKS, ITEMS, GOAL, GOAL_TOOLS e, se
houver, STARTING_TOOLS, as ferramentas com que o personagem chega, e ROOMS, as
salas de tamanho livre, em casas), confere a geometria das salas e repete as regras
de alcance do jogo para garantir que o capítulo é vencível em qualquer ordem
de abrir as portas trancadas e que nenhuma combinação de ferramentas e portas
abertas prende o jogador num lugar sem volta.

As regras de alcance são as do jogo: parede rachada passa com a bomba, gelo
passa com a chama ou a chama forte, gelo grosso só com a chama forte, porta
trancada passa depois de aberta com uma chave pequena, porta do chefe passa
com a chave grande, a face de degrau passa de baixo para cima só com a mola e
de cima para baixo sempre, e a face do degrau duplo, de baixo para cima, só
com a mola forte. Um baú conta como alcançado se alguma casa vizinha for
alcançada.

Também confere a leitura visual que o jogo não impõe: todo bloqueio de porta
fica uma casa para dentro da sala, o gelo grosso tem duas casas de fundo, e as
alturas fecham. O chão tem três níveis, "." o comum, ":" o alto e "^" o mais
alto. Casas vizinhas sem uma face de degrau entre elas precisam estar no
mesmo nível, o degrau sobe um nível e o degrau duplo sobe dois. Nenhum bloqueio dá em
parede, e nenhuma casa de chão fica sozinha entre buracos (2026-12-25).

Na sala do guizo, com a barreira azul fechada ou com a laranja, cada pedaço
de chão precisa de uma saída ou de um guizo ao lado (2026-12-24).

Quem anda durante o pulo passa por cima de duas casas de buraco com a mola, e
de três com a mola forte, no vento também. A lógica não conta com isso para
abrir caminho, mas quem chega assim a um lugar também precisa ter volta dele
(2026-12-24).

O buraco (",", 2026-12-04) fica num nível de chão: ele entra na conta das
alturas como o chão, então só liga regiões do mesmo nível. As casas de
buraco formam regiões próprias, que se atravessam com as orelhas de voo
(EARS). Uma linha reta de casas de buraco entre uma casa de chão e uma estaca
("+", sólida, da guia retrátil) também se atravessa com a guia (LEASH), só
na direção da estaca, chegando ao chão em volta dela. É a única ferramenta que
passa por cima do gradil ("‡"), além do frisbee.

O caixote com osso ("c", 2026-12-26) conta como parede. Ele fica num canto, com chão
livre dos outros lados, para não estreitar uma passagem nem encostar em nada que se use,
e há no máximo um por sala.

O buraco negro ("`", 2026-12-27) forma regiões próprias, em que só se entra com as
Orelhas x2 (STRONG_EARS): ele suga quem pula, quem voa com as orelhas comuns e quem
a guia puxa. A muralha de ferro passa com a Bomba x3 (HEAVY_BOMB), e o gelo eterno,
sempre com pelo menos 2 por 2 casas, com o Fogo x3 (FIERCE_FIRE).

A grade verde de tempo passa com a placa da sala alcançada, a pé, ou, com o
frisbee (BOOMERANG), de uma casa de chão alcançada na mesma linha
ou coluna da placa, a até BONE_REACH casas, por cima de buraco e chão
(2026-12-05): o frisbee liga a placa de longe.

A escadaria ("≡", 2026-12-24) é chão: liga os dois níveis de uma face de degrau
sem ferramenta. A escada entre andares ("①" a "⑨") tem duas pontas, e a casa ao pé
de uma leva à casa ao pé da outra. O buraco que leva ao andar de baixo ("▽") forma
regiões próprias em que sempre se entra. De cada casa dele se cai na casa do andar
de baixo que DROPS diz, sem volta, e só com as orelhas se sai dele voando.

O buraco com gradil ("‡", 2026-12-26) é parede para tudo, até para a chama, menos para o
frisbee, que sobe por cima dele.

SLOT_TOOLS, se houver, dá ferramentas que uma vaga exige além da regra do
tipo dela, quando a geometria da sala pede mais do que o tipo diz: as
tochas que só o puxão da guia deixa acender a tempo (2026-12-05).

Como no NES, que guardava o mapa em blocos e não em pixels, a lógica não anda
casa por casa. As casas livres ligadas entre si viram uma região, e cada
bloqueio vira uma região própria. A lógica anda pelo grafo dessas regiões.
Para conferir o próprio grafo, o alcance também é calculado casa por casa, e
os dois precisam dar o mesmo resultado em todas as combinações.

A mesma lógica existe dentro do jogo, em progression/chapter_logic.gd, para
o gerador de seeds. Qualquer mudança nas regras precisa ser feita nos dois, e
o teste de fumaça imprime as esferas de cada capítulo para comparar com as
daqui.

Uso: python3 tools/check_chapter.py world/chapter_one/chapter_one_data.gd
     python3 tools/check_chapter.py world/tutorial/tutorial_data.gd
"""

import heapq
import itertools
import math
import re
import sys
from collections import Counter

ROOM_W, ROOM_H = 20, 10
LOCATIONS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
SLOTS = "123456789abdefghjklnopqrtv"


def legend_actors():
    """Caracteres de ator do mapa e, à parte, os de inimigo, lidos de
    progression/map_legend.gd, a única tabela de letra do mapa para cena."""
    import os
    path = os.path.join(os.path.dirname(__file__), "..", "progression", "map_legend.gd")
    with open(path, encoding="utf-8") as legend:
        text = legend.read()
    found = re.findall(r'^\t"(.)": (?:"res|\[)', text, re.M)
    found += re.findall(r'^const [A-Z_]+ := "(.)"$', text, re.M)
    enemies = re.search(r"const ENEMIES := \{(.*?)\n\}", text, re.S).group(1)
    return "".join(found), re.findall(r'^\t"(.)":', enemies, re.M)


ACTORS, ENEMIES = legend_actors()
# Placa de mensagem e ponto de chegada das levas da arena.
MESSAGE = "?"
SPAWN = "_"
FLOORS = ".:^"
LEVELS = {".": 0, ":": 1, "^": 2}
STEPS = [(0, -1), (0, 1), (-1, 0), (1, 0)]
SLANTS = [(-1, -1), (1, -1), (-1, 1), (1, 1)]
UP, DOWN = (0, -1), (0, 1)
# A ordem de Item.Id em items/item.gd.
ITEM_IDS = ["NONE", "BOMB", "FIRE", "SPRING", "STRONG_FIRE", "STRONG_SPRING", "HEART", "KEY", "BOSS_KEY", "STRONG_BOMB", "STRONG_SWORD", "BOOMERANG", "FAN", "EARS", "LEASH", "STRONG_EARS", "FIERCE_FIRE", "HEAVY_BOMB", "FIERCE_SWORD"]
PERMANENT = ["BOMB", "FIRE", "SPRING", "STRONG_FIRE", "STRONG_SPRING", "BOSS_KEY", "STRONG_BOMB", "STRONG_SWORD", "BOOMERANG", "FAN", "EARS", "LEASH", "STRONG_EARS", "FIERCE_FIRE", "HEAVY_BOMB", "FIERCE_SWORD"]
BLOCK_TYPES = ["CRACKED", "ICE", "LEDGE", "LOCKED", "BOSS_DOOR", "THICK_ICE", "TALL_LEDGE", "GATE", "BOARDED"]
# Portas de mecanismo (mechanics/). Nelas o mesmo caractere serve a vários
# bloqueios separados, um por grupo de casas vizinhas, como ChapterMap.SHARED.
MECH_TYPES = ["SHUTTER", "BARRIER", "BARRIER_ALT", "TORCH_DOOR", "TIMED_GATE"]
BLOCK_TYPES += MECH_TYPES
# Bloqueios dos itens novos de 2026-12-04, na ordem de ChapterMap.Block.
BLOCK_TYPES += ["FIRE_WALL", "PINWHEEL_DOOR", "EYE_DOOR", "IRON_WALL", "ETERNAL_ICE"]
# A porta do guizo roxo (frisbee) também é porta de mecanismo.
MECH_TYPES += ["EYE_DOOR"]
# A porta do cata-vento também é porta de mecanismo: um caractere por sala.
MECH_TYPES += ["PINWHEEL_DOOR"]
# Portas de mecanismo que a sala resolve sozinha, sem ferramenta: a porta da
# arena e as barreiras do guizo. O chão de gelo entra como chão comum.
BARRIERS = ["BARRIER", "BARRIER_ALT"]
FREE_TYPES = ["SHUTTER"] + BARRIERS
CRYSTAL = "!"
# Até quantas casas a explosão da bomba forte alcança o guizo, e até quantas dele o jogador
# chega antes de a bomba estourar: essas, mais as 13 que se anda em 1,5 s de pavio no passo da
# espada carregada, o mais rápido, sem contar os tropeços.
BLAST_REACH = 2.5
FUSE_REACH = 15
# No lugar das placas de uma passagem, a troca do guizo de longe.
AFAR = "afar"
# Objeto que a sala de cada porta de mecanismo precisa ter.
ROOM_NEEDS = {
    "BARRIER": "!",
    "BARRIER_ALT": "!",
    "TORCH_DOOR": "/",
    "TIMED_GATE": ";",
    "PINWHEEL_DOOR": "✱",
    "EYE_DOOR": "◎",
}
# Portas que abrem de vez com os objetos da sala ligados: as ferramentas que servem para
# ligá-los e o alcance delas, em casas.
TRIGGER_TOOLS = {
    "EYE_DOOR": (("BOOMERANG",), 6),
    "PINWHEEL_DOOR": (("FAN",), 4),
    "TORCH_DOOR": (("FIRE", "STRONG_FIRE"), 7),
}
PLATE = ";"
# Casas livres entre a entrada de uma sala e o que machuca, contando a da entrada.
CLEAR_AHEAD = 3
# Chão que machuca (2027-01-01): espinheiro ou cama de pregos. Anda-se por cima perdendo vida, e a
# conta o trata como chão. Cada grupo de casas vizinhas é um retângulo, com um desenho só.
HURT = "ж"
# Buraco no chão e estaca da guia retrátil (2026-12-04).
HOLE = ","
BLACK_HOLE = "`"
# Buraco que leva ao andar de baixo, escadaria e escada entre andares (2026-12-24).
DROP = "▽"
# O maior vão, em casas, que um voo das orelhas precisa cruzar. O tempo inteiro dá para 18, e a
# folga é de quem hesita ou faz curva.
FLIGHT_GAP = 13
# O mesmo por cima do buraco negro, em que as Orelhas x2 andam a 0,65 da velocidade do voo: o
# tempo inteiro dá para 11.
PULLED_GAP = 8
# Buraco com um gradil de lanças na beira (2026-12-26): parede para tudo, menos para o
# frisbee e o puxão da guia, que passam por cima. No mapa já lido, a casa é um buraco comum
# em m.railed.
RAILED = "‡"
STAIRWAY = "≡"
STAIRWELLS = "①②③④⑤⑥⑦⑧⑨"
PITS = HOLE + BLACK_HOLE + DROP
STAKE = "+"
# Caixote com um osso (2026-12-26). Um golpe o quebra, mas a conta o trata como parede.
CRATE = "c"
# Pilar do gorila (2026-12-27). Sobe-se nele, e a conta o trata como parede.
PERCH = "Π"
SOLID = "# " + STAKE + CRATE + PERCH + STAIRWELLS
# Alcance da guia retrátil, em casas.
LEASH_REACH = 7
# Alcance do frisbee, em casas (items/boomerang.gd, 192 px).
BONE_REACH = 6
# Alcance da bola de fogo, em casas (240 px), que para na tocha.
FLAME_REACH = 7
TORCH = "/"
# Objetos de pé em que o frisbee bate e volta, antes de chegar à placa.
BONE_STOPS = "!◎⇒⇐⇑⇓✱"
# Tudo que fica de pé no chão e não deixa passar: a tocha apara o fogo, mas o
# frisbee passa por cima dela.
STANDING = BONE_STOPS + "/"
# Buraco no vento de um ventilador (2026-12-04, dungeon 7): as orelhas de voo
# não vencem o vento, então essas casas formam regiões próprias, que nada
# atravessa. Só o puxão da guia passa por cima delas.
WINDY = ",~"
# Ventiladores (progression/map_legend.gd) e a direção do vento de cada um.
FANS = {"⇒": (1, 0), "⇐": (-1, 0), "⇑": (0, -1), "⇓": (0, 1)}
# Alcance do vento em casas (progression/fan_wind.gd).
WIND_REACH = 7
# A tela e a barra do HUD, que cobre o alto dela, em casas (stage/stage.gd e
# world/camera_follow.gd), e quanto duas pontas de uma escada podem ficar uma da outra, em partes
# da tela, quando não estão do mesmo lado dela.
SCREEN = (20.0, 11.25)
SCREEN_BAR = 1.25
SAME_REGION = 1 / 3
# As salas das bancadas são abertas de propósito, para o teste passar por fora das portas.
BENCHES = "tools/bench/"
LEDGES = {"LEDGE": 1, "TALL_LEDGE": 2}
# Quanto o Giorgino anda durante um pulo, em casas: 180 px por segundo (air_speed, em
# player/player.gd), por 0,5 s com a mola e 0,65 s com a mola forte (player/leap.gd).
LEAPS = {"SPRING": 90 / 32, "STRONG_SPRING": 117 / 32}


def bit(name):
    return 1 << ITEM_IDS.index(name)


# Os graus de cada ferramenta que melhora, do primeiro ao último, como em items/item.gd.
GRADES = [
    ["BOMB", "STRONG_BOMB", "HEAVY_BOMB"],
    ["FIRE", "STRONG_FIRE", "FIERCE_FIRE"],
    ["SPRING", "STRONG_SPRING"],
    ["EARS", "STRONG_EARS"],
    ["STRONG_SWORD", "FIERCE_SWORD"],
]


def grades_of(item):
    return next((grades for grades in GRADES if item in grades), [item])


def collect(tools, item):
    """Ferramentas depois de ganhar o item, progressivo como em items/item.gd: ele vale o
    primeiro grau que ainda falta, seja qual for o que está no baú."""
    missing = [grade for grade in grades_of(item) if not tools & bit(grade)]
    return tools | bit(missing[0] if missing else item)


def parse(path):
    text = open(path, encoding="utf-8").read()
    map_block = re.search(r"const MAP := \[(.*?)\n\]", text, re.S).group(1)
    rows = re.findall(r'^\t"(.*)",$', map_block, re.M)
    blocks = dict(re.findall(r'"(\w)": ChapterMap\.Block\.(\w+)', text))
    items_block = re.search(r"const ITEMS := \{(.*?)\n\}", text, re.S).group(1)
    items = dict(re.findall(r'"(\w)": Item\.Id\.(\w+)', items_block))
    goal = re.search(r'const GOAL := "(.)"', text).group(1)
    # As listas podem ocupar várias linhas, como o gdformat as quebra.
    goal_tools = re.search(r"const GOAL_TOOLS := \[(.*?)\]", text, re.S).group(1)
    goal_mask = 0
    for name in re.findall(r"Item\.Id\.(\w+)", goal_tools):
        goal_mask |= bit(name)
    starting = 0
    found = re.search(r"const STARTING_TOOLS := \[(.*?)\]", text, re.S)
    if found:
        for name in re.findall(r"Item\.Id\.(\w+)", found.group(1)):
            starting |= bit(name)
    rooms = []
    found = re.search(r"const ROOMS := \[(.*?)\n\]", text, re.S)
    if found:
        for match in re.findall(r"Rect2i\((\d+), (\d+), (\d+), (\d+)\)", found.group(1)):
            rooms.append(tuple(int(v) for v in match))
    drops = {}
    found = re.search(r"const DROPS := \{(.*?)\}", text, re.S)
    if found:
        pair = r"Vector2i\((-?\d+), (-?\d+)\)"
        for match in re.findall(pair + ": " + pair, found.group(1)):
            x, y, dx, dy = (int(v) for v in match)
            drops[x, y] = (dx, dy)
    ways_down = []
    found = re.search(r"const WAYS_DOWN := \[(.*?)\]", text, re.S)
    if found:
        for x, y in re.findall(r"Vector2i\((\d+), (\d+)\)", found.group(1)):
            ways_down.append((int(x), int(y)))
    slot_tools = {}
    found = re.search(r"const SLOT_TOOLS := \{(.*?)\n\}", text, re.S)
    if found:
        for slot, names in re.findall(r'"(\w)": \[(.*?)\]', found.group(1), re.S):
            slot_tools[slot] = sum(bit(n) for n in re.findall(r"Item\.Id\.(\w+)", names))
    one_crystal = bool(re.search(r"^const ONE_CRYSTAL := true$", text, re.M))
    m = Map(rows, blocks, starting, rooms, slot_tools, drops, one_crystal)
    return m, items, goal, goal_mask, ways_down


class Map:
    def __init__(
        self, rows, blocks, starting=0, rooms=(), slot_tools=None, drops=None, one_crystal=False
    ):
        self.railed = {(x, y) for y, row in enumerate(rows) for x, c in enumerate(row) if c == RAILED}
        self.rows = [row.replace(RAILED, HOLE) for row in rows]
        self.blocks = blocks
        self.slot_tools = slot_tools or {}
        self.starting = starting
        self.rooms = list(rooms)
        self.drops = drops or {}
        self.one_crystal = one_crystal
        # O guizo também troca com o jogador longe dele, por uma bomba deixada ao lado, até
        # onde se anda antes de ela estourar (find_flips). Vale nas contas de quem pode ficar
        # preso, e não nas do que a dungeon garante.
        self.flips_afar = False
        self.room_by_cell = {
            (x + dx, y + dy): (x, y, w, h)
            for x, y, w, h in self.rooms
            for dy in range(h)
            for dx in range(w)
        }
        self.height = len(rows)
        self.width = max(len(r) for r in rows)
        self.locked = sorted(s for s, t in blocks.items() if t == "LOCKED")
        self.gates = sorted(s for s, t in blocks.items() if t == "GATE")
        self.windy = self.find_windy_holes()
        self.build_graph()

    def find_windy_holes(self):
        """Casas de buraco na faixa de vento de um ventilador, com a regra de
        progression/fan_wind.gd: a linha dele, até a parede ou WIND_REACH casas, e, com
        outro igual a duas casas, a linha do meio também."""
        windy = set()
        for character, (dx, dy) in FANS.items():
            for x, y in self.cells_of(character):
                lanes = [(0, 0)]
                for sx, sy in ((-dy, dx), (dy, -dx)):
                    beside, beyond = ((x + sx * k, y + sy * k) for k in (1, 2))
                    if self.tile(beside) != character and self.tile(beyond) == character:
                        lanes.append((sx, sy))
                reach = next((k for k in range(1, WIND_REACH + 1)
                              if self.tile((x + dx * k, y + dy * k)) == "#"),
                             WIND_REACH + 1)
                for lx, ly in lanes:
                    for k in range(1, reach):
                        cell = (x + lx + dx * k, y + ly + dy * k)
                        if self.tile(cell) == HOLE:
                            windy.add(cell)
        return windy

    def room_of_cell(self, cell):
        """Sala da casa, como (x, y, w, h) em casas: a de ROOMS ou a tela dela."""
        if cell in self.room_by_cell:
            return self.room_by_cell[cell]
        return (cell[0] // ROOM_W * ROOM_W, cell[1] // ROOM_H * ROOM_H, ROOM_W, ROOM_H)

    def all_rooms(self):
        """As salas que têm alguma coisa, na ordem de leitura."""
        return list(dict.fromkeys(
            self.room_of_cell((x, y))
            for y, row in enumerate(self.rows)
            for x, character in enumerate(row)
            if character != " "
        ))

    def groups_of(self, character):
        """Grupos de casas vizinhas com o mesmo caractere."""
        groups, seen = [], set()
        for first in self.cells_of(character):
            if first in seen:
                continue
            group, seen = [first], seen | {first}
            for x, y in group:
                for dx, dy in STEPS:
                    cell = (x + dx, y + dy)
                    if cell not in seen and self.tile(cell) == character:
                        seen.add(cell)
                        group.append(cell)
            groups.append(group)
        return groups

    def landing_of(self, cell):
        """Onde cai quem entra num buraco que leva ao andar de baixo."""
        dx, dy = self.drops.get(self.room_of_cell(cell)[:2], (0, 0))
        return (cell[0] + dx, cell[1] + dy)

    def cells_of(self, character):
        return [(x, y) for y, row in enumerate(self.rows) for x, c in enumerate(row) if c == character]

    def tile(self, cell):
        x, y = cell
        if y < 0 or y >= self.height or x < 0 or x >= len(self.rows[y]):
            return " "
        return self.rows[y][x]

    def find(self, character):
        for y, row in enumerate(self.rows):
            x = row.find(character)
            if x >= 0:
                return (x, y)
        return None

    def block_at(self, cell):
        return self.blocks.get(self.tile(cell))

    def is_ledge(self, cell):
        return self.block_at(cell) in LEDGES

    def is_space(self, cell):
        character = self.tile(cell)
        if character in SOLID + LOCATIONS + STANDING or cell in self.railed:
            return False
        return not self.is_ledge(cell)

    def slot_of(self, cell):
        """Vaga da casa, ou "" no chão livre. O buraco conta como uma vaga
        própria, para as casas de buraco formarem regiões à parte."""
        character = self.tile(cell)
        if character == HOLE:
            return WINDY if cell in self.windy else HOLE
        return character if character in SLOTS or character in PITS else ""

    def can_enter_slot(self, slot, tools, opened, reached_nodes=None, open_gates=(), node=None):
        if slot == "":
            return True
        if slot == HOLE:
            return bool(tools & bit("EARS"))
        if slot == DROP:
            return True
        if slot == BLACK_HOLE:
            return bool(tools & bit("STRONG_EARS"))
        if slot == WINDY:
            # O buraco no vento só o puxão da guia passa.
            return False
        need = self.slot_tools.get(slot, 0)
        if tools & need != need:
            return False
        kind = self.blocks.get(slot)
        if kind == "GATE":
            # A grade abre de vez quando o jogador chega ao interruptor dela,
            # então ela passa, de qualquer lado, assim que a região do
            # interruptor é alcançada, ou se já foi aberta antes.
            if slot in open_gates:
                return True
            source = self.gate_source.get(slot)
            return reached_nodes is not None and source is not None and source in reached_nodes
        if kind == "CRACKED":
            return bool(tools & bit("BOMB"))
        if kind == "BOARDED":
            return bool(tools & bit("STRONG_BOMB"))
        if kind == "ICE":
            return bool(tools & (bit("FIRE") | bit("STRONG_FIRE")))
        if kind == "THICK_ICE":
            return bool(tools & bit("STRONG_FIRE"))
        if kind == "IRON_WALL":
            return bool(tools & bit("HEAVY_BOMB"))
        if kind == "ETERNAL_ICE":
            return bool(tools & bit("FIERCE_FIRE"))
        if kind == "LOCKED":
            return slot in opened
        if kind == "BOSS_DOOR":
            return bool(tools & bit("BOSS_KEY"))
        if kind in FREE_TYPES:
            return True
        if kind == "FIRE_WALL":
            return bool(tools & bit("FAN"))
        if kind in TRIGGER_TOOLS:
            # A porta do guizo roxo e a do cata-vento abrem de vez com todos os da sala
            # ligados, e cada um só liga de onde o frisbee ou o sopro o alcança. A das
            # tochas, com a chama ao alcance de uma delas (SLOT_TOOLS diz o resto).
            return node in open_gates or self.triggers_reached(node, reached_nodes, tools)
        if kind == "TIMED_GATE":
            # A grade verde abre com a placa da sala pisada: passa quando a
            # região de alguma placa da sala é alcançada.
            return self.plate_reached(node, reached_nodes, tools)
        return False

    def plate_reached(self, node, reached_nodes, tools=0):
        """Verdadeiro se a região de alguma placa da sala da grade verde já
        foi alcançada, ou, com o frisbee, a região de onde ele alcança a placa."""
        if reached_nodes is None:
            return False
        door = node % self.count
        if any(p in reached_nodes for p in self.plate_sources.get(door, ())):
            return True
        throws = self.plate_throws.get(door, ())
        return bool(tools & bit("BOOMERANG")) and any(t in reached_nodes for t in throws)

    def triggers_reached(self, node, reached_nodes, tools):
        """Verdadeiro se o que abre a porta já pôde ser ligado."""
        if reached_nodes is None:
            return False
        need, sources, struck = self.trigger_sources[node % self.count]
        if struck and all(source & reached_nodes for source in struck):
            return True
        return bool(tools & need) and all(source & reached_nodes for source in sources)

    def block_reaches(self, block, switch):
        """Se o bloco se empurra em linha reta até o interruptor: os dois na mesma linha
        ou coluna, com chão de verdade entre eles e atrás do bloco, de onde o Giorgino o
        empurra. Encostado na parede ou num buraco, ele não sai do lugar: a guia o puxava
        até 2026-12-27, quando Marcelo pediu que bloco só se empurre."""
        dx, dy = switch[0] - block[0], switch[1] - block[1]
        if (dx == 0) == (dy == 0):
            return False
        step = (dx // abs(dx) if dx else 0, dy // abs(dy) if dy else 0)
        cell = (block[0] - step[0], block[1] - step[1])
        while cell != switch:
            if cell != block and self.tile(cell) not in FLOORS:
                return False
            cell = (cell[0] + step[0], cell[1] + step[1])
        return True

    def step_target(self, cell, step):
        """Casa de chegada e a ferramenta que o passo exige, como bit, ou
        None. Uma face de degrau só se cruza na vertical: subir exige a mola,
        e no degrau duplo a mola forte. Descer é sempre livre."""
        nxt = (cell[0] + step[0], cell[1] + step[1])
        kind = self.block_at(nxt)
        if kind not in LEDGES:
            return (nxt, 0, ()) if self.is_space(nxt) else None
        if step not in (UP, DOWN):
            return None
        slot = self.tile(nxt)
        beyond = nxt
        while self.tile(beyond) == slot:
            beyond = (beyond[0] + step[0], beyond[1] + step[1])
        if not self.is_space(beyond):
            return None
        need = 0
        if step == UP:
            need = bit("STRONG_SPRING") if kind == "TALL_LEDGE" else bit("SPRING")
        return (beyond, need, ())

    # Grafo de regiões.

    def build_graph(self):
        self.node_of = {}
        self.node_slot = []
        for y, row in enumerate(self.rows):
            for x in range(len(row)):
                cell = (x, y)
                if not self.is_space(cell) or cell in self.node_of:
                    continue
                node = len(self.node_slot)
                slot = self.slot_of(cell)
                self.node_slot.append(slot)
                self.node_of[cell] = node
                frontier = [cell]
                while frontier:
                    c = frontier.pop()
                    for dx, dy in STEPS:
                        n = (c[0] + dx, c[1] + dy)
                        if n in self.node_of or not self.is_space(n):
                            continue
                        if self.slot_of(n) != slot:
                            continue
                        self.node_of[n] = node
                        frontier.append(n)
        self.find_gate_sources()
        self.find_plate_sources()
        self.find_trigger_sources()
        self.find_leash_pulls()
        self.find_stairs()
        self.find_leaps()
        edges = set()
        for cell, node in self.node_of.items():
            for target in self.targets(cell):
                to = self.node_of[target[0]]
                if to != node:
                    edges.add((node, to, target[1], target[2]))
        self.edges = sorted(edges)
        self.count = len(self.node_slot)
        self.home = self.node_of[self.find("@")]
        if self.one_crystal:
            self.split_by_crystal()
        self.location_nodes = {}
        for y, row in enumerate(self.rows):
            for x, character in enumerate(row):
                if character in LOCATIONS:
                    self.location_nodes[character] = [
                        self.node_of[(x + dx, y + dy)]
                        for dx, dy in STEPS
                        if (x + dx, y + dy) in self.node_of
                    ]

    # Com um guizo para a dungeon inteira (ONE_CRYSTAL), a barreira de uma sala
    # depende do golpe dado em outra. Cada região vale por duas, uma por estado do
    # guizo: a de número n é count + n com a azul fechada, como no começo, e
    # 2 * count + n com a laranja fechada. O número n sozinho só marca que alguma das
    # duas foi alcançada, para quem não depende do guizo: os baús, o alvo, os
    # interruptores e as placas.

    def split_by_crystal(self):
        """Reparte as regiões e as passagens pelos dois estados do guizo."""
        self.find_hits()
        self.find_flips()
        self.node_slot = self.node_slot * 3
        self.edges = sorted(self.in_both_states(self.edges) | self.hit_edges())
        self.leaps = self.in_both_states(self.leaps)
        self.home = self.in_state(self.home, 0)

    def in_state(self, node, state):
        return self.count * (1 + state) + node

    def in_both_states(self, edges):
        """As passagens, em cada estado do guizo em que o destino está aberto."""
        return {
            (self.in_state(node, state), self.in_state(to, state), need, gates)
            for node, to, need, gates in edges
            for state in (0, 1)
            if self.blocks.get(self.node_slot[to]) != BARRIERS[state]
        }

    def hit_edges(self):
        """Os golpes no guizo: quem está na região troca de estado."""
        return {
            (self.in_state(node, state), self.in_state(node, 1 - state), need, ())
            for node, need in {(self.node_of[c], n) for c, needs in self.hits.items() for n in needs}
            for state in (0, 1)
        }

    def find_flips(self):
        """De cada região, onde se deixa a bomba ao lado de um guizo e ainda se chega a ela antes
        de a bomba estourar."""
        self.flips = {}
        for crystal in self.cells_of(CRYSTAL):
            firm = (c for c in self.node_of if self.slot_of(c) not in (HOLE, WINDY, BLACK_HOLE, DROP))
            near = {c: math.dist(c, crystal) for c in firm}
            beside = {self.node_of[c] for c, far in near.items() if far <= BLAST_REACH}
            for node in {self.node_of[c] for c, far in near.items() if far <= FUSE_REACH}:
                self.flips.setdefault(node, set()).update(beside)

    def find_hits(self):
        """De onde se acerta um guizo, e com quê: da casa ao lado com a espada, e de
        longe, em linha reta na mesma sala, com o frisbee, que passa por cima das tochas e
        do gradil, ou com a chama, que para neles."""
        self.hits = {}
        for crystal in self.cells_of(CRYSTAL):
            room = self.room_of_cell(crystal)
            for dx, dy in STEPS:
                shielded = False
                for k in range(1, max(BONE_REACH, FLAME_REACH) + 1):
                    cell = (crystal[0] + dx * k, crystal[1] + dy * k)
                    if not self.is_open_to_disc(cell, room):
                        break
                    shielded = shielded or self.tile(cell) == TORCH or cell in self.railed
                    slot = self.slot_of(cell)
                    if slot in (HOLE, WINDY, BLACK_HOLE, DROP) or self.tile(cell) == TORCH:
                        continue
                    if slot:
                        break
                    needs = self.hits.setdefault(cell, set())
                    if k == 1:
                        needs.add(0)
                    if k <= BONE_REACH:
                        needs.add(bit("BOOMERANG"))
                    if k <= FLAME_REACH and not shielded:
                        needs.add(bit("FIRE"))

    def targets(self, cell):
        """Passos que saem da casa: os quatro vizinhos, a escada ao pé da qual ela
        está, a queda para o andar de baixo e, com a guia, o puxão até a estaca."""
        falling = self.tile(cell) == DROP
        found = []
        for step in STEPS:
            target = self.step_target(cell, step)
            if target is None:
                continue
            if falling and self.tile(target[0]) != DROP:
                # De cima do buraco só se sai voando.
                target = (target[0], target[1] | bit("EARS"), target[2])
            found.append(target)
        if falling and self.landing_of(cell) in self.node_of:
            found.append((self.landing_of(cell), 0, ()))
        found += self.stairs.get(cell, [])
        return found + self.leash_pulls.get(cell, [])

    def find_stairs(self):
        """Escadas entre andares: da casa ao pé de uma ponta à casa ao pé da outra."""
        self.stairs = {}
        for character in STAIRWELLS:
            groups = self.groups_of(character)
            if len(groups) != 2:
                continue
            for here, there in (groups, groups[::-1]):
                for cell, landing in zip(stair_foot(here), stair_foot(there)):
                    if landing in self.node_of:
                        self.stairs[cell] = [(landing, 0, ())]

    def find_leash_pulls(self):
        """Puxões da guia até uma estaca. A guia puxa o Giorgino em linha reta
        até a casa diante da estaca (items/leash.gd), que precisa ser chão,
        senão ele cai nela. Da estaca para fora: essa casa de chão e depois
        até LEASH_REACH casas de chão, buraco, também o de gradil, ou grade
        verde. Cada casa de chão dessa linha é de onde se lança. O puxão passa
        por cima dos buracos e pela grade verde aberta, e exige a guia. Com uma
        grade no caminho, guarda a grade, que passa com a placa da sala
        alcançada, e também o puxão que para nela fechada, na casa diante dela."""
        self.leash_pulls = {}
        for stake in self.cells_of(STAKE):
            for dx, dy in STEPS:
                landing = (stake[0] + dx, stake[1] + dy)
                if landing not in self.node_of or self.slot_of(landing):
                    continue
                gates = []
                stop = None
                for k in range(2, LEASH_REACH + 1):
                    cell = (stake[0] + dx * k, stake[1] + dy * k)
                    character = self.tile(cell)
                    if self.blocks.get(character) == "TIMED_GATE" and cell in self.node_of:
                        # Quem vem de fora para na casa logo depois da grade
                        # mais de fora, se ela estiver fechada.
                        stop = (cell[0] + dx, cell[1] + dy)
                        gates.append(self.node_of[cell])
                        continue
                    if character in (HOLE, DROP):
                        continue
                    if cell not in self.node_of or self.slot_of(cell):
                        break
                    pulls = self.leash_pulls.setdefault(cell, [])
                    pulls.append((landing, bit("LEASH"), tuple(sorted(set(gates)))))
                    if gates and stop != cell and stop in self.node_of and not self.slot_of(stop):
                        # Com a grade fechada, o puxão para na casa de chão
                        # diante dela, do lado de quem lançou.
                        pulls.append((stop, bit("LEASH"), ()))

    def find_leaps(self):
        """Pulos por cima de buraco, como passagens entre regiões: de cada casa de
        chão até as outras que ficam depois de buraco, comum ou no vento, a até
        LEAPS casas. O buraco negro suga quem pula."""
        self.leaps = set()
        for cell, node in self.node_of.items():
            if self.slot_of(cell) in (HOLE, WINDY, BLACK_HOLE, DROP):
                continue
            walked = {cell: 0.0}
            frontier = [(0.0, cell)]
            while frontier:
                walk, at = heapq.heappop(frontier)
                for step in STEPS + SLANTS:
                    to = (at[0] + step[0], at[1] + step[1])
                    corners = ((to[0], at[1]), (at[0], to[1]))
                    if to not in self.node_of or any(c not in self.node_of for c in corners):
                        continue
                    if self.slot_of(to) not in (HOLE, WINDY, DROP):
                        if at != cell and self.node_of[to] != node and self.slot_of(to) != BLACK_HOLE:
                            need = min(bit(t) for t, reach in LEAPS.items() if walk <= reach)
                            self.leaps.add((node, self.node_of[to], need, ()))
                        continue
                    length = walk + (step[0] ** 2 + step[1] ** 2) ** 0.5
                    if length <= max(LEAPS.values()) and length < walked.get(to, length + 1):
                        walked[to] = length
                        heapq.heappush(frontier, (length, to))

    def find_plate_sources(self):
        """Para cada grade verde, as regiões das placas da sala dela."""
        self.plate_sources = {}
        self.plate_throws = {}
        for node, slot in enumerate(self.node_slot):
            if self.blocks.get(slot) != "TIMED_GATE":
                continue
            cell = next(c for c, n in self.node_of.items() if n == node)
            room = self.room_of_cell(cell)
            plates = [p for p in self.cells_of(PLATE) if self.room_of_cell(p) == room]
            self.plate_sources[node] = {self.node_of[plate] for plate in plates}
            self.plate_throws[node] = {
                source for plate in plates for source in self.bone_sources(plate)
            }

    def find_trigger_sources(self):
        """Para cada porta do guizo roxo ou do cata-vento, as ferramentas que servem e, por
        objeto da sala dela, as regiões de onde ele se liga. As tochas contam como uma
        só, e basta uma delas na linha da chama. O guizo também se liga com a espada, da casa
        ao lado. A pira atrás de uma cerca se acende com ela abaixada, e o que abre a cerca
        está em SLOT_TOOLS."""
        self.trigger_sources = {}
        for node, slot in enumerate(self.node_slot):
            kind = self.blocks.get(slot)
            if kind not in TRIGGER_TOOLS:
                continue
            names, reach = TRIGGER_TOOLS[kind]
            cell = next(c for c, n in self.node_of.items() if n == node)
            room = self.room_of_cell(cell)
            triggers = [c for c in self.cells_of(ROOM_NEEDS[kind]) if self.room_of_cell(c) == room]
            sources = [self.line_sources(c, reach, kind == "TORCH_DOOR") for c in triggers]
            if kind == "TORCH_DOOR":
                sources = [set().union(*sources)]
            struck = [self.line_sources(c, 1) for c in triggers] if kind == "EYE_DOOR" else []
            self.trigger_sources[node] = (sum(bit(name) for name in names), sources, struck)

    def is_open_to_disc(self, cell, room):
        """Se o frisbee segue pela casa, sem contar os bloqueios: a parede e os objetos em que
        ele bate (BONE_STOPS) o param."""
        if self.room_of_cell(cell) != room or self.tile(cell) in BONE_STOPS:
            return False
        return cell in self.node_of or cell in self.railed or self.tile(cell) == TORCH

    def bone_sources(self, plate):
        """Regiões de onde o frisbee alcança a placa."""
        return self.line_sources(plate, BONE_REACH)

    def line_sources(self, target, reach, past_fences=False):
        """Regiões de onde o frisbee ou o sopro alcança uma casa: as casas de chão da
        mesma sala na linha ou na coluna dela, a até reach casas, com buraco ou chão no
        meio. Parede, bloqueio e os objetos em que o frisbee bate (BONE_STOPS)
        cortam a linha. A parede de fogo não, porque o próprio sopro a apaga. A cerca azul ou
        laranja, só com past_fences: abaixada, ela deixa passar a chama."""
        sources = set()
        room = self.room_of_cell(target)
        for dx, dy in STEPS:
            for k in range(1, reach + 1):
                cell = (target[0] + dx * k, target[1] + dy * k)
                if not self.is_open_to_disc(cell, room):
                    break
                slot = self.slot_of(cell)
                kind = self.blocks.get(slot)
                if slot in (HOLE, WINDY, BLACK_HOLE, DROP) or kind == "FIRE_WALL":
                    continue
                if past_fences and kind in BARRIERS:
                    continue
                if slot:
                    break
                if cell in self.node_of:
                    sources.add(self.node_of[cell])
        return sources

    def find_gate_sources(self):
        """Região do interruptor de cada grade: um interruptor na mesma sala, de
        preferência numa região vizinha da grade. Ele pode ficar numa plataforma
        cercada de buraco, aonde só se chega com a guia. Sem ele, a grade nunca
        abre."""
        self.gate_source = {}
        self.gate_switches = {}
        self.gate_cells = {}
        for slot in self.gates:
            cells = self.cells_of(slot)
            if not cells:
                continue
            self.gate_cells[slot] = cells
            room = self.room_of_cell(cells[0])
            neighbors = set()
            for cell in cells:
                for dx, dy in STEPS:
                    n = (cell[0] + dx, cell[1] + dy)
                    if n in self.node_of and self.tile(n) != slot:
                        neighbors.add(self.node_of[n])
            self.gate_switches[slot] = [
                s for s in self.cells_of("=") if self.room_of_cell(s) == room
            ]
            sources = [
                self.node_of[s] for s in self.gate_switches[slot] if s in self.node_of
            ]
            sources.sort(key=lambda node: node not in neighbors)
            if sources:
                self.gate_source[slot] = sources[0]

    def gates_open(self, gates, reached_nodes, tools=0):
        """As grades verdes no caminho de um puxão abrem: a placa de cada uma
        já foi alcançada."""
        return all(self.plate_reached(gate, reached_nodes, tools) for gate in gates)

    def can_pass(self, edge, tools, opened, reached, open_gates=()):
        if tools & edge[2] != edge[2]:
            return False
        if edge[3] is AFAR:
            return not self.flips[edge[0] % self.count].isdisjoint(reached)
        if not self.gates_open(edge[3], reached, tools):
            return False
        return self.can_enter_slot(self.node_slot[edge[1]], tools, opened, reached, open_gates, edge[1])

    def edges_out(self, node, leaping):
        """Passagens que saem da região, com as do pulo se leaping."""
        if not hasattr(self, "edges_from"):
            self.edges_from = {}
            self.leaps_from = {}
            for edge in self.edges:
                self.edges_from.setdefault(edge[0], []).append(edge)
            for edge in self.leaps:
                self.leaps_from.setdefault(edge[0], []).append(edge)
        out = self.edges_from.get(node, [])
        if self.flips_afar and node >= self.count and node % self.count in self.flips:
            state = node // self.count - 1
            out = out + [(node, self.in_state(node % self.count, 1 - state), bit("BOMB"), AFAR)]
        return out + self.leaps_from.get(node, []) if leaping else out

    def reachable_nodes(self, start, tools, opened, open_gates=(), stop=(), leaping=False):
        """Regiões alcançadas a partir de start. Uma passagem recusada fica
        guardada e é tentada de novo quando o alcance cresce, porque uma
        grade depende do que já foi alcançado. Com stop, a busca para assim
        que chega a uma região de stop. Com leaping, ele também pula buracos."""
        reached = {start, start % self.count}
        pending = list(self.edges_out(start, leaping))
        grew = start not in stop
        while grew:
            grew = False
            refused = []
            while pending:
                edge = pending.pop()
                if edge[1] in reached:
                    continue
                if not self.can_pass(edge, tools, opened, reached, open_gates):
                    refused.append(edge)
                    continue
                grew = True
                reached |= {edge[1], edge[1] % self.count}
                if edge[1] in stop:
                    return reached
                pending.extend(self.edges_out(edge[1], leaping))
            pending = refused
        return reached

    def open_gates_from(self, reached, tools):
        """O que já abriu de vez: as grades com a região do interruptor alcançada, e as
        regiões das portas do guizo roxo, do cata-vento e das tochas."""
        gates = {slot for slot in self.gates if self.gate_source.get(slot) in reached}
        doors = {n for n in self.trigger_sources if self.triggers_reached(n, reached, tools)}
        return gates | {n + k * self.count for n in doors for k in range(3)}

    def reachable_cells(self, start, tools, opened):
        """Alcance casa por casa, só para conferir o grafo. Uma grade cujo
        interruptor acaba de ser alcançado reabre a busca a partir das casas
        vizinhas dela."""
        # Cada casa vem com o estado do guizo, que só muda com ONE_CRYSTAL.
        reached = {(start, 0)}
        nodes = {self.node_of[start]}
        frontier = [(start, 0)]
        reopened = set()
        # O mapa não muda depois de montado, então os passos de cada casa se
        # calculam uma vez só. Era onde o I Castelo perdia mais de dois minutos.
        if not hasattr(self, "targets_of"):
            self.targets_of = {}
        targets_of = self.targets_of

        def reopen(gate, cells):
            """Volta à busca, uma vez por grade, nas casas já alcançadas em volta destas."""
            if gate in reopened:
                return
            reopened.add(gate)
            for (x, y), state in itertools.product(cells, (0, 1)):
                around = {((x + dx, y + dy), state) for dx, dy in STEPS}
                if ((x, y), state) not in reached:
                    frontier.extend(around & reached - set(frontier))

        while True:
            while frontier:
                cell, state = frontier.pop()
                hits = self.hits.get(cell, ()) if self.one_crystal else ()
                if (cell, 1 - state) not in reached and any(tools & n == n for n in hits):
                    reached.add((cell, 1 - state))
                    frontier.append((cell, 1 - state))
                found = targets_of.get(cell)
                if found is None:
                    found = targets_of[cell] = [
                        (*t, self.slot_of(t[0]), self.node_of.get(t[0])) for t in self.targets(cell)
                    ]
                for target in found:
                    if (target[0], state) in reached:
                        continue
                    if tools & target[1] != target[1]:
                        continue
                    if self.one_crystal and self.block_at(target[0]) == BARRIERS[state]:
                        continue
                    if target[2] and not self.gates_open(target[2], nodes, tools):
                        continue
                    if target[3] and not self.can_enter_slot(
                        target[3], tools, opened, nodes, (), target[4]
                    ):
                        continue
                    reached.add((target[0], state))
                    nodes.add(self.node_of[target[0]])
                    frontier.append((target[0], state))
            # Uma grade verde cuja placa acaba de ser alcançada reabre a
            # busca nas casas vizinhas dela.
            for node in self.plate_sources:
                if self.plate_reached(node, nodes, tools):
                    reopen(node, self.node_cells(node))
            for node in self.trigger_sources:
                if self.triggers_reached(node, nodes, tools):
                    reopen(node, self.node_cells(node))
            # Um puxão pela grade verde cuja placa acaba de ser alcançada
            # reabre a busca na casa de onde se lança.
            for (cell, pulls), state in itertools.product(self.leash_pulls.items(), (0, 1)):
                if (cell, state) not in reached or (cell, state) in frontier:
                    continue
                for target in pulls:
                    if (
                        target[2]
                        and (target[0], state) not in reached
                        and tools & target[1]
                        and self.gates_open(target[2], nodes, tools)
                    ):
                        frontier.append((cell, state))
                        break
            for slot in self.gates:
                if self.gate_source.get(slot) in nodes:
                    reopen(slot, self.gate_cells[slot])
            if not frontier:
                return {cell for cell, _ in reached}

    def node_cells(self, node):
        if not hasattr(self, "cells_by_node"):
            self.cells_by_node = {}
            for cell, index in self.node_of.items():
                self.cells_by_node.setdefault(index, []).append(cell)
        return self.cells_by_node[node]

    def settle(self, items, opened):
        """Abre tudo o que alcança com as portas dadas, ganha os itens e
        repete até não haver novidade. Devolve também a ordem em que os baús
        se tornam alcançáveis, em esferas."""
        start = self.home
        tools, keys, collected = self.starting, 0, set()
        order = []
        while True:
            reached = self.reachable_nodes(start, tools, opened)
            new = [
                loc
                for loc, nodes in sorted(self.location_nodes.items())
                if loc not in collected and any(n in reached for n in nodes)
            ]
            if not new:
                return reached, tools, keys, order
            order.append(new)
            collected.update(new)
            for location in new:
                item = items.get(location, "NONE")
                if item == "KEY":
                    keys += 1
                elif item in PERMANENT:
                    tools = collect(tools, item)

    def tools_within(self, items, nodes, tools):
        """As ferramentas de quem abre os baús ao alcance destas regiões."""
        for location, beside in sorted(self.location_nodes.items()):
            if items.get(location) in PERMANENT and any(n in nodes for n in beside):
                tools = collect(tools, items[location])
        return tools

    def doors_in_reach(self, reached, tools, opened):
        doors = []
        for edge in self.edges:
            slot = self.node_slot[edge[1]]
            if edge[0] not in reached or slot in doors or slot in opened:
                continue
            if self.blocks.get(slot) != "LOCKED":
                continue
            if tools & edge[2] != edge[2]:
                continue
            doors.append(slot)
        return doors

    def is_beatable(self, items, goal, goal_mask, stuck=None):
        """Vencível em qualquer ordem de abrir portas.

        Cada estado é o conjunto de portas já abertas. Num estado, o jogador
        abre todos os baús que alcança, porque abrir um baú nunca atrapalha, e
        depois pode gastar uma chave em qualquer porta trancada que alcança. O
        capítulo só vale se todo estado sem saída já tiver o alvo alcançado com
        as ferramentas exigidas. Em stuck, se dado, ficam as portas abertas do
        primeiro estado sem saída."""
        goal_node = self.node_of.get(self.find(goal))
        seen = set()
        stack = [frozenset()]
        while stack:
            opened = stack.pop()
            if opened in seen:
                continue
            seen.add(opened)
            reached, tools, keys, _ = self.settle(items, opened)
            doors = []
            if keys - len(opened) > 0:
                doors = self.doors_in_reach(reached, tools, opened)
            if not doors:
                if goal_node not in reached or tools & goal_mask != goal_mask:
                    if stuck is not None:
                        stuck.extend(sorted(opened))
                    return False
            for door in doors:
                stack.append(opened | {door})
        return True

    def sealed_corners(self, room, closed):
        """Uma casa de cada pedaço de chão da sala sem saída nem guizo ao
        lado, com as barreiras do tipo closed fechadas."""
        seen, corners = set(), []
        floor = [c for c in self.node_of if not self.slot_of(c) and self.room_of_cell(c) == room]
        for start in sorted(floor):
            if start in seen or not self.is_clear(start, closed):
                continue
            seen.add(start)
            stack, free = [start], False
            while stack:
                x, y = stack.pop()
                for dx, dy in STEPS:
                    cell = (x + dx, y + dy)
                    free = free or self.tile(cell) in CRYSTAL + DROP + STAIRWELLS
                    if cell in seen or not self.is_clear(cell, closed):
                        continue
                    if self.room_of_cell(cell) != room:
                        free = True
                        continue
                    seen.add(cell)
                    stack.append(cell)
            if not free:
                corners.append(start)
        return corners

    def is_clear(self, cell, closed):
        """Chão em que se anda sem ferramenta, com as barreiras do tipo closed
        fechadas."""
        if not self.is_space(cell) or self.tile(cell) in STANDING:
            return False
        slot = self.slot_of(cell)
        kind = self.blocks.get(slot)
        return not slot or kind in FREE_TYPES and kind != closed


def check_rooms(m, errors):
    """Cada sala é um retângulo cheio de pelo menos uma tela, com lados pares, para
    a porta de duas casas ficar no meio e o enfeite ser simétrico. A volta dela é
    parede, menos nas passagens, que continuam na sala vizinha."""
    for i, (x, y, w, h) in enumerate(m.rooms):
        if w < ROOM_W or h < ROOM_H or w % 2 or h % 2:
            errors.append("sala %s menor que uma tela ou com lado ímpar" % ((x, y, w, h),))
        for a, b, c, d in m.rooms[:i]:
            if x < a + c and a < x + w and y < b + d and b < y + h:
                errors.append("salas %s e %s se cruzam" % ((x, y, w, h), (a, b, c, d)))
    for room in m.all_rooms():
        x, y, w, h = room
        cells = [(x + dx, y + dy) for dy in range(h) for dx in range(w)]
        if any(m.tile(c) == " " or m.room_of_cell(c) != room for c in cells):
            errors.append("sala %s tem casas vazias ou de outra sala" % (room,))
            continue
        for cell in cells:
            for step in STEPS:
                other = (cell[0] + step[0], cell[1] + step[1])
                if x <= other[0] < x + w and y <= other[1] < y + h:
                    continue
                character = m.tile(cell)
                if character == "#":
                    continue
                # Abertura na borda: precisa continuar na sala vizinha.
                if m.tile(other) in "# ":
                    errors.append("porta sem continuação em %s" % (cell,))
                # Bloqueio na borda fica na beira da tela, onde não se vê
                # direito. Ele vai uma casa para dentro, num nicho.
                if character in SLOTS:
                    errors.append(
                        "bloqueio %s na borda da sala em %s: ponha uma casa para dentro"
                        % (character, cell)
                    )


def on_screen(m, cells):
    """Onde aparece quem sai de uma escada, em partes da tela, com a câmera parada nele
    (world/camera_follow.gd)."""
    (left, top), w, h = bounds(cells)
    x, y, wide, high = m.room_of_cell((left, top))
    spot = []
    for at, start, size, view, bar in (
        (left + w / 2, x, wide, SCREEN[0], 0),
        (top + h + 0.5, y, high, SCREEN[1], SCREEN_BAR),
    ):
        middle = max(start + view / 2 - bar, min(at, start + size - view / 2))
        spot.append((at - middle) / view + 0.5)
    return spot


def check_stair_sides(m, errors):
    """Quem entra numa escada pela direita da tela sai pela direita, senão se procura do lado
    errado (Marcelo, 2026-12-27)."""
    for character in STAIRWELLS:
        groups = m.groups_of(character)
        if len(groups) != 2:
            continue
        for a, b in zip(*(on_screen(m, cells) for cells in groups)):
            if (a - 0.5) * (b - 0.5) < 0 and abs(a - b) > SAME_REGION:
                errors.append(
                    "escada %s muda de lado da tela: %.0f%% e %.0f%%"
                    % (character, 100 * a, 100 * b)
                )


def check_ways(m, ways_down, errors):
    """As passagens que não são porta: a escadaria, com um chão mais alto ao norte e
    o mais baixo ao sul, a escada entre andares, com as duas pontas no piso, chão livre
    ao pé delas e a parede do norte atrás da que sobe, e o buraco que leva ao andar de baixo,
    no meio de chão firme, com chão livre onde se cai."""
    for cells in m.groups_of(STAIRWAY):
        (left, top), w, h = bounds(cells)
        where = (left, top)
        if w * h != len(cells) or h > 2:
            errors.append("escadaria em %s não é um lance de uma ou duas casas de altura" % (where,))
        for y in range(top, top + h):
            for side in ((left - 1, y), (left + w, y)):
                if m.tile(side) != "#" and not m.is_ledge(side):
                    errors.append("escadaria em %s aberta do lado em %s" % (where, side))
    ends = set()
    for character in STAIRWELLS:
        groups = m.groups_of(character)
        if len(groups) not in (0, 2):
            errors.append("escada %s com %d pontas, e não duas" % (character, len(groups)))
        for cells in groups:
            where, w, h = bounds(cells)
            ends.add(where)
            if (w, h, len(cells)) != (2, 2, 4):
                errors.append("escada %s em %s não tem 2 por 2 casas" % (character, where))
            for x, y in stair_foot(cells):
                if m.tile((x, y)) not in FLOORS or m.tile((x, y + 1)) not in FLOORS:
                    errors.append("escada %s em %s sem duas casas livres ao pé" % (character, where))
            above = [m.tile((where[0] + i, where[1] - 1)) for i in range(w)]
            if where not in ways_down and set(above) != {"#"}:
                errors.append("escada %s em %s sobe sem parede atrás" % (character, where))
        if len(groups) == 2 and sum(bounds(g)[0] in ways_down for g in groups) != 1:
            errors.append("escada %s precisa de uma ponta, e só uma, em WAYS_DOWN" % character)
    for where in ways_down:
        if where not in ends:
            errors.append("WAYS_DOWN cita %s, que não é uma escada" % (where,))
    for cell in m.cells_of(DROP):
        if m.tile(m.landing_of(cell)) not in FLOORS + MESSAGE:
            errors.append("buraco em %s sem chão livre embaixo, em %s" % (cell, m.landing_of(cell)))
        # Solto no meio do vazio, ele se confunde com o fundo, e ninguém o experimenta
        # (Marcelo, 2026-12-27).
        around = [(cell[0] + i, cell[1] + j) for i in (-1, 0, 1) for j in (-1, 0, 1)]
        if any(m.tile(near) in (HOLE, BLACK_HOLE) for near in around):
            errors.append("buraco em %s, que leva ao andar de baixo, fora de chão firme" % (cell,))


def entrances(m):
    """De onde se entra numa sala: cada casa da beira que continua na sala vizinha e a casa ao
    pé de cada escada, com o rumo de quem entra."""
    for x, y, w, h in m.all_rooms():
        for dy in range(h):
            for dx in range(w):
                cell = (x + dx, y + dy)
                if m.tile(cell) in STAIRWELLS:
                    if m.tile((cell[0], cell[1] + 1)) not in STAIRWELLS:
                        yield (cell[0], cell[1] + 1), DOWN
                    continue
                if not m.is_space(cell):
                    continue
                for step in STEPS:
                    behind = (cell[0] - step[0], cell[1] - step[1])
                    outside = m.room_of_cell(behind) != (x, y, w, h)
                    if outside and m.is_space(behind):
                        yield cell, step


def check_entrances(m, errors):
    """Quem entra numa sala vê o que machuca antes de chegar nele: nenhuma parede de fogo nem
    buraco nas primeiras casas de quem segue reto. No moinho o fogo ficava a uma casa da
    porta, e Marcelo voltou para a sala de antes sem saber o que tinha batido nele
    (2026-12-26). O gradil segura quem vem andando, e o buraco atrás dele não conta."""
    for cell, (dx, dy) in entrances(m):
        for ahead in range(CLEAR_AHEAD):
            at = (cell[0] + dx * ahead, cell[1] + dy * ahead)
            if not m.is_space(at):
                break
            if m.block_at(at) == "FIRE_WALL" or m.tile(at) in (HOLE, BLACK_HOLE, HURT):
                errors.append(
                    "quem entra por %s acha %s a %d casas" % (cell, m.tile(at), ahead)
                )
                break


def check_hurt_floor(m, errors):
    """Cada trecho de chão que machuca enche um retângulo, porque o desenho dele é um só
    (tools/pixel/hurt_floor.py)."""
    left = set(m.cells_of(HURT))
    while left:
        first = min(left, key=lambda c: (c[1], c[0]))
        group, queue = {first}, [first]
        while queue:
            x, y = queue.pop()
            for dx, dy in STEPS:
                if (x + dx, y + dy) in left and (x + dx, y + dy) not in group:
                    group.add((x + dx, y + dy))
                    queue.append((x + dx, y + dy))
        left -= group
        xs, ys = [c[0] for c in group], [c[1] for c in group]
        if len(group) != (max(xs) - min(xs) + 1) * (max(ys) - min(ys) + 1):
            errors.append("chão que machuca em %s não é retângulo" % (first,))


def cells_in_table(text, name):
    """As casas de uma tabela dos dados que vai de casa a texto ou a lista, com o que
    vem depois de cada uma na linha."""
    found = re.search(r"const %s := \{(.*?)\n\}" % name, text, re.S)
    lines = re.findall(r"^\tVector2i\((\d+), (\d+)\):(.*)$", found.group(1), re.M) if found else []
    return {(int(x), int(y)): rest for x, y, rest in lines}


def check_tables(m, text, errors):
    """As tabelas que o jogo lê pela casa, e ignora em silêncio quando ela não bate: o
    texto de cada placa (MESSAGES) e as levas (WAVES), pelo canto da sala da arena, com
    inimigos que existem, pontos de chegada e uma porta que fecha."""
    messages = set(cells_in_table(text, "MESSAGES"))
    for cell in sorted(messages ^ set(m.cells_of(MESSAGE))):
        errors.append("placa em %s sem texto, ou texto sem placa" % (cell,))
    waves = cells_in_table(text, "WAVES")
    spawns = {m.room_of_cell(cell)[:2] for cell in m.cells_of(SPAWN)}
    for corner in sorted(spawns ^ set(waves)):
        errors.append("levas em %s sem ponto de chegada, ou ponto sem levas" % (corner,))
    shutters = {
        m.room_of_cell(cell)[:2]
        for slot, kind in m.blocks.items()
        for cell in m.cells_of(slot)
        if kind == "SHUTTER"
    }
    for corner, enemies in waves.items():
        if corner not in shutters:
            errors.append("levas em %s numa sala sem porta de arena" % (corner,))
        strange = set("".join(re.findall(r'"(.*?)"', enemies))) - set(ENEMIES)
        if strange:
            errors.append("levas em %s com inimigo que não existe: %s" % (corner, sorted(strange)))


def check_geometry(m, blocks, items, goal, errors):
    counts = Counter("".join(m.rows))
    for character in counts:
        allowed = SOLID + PITS + FLOORS + LOCATIONS + SLOTS + ACTORS + STAIRWELLS
        if character not in allowed:
            errors.append("caractere desconhecido %r" % character)
    if counts["@"] != 1:
        errors.append("o mapa precisa de exatamente um @")
    if counts[goal] != 1:
        errors.append("o mapa precisa de exatamente um alvo %r" % goal)
    check_rooms(m, errors)
    # Vagas: cada caractere forma um retângulo cheio, e o tipo existe.
    # Chão alto só se alcança pelo degrau: ele nunca encosta no chão de outro
    # nível (pedido de Marcelo em 2026-11-12, depois de subir por trás numa
    # plataforma da Galeria).
    for y, row in enumerate(m.rows):
        for x, c in enumerate(row):
            for nx, ny in ((x + 1, y), (x, y + 1)):
                if ny < len(m.rows) and nx < len(m.rows[ny]):
                    d = m.rows[ny][nx]
                    if c in LEVELS and d in LEVELS and LEVELS[c] != LEVELS[d]:
                        errors.append("chão de níveis diferentes encostado em (%d, %d)" % (x, y))

    for slot in sorted(set(c for c in "".join(m.rows) if c in SLOTS)):
        if blocks.get(slot) in MECH_TYPES:
            check_mech_slot(m, slot, blocks[slot], errors)
            continue
        if blocks.get(slot) in LEDGES:
            for cells in m.groups_of(slot):
                check_ledge(m, slot, blocks[slot], cells, errors)
            continue
        cells = m.cells_of(slot)
        _, w, h = bounds(cells)
        if w * h != len(cells):
            errors.append("vaga %s não é um retângulo" % slot)
        if slot not in blocks:
            errors.append("vaga %s sem tipo em BLOCKS" % slot)
            continue
        kind = blocks[slot]
        if kind not in BLOCK_TYPES:
            errors.append("vaga %s com tipo desconhecido %s" % (slot, kind))
        if kind == "THICK_ICE" and min(w, h) < 2:
            errors.append("gelo grosso %s precisa de duas casas de fundo" % slot)
        if kind == "ETERNAL_ICE" and (w < 2 or h < 2):
            errors.append("gelo eterno %s precisa de pelo menos 2 por 2 casas" % slot)
    for slot in blocks:
        if slot not in "".join(m.rows):
            errors.append("BLOCKS cita a vaga %s, que não está no mapa" % slot)
    check_openings(m, errors)
    check_switches(m, errors)
    # Baús: chão logo ao sul, para que a espada nunca alcance um baú através de
    # uma parede ou de um bloqueio.
    map_locations = set(c for c in "".join(m.rows) if c in LOCATIONS)
    for location in map_locations:
        x, y = m.find(location)
        if m.tile((x, y + 1)) not in FLOORS + MESSAGE:
            errors.append("baú %s precisa de chão logo ao sul" % location)
        if counts[location] != 1:
            errors.append("baú %s aparece mais de uma vez" % location)
    if map_locations != set(items):
        errors.append(
            "baús do mapa %s e de ITEMS %s diferem" % (sorted(map_locations), sorted(items))
        )
    for location, item in items.items():
        if item not in ITEM_IDS:
            errors.append("baú %s com item desconhecido %s" % (location, item))


def stair_foot(cells):
    """As duas casas ao pé de uma escada entre andares, por onde se entra e onde se sai."""
    (left, top), w, h = bounds(cells)
    return [(left + i, top + h) for i in range(w)]


def bounds(cells):
    """O canto e os lados do menor retângulo que cobre estas casas."""
    xs, ys = zip(*cells)
    return (min(xs), min(ys)), max(xs) - min(xs) + 1, max(ys) - min(ys) + 1


def check_openings(m, errors):
    """Todo bloqueio dá passagem: dois lados opostos dele são livres na largura toda, sem
    parede nem mecanismo de pé. Em 2026-12-25 a saída da forja da geleira estava murada
    atrás do gelo, uma parede rachada estava uma casa ao lado da passagem, e um ventilador
    cobria metade da porta do chefe da mina. O guizo pode encostar na barreira que ele
    troca. Também acusa a casa de chão sozinha entre buraco e parede."""
    for slot, kind in m.blocks.items():
        if kind in LEDGES:
            continue
        shut = "# " + STAKE + (STANDING.replace(CRYSTAL, "") if kind in BARRIERS else STANDING)
        for cells in m.groups_of(slot):
            (left, top), w, h = bounds(cells)
            columns, rows = range(left, left + w), range(top, top + h)
            across = [(x, y) for x in (left - 1, left + w) for y in rows]
            along = [(x, y) for x in columns for y in (top - 1, top + h)]
            # A cerca de um nicho fica encostada na pira que ela guarda.
            guards = kind in BARRIERS and any(m.tile(cell) == TORCH for cell in along)
            if guards:
                continue
            if all(any(m.tile(cell) in shut for cell in side) for side in (across, along)):
                errors.append("vaga %s em %s: o vão não é livre dos dois lados" % (slot, (left, top)))
    for y, row in enumerate(m.rows):
        for x, c in enumerate(row):
            around = [m.tile((x + dx, y + dy)) for dx, dy in STEPS]
            if c in FLOORS and all(near in "# " + PITS for near in around):
                errors.append("casa de chão sozinha em (%d, %d)" % (x, y))


def check_bypass(m, errors):
    """Nenhum bloqueio se contorna sem sair da sala: de um lado dele não se chega ao outro
    só pelo chão. Marcelo pegou a chave da geleira por um vão ao lado da grade de tempo
    (2026-12-26). O coração do moinho também saía por baixo da parede de tábua, e a porta
    da arena da mina tinha uma casa livre por cima. As pontas de um bloqueio solto no meio
    do chão, como o gelo em volta de uma ilha, não contam."""
    for slot, kind in m.blocks.items():
        if kind in LEDGES:
            continue
        for cells in m.groups_of(slot):
            (left, top), w, h = bounds(cells)
            across = [((left - 1, y), (left + w, y)) for y in range(top, top + h)]
            along = [((x, top - 1), (x, top + h)) for x in range(left, left + w)]
            for sides, ends in ((across, along), (along, across)):
                if any(a in m.node_of and b in m.node_of for a, b in ends):
                    continue
                if any(a in m.node_of and b in floor_around(m, a) for a, b in sides):
                    where = (slot, (left, top))
                    errors.append("vaga %s em %s: dá para contornar sem sair da sala" % where)


def floor_around(m, start):
    """As casas a que se chega de start só pelo chão, sem sair da sala."""
    room = m.room_of_cell(start)
    found, frontier = {start}, [start]
    while frontier:
        x, y = frontier.pop()
        for dx, dy in STEPS:
            cell = (x + dx, y + dy)
            if cell in found or cell not in m.node_of or m.slot_of(cell) or m.room_of_cell(cell) != room:
                continue
            found.add(cell)
            frontier.append(cell)
    return found


def check_crates(m, errors):
    """O caixote com osso fica num canto de parede: dos dois lados que sobram, e na quina
    entre eles, há só chão. Assim ele não estreita uma passagem nem encosta em porta,
    degrau, baú ou buraco. Uma sala tem no máximo um (pedido de Marcelo em 2026-12-26)."""
    rooms = Counter(m.room_of_cell(cell) for cell in m.cells_of(CRATE))
    for room, count in rooms.items():
        if count > 1:
            errors.append("sala %s com %d caixotes" % (room, count))
    free = FLOORS + SPAWN + "@" + "".join(ENEMIES)
    for x, y in m.cells_of(CRATE):
        corners = [
            (dx, dy)
            for dx, dy in SLANTS
            if m.tile((x - dx, y)) == "#" and m.tile((x, y - dy)) == "#"
            if all(m.tile(cell) in free for cell in ((x + dx, y), (x, y + dy), (x + dx, y + dy)))
        ]
        if not corners:
            errors.append("caixote em (%d, %d) fora de um canto livre" % (x, y))


def check_ledge(m, slot, kind, cells, errors):
    """Face de degrau: um retângulo da altura do tipo, com chão alto ao norte e chão
    ao sul. O mesmo caractere serve a várias faces separadas."""
    (left, top), w, h = bounds(cells)
    if w * h != len(cells):
        errors.append("degrau %s em %s não é um retângulo" % (slot, (left, top)))
    if h != LEDGES[kind]:
        errors.append("degrau %s precisa ocupar %d linha(s), ocupa %d" % (slot, LEDGES[kind], h))
    for x in range(left, left + w):
        above = m.tile((x, top - 1))
        below = m.tile((x, top + h))
        # Um inimigo em cima do chão alto toma o caractere da casa, e
        # aí o nível fica a cargo de check_heights.
        if above in FLOORS and LEVELS[above] < LEDGES[kind]:
            errors.append("degrau %s sem chão alto o bastante logo ao norte em %s" % (slot, (x, top)))
        # A cerca do guizo pode acabar no degrau: erguida, ela mesma barra o pulo.
        elif above not in FLOORS + PITS and above not in ACTORS and m.block_at((x, top - 1)) not in BARRIERS:
            errors.append("degrau %s sem chão logo ao norte em %s" % (slot, (x, top)))
        if below in SOLID or below in SLOTS or below in LOCATIONS:
            errors.append("degrau %s sem chão logo ao sul em %s" % (slot, (x, top + h - 1)))


def check_mech_slot(m, slot, kind, errors):
    """Porta de mecanismo: cada grupo de casas vizinhas é um retângulo cheio,
    e a sala tem o objeto que abre a porta."""
    nodes = [n for n, s in enumerate(m.node_slot[: m.count]) if s == slot]
    for node in nodes:
        cells = m.node_cells(node)
        where, w, h = bounds(cells)
        if w * h != len(cells):
            errors.append("vaga %s em %s não é um retângulo" % (slot, where))
        needs = ROOM_NEEDS.get(kind)
        if needs and not (m.one_crystal and kind in BARRIERS):
            room = m.room_of_cell(cells[0])
            found = any(
                m.room_of_cell(c) == room for character in needs for c in m.cells_of(character)
            )
            if not found:
                errors.append("vaga %s em %s: a sala não tem o que abre (%s)" % (slot, where, needs))
        _, sources, _ = m.trigger_sources.get(node, (0, [], []))
        if not all(sources):
            errors.append("vaga %s em %s: algo que a abre não se alcança de nenhuma casa" % (slot, where))


def check_arenas(m, errors):
    """Do lado de fora de uma porta de arena, a caminho da saída, não sobra chão da sala
    além da beirada. O jogo conta como arena a sala inteira, menos a volta dela, e um
    inimigo empurrado para lá ficaria vivo fora das portas fechadas."""
    for x, y, w, h in m.all_rooms():
        inside = {(x + dx, y + dy) for dx in range(w) for dy in range(h)} & set(m.node_of)
        doors = {cell for cell in inside if m.block_at(cell) == "SHUTTER"}
        if not doors:
            continue
        inner = {(x + dx, y + dy) for dx in range(1, w - 1) for dy in range(1, h - 1)}
        seen = set()
        for start in sorted(inside - doors - inner):
            if start in seen:
                continue
            outside, stack = {start}, [start]
            while stack:
                cell = stack.pop()
                around = {(cell[0] + dx, cell[1] + dy) for dx, dy in STEPS}
                fresh = around & inside - doors - outside
                outside |= fresh
                stack += fresh
            seen |= outside
            if any(m.tile(cell) in SPAWN + "".join(ENEMIES) for cell in outside):
                continue
            for cell in sorted(outside & inner):
                errors.append("chão da arena em %s do lado de fora da porta dela" % (cell,))


def check_flight(m, errors):
    """O voo das orelhas dura 4 s (items/ears.gd). Os chãos em volta de um mesmo buraco se ligam
    todos por travessias de até FLIGHT_GAP casas, ou PULLED_GAP no buraco negro, porque a lógica
    conta que quem voa sobre ele chega a qualquer um. O alto do buraco com gradil não se voa."""
    check_crossings(m, {*m.cells_of(HOLE), *m.cells_of(DROP)} - m.railed, FLIGHT_GAP, errors)
    check_crossings(m, set(m.cells_of(BLACK_HOLE)), PULLED_GAP, errors)


def check_crossings(m, pits, gap, errors):
    while pits:
        pit = spread([pits.pop()], pits)
        pits -= pit
        shores = {
            (x + dx, y + dy) for x, y in pit for dx, dy in STEPS if m.is_space((x + dx, y + dy))
        }
        shores -= pit
        reached, grounds = set(), []
        while shores:
            grounds.append(spread([shores.pop()], shores))
            shores -= grounds[-1]
        fresh = grounds[:1]
        while fresh:
            reached |= set().union(*fresh)
            grounds = [ground for ground in grounds if ground not in fresh]
            near = flown_from(reached, pit, gap)
            fresh = [ground for ground in grounds if ground & near]
        for ground in grounds:
            errors.append("chão em %s a mais de %d casas de voo do resto" % (min(ground), gap))


def spread(starts, among):
    """As casas ligadas a estas, passando só por outras do conjunto."""
    seen, stack = set(starts), list(starts)
    while stack:
        x, y = stack.pop()
        for dx, dy in STEPS:
            cell = (x + dx, y + dy)
            if cell in among and cell not in seen:
                seen.add(cell)
                stack.append(cell)
    return seen


def flown_from(reached, pit, gap):
    """As casas em volta do buraco a que um voo só chega, a partir do chão alcançado. A diagonal,
    que não corta quina, custa mais que um passo reto."""
    cost, heap, near = {}, [(0.0, cell) for cell in reached], set()
    while heap:
        spent, (x, y) = heapq.heappop(heap)
        for dx, dy in STEPS + SLANTS:
            cell, total = (x + dx, y + dy), spent + (dx * dx + dy * dy) ** 0.5
            if dx and dy and not {(x + dx, y), (x, y + dy), cell} <= pit:
                continue
            # Quem deixa a beira e quem pousa andam meia casa de chão.
            if cell not in pit:
                near.add(cell)
            elif total <= gap and total < cost.get(cell, gap + 1):
                cost[cell] = total
                heapq.heappush(heap, (total, cell))
    return near


def check_switches(m, errors):
    """Mecanismo do bloco sobre o interruptor. Toda grade tem na mesma sala
    um interruptor e um bloco pesado alinhado com ele, com chão livre entre os dois e atrás do bloco, para o
    personagem ter de onde empurrar. Todo interruptor e todo bloco servem a
    uma grade da sala."""
    used_switches, used_blocks = set(), set()
    for slot in m.gates:
        if slot not in m.gate_source:
            errors.append("grade %s sem interruptor na mesma sala" % slot)
            continue
        room = m.room_of_cell(m.gate_cells[slot][0])
        blocks = [b for b in m.cells_of("0") if m.room_of_cell(b) == room]
        solved = False
        for switch in m.gate_switches[slot]:
            if m.node_of.get(switch) != m.gate_source[slot]:
                continue
            for block in blocks:
                if m.block_reaches(block, switch):
                    solved = True
                    used_switches.add(switch)
                    used_blocks.add(block)
        if not solved:
            errors.append(
                "grade %s: nenhum bloco pesado alinhado com o interruptor, com chão "
                "livre entre eles" % slot
            )
    for switch in m.cells_of("="):
        if switch not in used_switches:
            errors.append("interruptor em %s sem grade que ele abra" % (switch,))
    for block in m.cells_of("0"):
        if block not in used_blocks:
            errors.append("bloco pesado em %s sem interruptor que ele alcance" % (block,))


def check_crystals(m, errors):
    """Sala do guizo: com a barreira azul fechada ou com a laranja, cada
    pedaço de chão da sala tem uma saída ou um guizo ao lado. O guizo pode
    trocar com o jogador em qualquer canto dela, por uma bomba deixada para
    trás ou por um golpe de inimigo, e um canto sem nenhum dos dois o prende."""
    if m.one_crystal:
        # O golpe pode vir de outra sala: check_logic olha a dungeon inteira.
        if not m.cells_of(CRYSTAL):
            errors.append("um guizo para a dungeon inteira, e nenhum guizo no mapa")
        return
    slots = [slot for slot, kind in m.blocks.items() if kind in BARRIERS]
    rooms = {m.room_of_cell(cell) for slot in slots for cell in m.cells_of(slot)}
    for room, closed in itertools.product(sorted(rooms), BARRIERS):
        for cell in m.sealed_corners(room, closed):
            errors.append("%s fechada prende o jogador perto de %s" % (closed, cell))


def check_triggers(m, errors):
    """O que se aciona mostra para que serve, na mesma sala: a pira, o guizo roxo e o
    cata-vento têm lá a porta deles, e o guizo das cercas, uma cerca. Marcelo acendeu duas
    piras que só guardavam uma janela e bateu num guizo que só servia a quem ficasse preso
    (2026-12-26). Contra o pulo há o gradil, que fica na beira do chão, e contra o canto
    fechado, o guizo na parede, que se bate dos dois lados da cerca."""
    kinds = [((kind,), ROOM_NEEDS[kind]) for kind in TRIGGER_TOOLS] + [(BARRIERS, CRYSTAL)]
    for doors, character in kinds:
        slots = [slot for slot, kind in m.blocks.items() if kind in doors]
        rooms = {m.room_of_cell(cell) for slot in slots for cell in m.cells_of(slot)}
        for cell in m.cells_of(character):
            if m.room_of_cell(cell) not in rooms:
                errors.append("%s em %s não aciona nada na sala dele" % (character, cell))
    for x, y in sorted(m.railed):
        beside = [m.tile((x + dx, y + dy)) for dx, dy in STEPS]
        if not any(tile in FLOORS or tile in m.blocks for tile in beside):
            errors.append("gradil em (%d, %d) longe do chão" % (x, y))


def check_heights(m, errors):
    """As alturas fecham: casas vizinhas sem face de degrau entre elas estão
    no mesmo nível, e cada face e cada escadaria separa dois níveis com a
    diferença certa."""

    def is_flat(cell):
        return m.tile(cell) not in SOLID + STAIRWAY and not m.is_ledge(cell)

    component = {}
    levels = []
    for y, row in enumerate(m.rows):
        for x, character in enumerate(row):
            cell = (x, y)
            if not is_flat(cell) or cell in component:
                continue
            index = len(levels)
            found = set()
            frontier = [cell]
            component[cell] = index
            while frontier:
                c = frontier.pop()
                if m.tile(c) in LEVELS:
                    found.add(LEVELS[m.tile(c)])
                for dx, dy in STEPS:
                    n = (c[0] + dx, c[1] + dy)
                    if n in component or not is_flat(n):
                        continue
                    component[n] = index
                    frontier.append(n)
            if len(found) > 1:
                errors.append(
                    "alturas misturadas %s na região que começa em %s: falta uma face de degrau"
                    % (sorted(found), cell)
                )
            levels.append(found.pop() if len(found) == 1 else None)
    rises = [("escadaria", cells, None) for cells in m.groups_of(STAIRWAY)]
    for slot, kind in sorted(m.blocks.items()):
        if kind in LEDGES:
            rises += [("degrau %s" % slot, cells, LEDGES[kind]) for cells in m.groups_of(slot)]
    for name, cells, rise in rises:
        (left, top), w, h = bounds(cells)
        for x in range(left, left + w):
            above = component.get((x, top - 1))
            below = component.get((x, top + h))
            if above is None or below is None:
                errors.append("%s sem chão ao norte ou ao sul em %s" % (name, (x, top)))
            elif levels[above] is None or levels[below] is None:
                errors.append("%s entre regiões sem nível de chão em %s" % (name, (x, top)))
            elif levels[above] - levels[below] != (rise or h):
                errors.append(
                    "%s sobe de %d para %d em %s, precisa subir %d"
                    % (name, levels[below], levels[above], (x, top), rise or h)
                )


def check_logic(m, items, goal, goal_mask, errors):
    start = m.find("@")
    # Só as ferramentas que o capítulo dá, ou com que o personagem chega,
    # mudam o alcance. Testar as outras só multiplicaria as combinações
    # (com os itens novos de 2026-12-04 eram 2 elevado a 13).
    found = set(items.values())
    found |= {grade for t in found for grade in grades_of(t)}
    relevant = [t for t in PERMANENT if t in found or m.starting & bit(t)]
    permanent_bits = [bit(t) for t in relevant]
    # Para toda combinação de ferramentas e portas abertas: o grafo concorda
    # com o alcance casa por casa, e de toda casa alcançável, mesmo pulando por
    # cima de buraco, dá para voltar ao início, ou seja, nada prende o jogador.
    trap_found = False
    # As casas de onde só se sai com a ferramenta do baú que está ali, como a ilha das
    # orelhas da torre. No randomizado o baú pode ter outra coisa, e a saída é a da pausa.
    gifted = set()
    tested = set()
    for count in range(len(relevant) + 1):
        for combo in itertools.combinations(permanent_bits, count):
            tools = sum(combo) | m.starting
            if tools in tested:
                continue
            tested.add(tools)
            for size in range(len(m.locked) + 1):
                for opened in itertools.combinations(m.locked, size):
                    opened = set(opened)
                    cells = m.reachable_cells(start, tools, opened)
                    nodes = m.reachable_nodes(m.home, tools, opened)
                    if {m.node_of[c] for c in cells} != {n % m.count for n in nodes}:
                        errors.append("grafo e casas discordam com %s %s" % (tools, opened))
                    if trap_found:
                        continue
                    m.flips_afar = m.one_crystal
                    nodes = m.reachable_nodes(m.home, tools, opened, leaping=True)
                    m.flips_afar = False
                    open_gates = m.open_gates_from(nodes, tools)
                    # Quem chega a uma região que volta ao início também
                    # volta, então a busca para na primeira dessas.
                    returns = {m.home}
                    # As marcas, sem estado do guizo, não têm passagens.
                    for node in sorted(n for n in nodes if n >= m.home - m.home % m.count):
                        back = m.reachable_nodes(node, tools, opened, open_gates, returns, True)
                        cell = m.node_cells(node % m.count)[0]
                        if not back & returns:
                            given = m.tools_within(items, back, tools)
                            back = m.reachable_nodes(node, given, opened, open_gates, returns, True)
                            gifted.add(cell)
                        if back & returns:
                            returns.add(node)
                        else:
                            errors.append(
                                "armadilha perto de %s com ferramentas %d e portas %s"
                                % (cell, tools, sorted(opened))
                            )
                            trap_found = True
                            break
    if gifted and not trap_found:
        print("só se sai com a ferramenta do baú dali: %s" % sorted(gifted))
    _, _, _, order = m.settle(items, frozenset(m.locked))
    for location in sorted(set(items) - set(sum(order, []))):
        errors.append("baú %s nunca é alcançado" % location)
    stuck = []
    if not m.is_beatable(items, goal, goal_mask, stuck):
        errors.append("o capítulo não é vencível, preso com as portas %s" % stuck)
    # A bomba ao lado do guizo deixa passar por uma cerca sem o frisbee, e a chave gasta
    # antes da hora também não pode trancar ninguém para fora.
    m.flips_afar = m.one_crystal
    if not stuck and not m.is_beatable(items, goal, goal_mask, stuck):
        errors.append("com a bomba no guizo, dá para ficar preso com as portas %s" % stuck)
    m.flips_afar = False
    keys = sum(1 for item in items.values() if item == "KEY")
    if keys < len(m.locked):
        errors.append("%d chaves para %d portas trancadas" % (keys, len(m.locked)))
    return order, keys


def main(path):
    m, items, goal, goal_mask, ways_down = parse(path)
    errors = []
    check_geometry(m, m.blocks, items, goal, errors)
    with open(path, encoding="utf-8") as data:
        check_tables(m, data.read(), errors)
    check_ways(m, ways_down, errors)
    if BENCHES not in path:
        check_stair_sides(m, errors)
        check_entrances(m, errors)
    check_hurt_floor(m, errors)
    check_heights(m, errors)
    check_crystals(m, errors)
    check_arenas(m, errors)
    if BENCHES not in path:
        check_flight(m, errors)
    check_crates(m, errors)
    if BENCHES not in path:
        check_triggers(m, errors)
        check_bypass(m, errors)
    order, keys = check_logic(m, items, goal, goal_mask, errors)
    rooms = m.all_rooms()
    big = [room for room in rooms if room[2:] != (ROOM_W, ROOM_H)]
    print("salas: %d, maiores: %s, caixotes: %d" % (len(rooms), big, len(m.cells_of(CRATE))))
    print(
        "regiões: %d, passagens: %d, portas trancadas: %d, chaves: %d"
        % (m.count, len(m.edges), len(m.locked), keys)
    )
    print("esferas dos baús, com todas as portas abertas:")
    for i, sphere in enumerate(order):
        print("  %d: %s" % (i, ", ".join("%s=%s" % (l, items[l]) for l in sorted(sphere))))
    for error in errors:
        print("ERRO:", error)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
