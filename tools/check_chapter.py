"""Confere os dados de um capítulo sem abrir o Godot.

Lê o arquivo de dados em GDScript (MAP, BLOCKS, ITEMS, GOAL, GOAL_TOOLS e, se
houver, STARTING_TOOLS, as ferramentas com que o personagem chega, e ROOMS, as
salas maiores que uma tela), confere a geometria das salas e repete as regras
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
mesmo nível, o degrau sobe um nível e o degrau duplo sobe dois.

Na sala do cristal, com a barreira azul fechada ou com a laranja, cada pedaço
de chão precisa de uma saída ou de um cristal ao lado (2026-12-24).

Quem anda durante o pulo passa por cima de duas casas de buraco com a mola, e
de três com a mola forte, no vento também. A lógica não conta com isso para
abrir caminho, mas quem chega assim a um lugar também precisa ter volta dele
(2026-12-24).

O buraco (",", 2026-12-04) fica num nível de chão: ele entra na conta das
alturas como o chão, então só liga regiões do mesmo nível. As casas de
buraco formam regiões próprias, que se atravessam com as orelhas de voo
(EARS). Uma linha reta de casas de buraco entre uma casa de chão e uma estaca
("+", sólida, da guia retrátil) também se atravessa com a guia (LEASH), só
na direção da estaca, chegando ao chão em volta dela.

O abismo ("`", 2026-12-04) é um buraco em que as orelhas não seguram: as
casas de abismo formam regiões próprias, em que não se entra. Uma linha reta
de casas de abismo, com buraco comum misturado, de até GLIDE_GAP casas entre
duas casas de chão do mesmo nível se atravessa com o voo planado da coleira
de fusão (FUSION, EARS e FAN), nas duas direções. A muralha de ferro passa
com a bazuca (FUSION, BOMB e FIRE), e o gelo eterno, sempre com pelo menos
2 por 2 casas, com o lança-chamas (FUSION, FAN e FIRE). Uma passagem que
exige várias ferramentas exige todas.

A grade verde de tempo passa com a placa da sala alcançada, a pé, ou, com o
osso bumerangue (BOOMERANG), de uma casa de chão alcançada na mesma linha
ou coluna da placa, a até BONE_REACH casas, por cima de buraco, abismo e
chão (2026-12-05): o osso liga a placa de longe.

SLOT_TOOLS, se houver, dá ferramentas que uma vaga exige além da regra do
tipo dela, quando a geometria da sala pede mais do que o tipo diz: as
tochas que só o osso alcança, as que só o lança-chamas acende juntas, as que
só o puxão da guia deixa acender a tempo (2026-12-05).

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
import re
import sys
from collections import Counter

ROOM_W, ROOM_H = 20, 10
LOCATIONS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
SLOTS = "123456789abdefghjklnopqrtv"


def legend_actors():
    """Caracteres de ator do mapa, lidos de progression/map_legend.gd, a
    única tabela de letra do mapa para cena."""
    import os
    path = os.path.join(os.path.dirname(__file__), "..", "progression", "map_legend.gd")
    with open(path, encoding="utf-8") as legend:
        text = legend.read()
    found = re.findall(r'^\t"(.)": (?:"res|\[)', text, re.M)
    found += re.findall(r'^const [A-Z_]+ := "(.)"$', text, re.M)
    return "".join(found)


ACTORS = legend_actors()
FLOORS = ".:^"
LEVELS = {".": 0, ":": 1, "^": 2}
STEPS = [(0, -1), (0, 1), (-1, 0), (1, 0)]
SLANTS = [(-1, -1), (1, -1), (-1, 1), (1, 1)]
UP, DOWN = (0, -1), (0, 1)
# A ordem de Item.Id em items/item.gd.
ITEM_IDS = ["NONE", "BOMB", "FIRE", "SPRING", "STRONG_FIRE", "STRONG_SPRING", "HEART", "KEY", "BOSS_KEY", "STRONG_BOMB", "STRONG_SWORD", "BOOMERANG", "FAN", "EARS", "LEASH", "FUSION"]
PERMANENT = ["BOMB", "FIRE", "SPRING", "STRONG_FIRE", "STRONG_SPRING", "BOSS_KEY", "STRONG_BOMB", "STRONG_SWORD", "BOOMERANG", "FAN", "EARS", "LEASH", "FUSION"]
BLOCK_TYPES = ["CRACKED", "ICE", "LEDGE", "LOCKED", "BOSS_DOOR", "THICK_ICE", "TALL_LEDGE", "GATE", "BOARDED"]
# Portas de mecanismo (mechanics/). Nelas o mesmo caractere serve a vários
# bloqueios separados, um por grupo de casas vizinhas, como ChapterMap.SHARED.
MECH_TYPES = ["SHUTTER", "BARRIER", "BARRIER_ALT", "TORCH_DOOR", "TIMED_GATE"]
BLOCK_TYPES += MECH_TYPES
# Bloqueios dos itens novos de 2026-12-04, na ordem de ChapterMap.Block.
BLOCK_TYPES += ["FIRE_WALL", "PINWHEEL_DOOR", "EYE_DOOR", "IRON_WALL", "ETERNAL_ICE"]
# A porta do olho (osso bumerangue) também é porta de mecanismo.
MECH_TYPES += ["EYE_DOOR"]
# A porta do cata-vento também é porta de mecanismo: um caractere por sala.
MECH_TYPES += ["PINWHEEL_DOOR"]
# Portas de mecanismo que a sala resolve sozinha, sem ferramenta: a porta da
# arena e as barreiras do cristal. O chão de gelo entra como chão comum.
BARRIERS = ["BARRIER", "BARRIER_ALT"]
FREE_TYPES = ["SHUTTER"] + BARRIERS
CRYSTAL = "!"
# Objeto que a sala de cada porta de mecanismo precisa ter.
ROOM_NEEDS = {
    "BARRIER": "!",
    "BARRIER_ALT": "!",
    "TORCH_DOOR": "/",
    "TIMED_GATE": ";",
    "PINWHEEL_DOOR": "✱",
    "EYE_DOOR": "◎",
}
PLATE = ";"
# Buraco no chão e estaca da guia retrátil (2026-12-04).
HOLE = ","
ABYSS = "`"
PITS = HOLE + ABYSS
STAKE = "+"
SOLID = "# " + STAKE
# Alcance da guia retrátil, em casas.
LEASH_REACH = 7
# Alcance do osso bumerangue, em casas (items/boomerang.gd, 192 px).
BONE_REACH = 6
# Objetos de pé em que o osso bate e volta, antes de chegar à placa.
BONE_STOPS = "!◎⇒⇐⇑⇓✱"
# Tudo que fica de pé no chão e não deixa passar: a tocha apara o fogo, mas o
# osso passa por cima dela.
STANDING = BONE_STOPS + "/"
# Casas de abismo e buraco que o voo planado atravessa, no máximo.
GLIDE_GAP = 11
# Buraco no vento de um ventilador (2026-12-04, dungeon 7): as orelhas de voo
# não vencem o vento, então essas casas formam regiões próprias, que nada
# atravessa. Só o puxão da guia passa por cima delas.
WINDY = ",~"
# Ventiladores (progression/map_legend.gd) e a direção do vento de cada um.
FANS = {"⇒": (1, 0), "⇐": (-1, 0), "⇑": (0, -1), "⇓": (0, 1)}
# Alcance do vento em casas (mechanics/wind.gd, REACH de 240 px).
WIND_REACH = 7
LEDGES = {"LEDGE": 1, "TALL_LEDGE": 2}
# Quanto o Giorgino anda durante um pulo, em casas: 180 px por segundo, por 0,5 s
# com a mola e 0,65 s com a mola forte (player/leap.gd).
LEAPS = {"SPRING": 90 / 32, "STRONG_SPRING": 117 / 32}


def bit(name):
    return 1 << ITEM_IDS.index(name)


def has_all(tools, *names):
    need = sum(bit(name) for name in names)
    return tools & need == need


UPGRADES = {"STRONG_FIRE": "FIRE", "STRONG_SPRING": "SPRING", "STRONG_BOMB": "BOMB"}
# Melhorias que a ferramenta repetida não dá, como em items/item.gd.
CHEST_ONLY = []


def collect(tools, item):
    """Ferramentas depois de ganhar o item, progressivo como em items/item.gd:
    a melhoria achada antes da ferramenta vale a ferramenta, e a ferramenta
    repetida vale a melhoria."""
    for upgrade, base in UPGRADES.items():
        if item == upgrade and not tools & bit(base):
            item = base
            break
        if item == base and tools & bit(base) and upgrade not in CHEST_ONLY:
            item = upgrade
            break
    return tools | bit(item)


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
    slot_tools = {}
    found = re.search(r"const SLOT_TOOLS := \{(.*?)\n\}", text, re.S)
    if found:
        for slot, names in re.findall(r'"(\w)": \[(.*?)\]', found.group(1), re.S):
            slot_tools[slot] = sum(bit(n) for n in re.findall(r"Item\.Id\.(\w+)", names))
    return rows, blocks, items, goal, goal_mask, starting, rooms, slot_tools


class Map:
    def __init__(self, rows, blocks, starting=0, rooms=(), slot_tools=None):
        self.rows = rows
        self.blocks = blocks
        self.slot_tools = slot_tools or {}
        self.starting = starting
        self.rooms = list(rooms)
        self.height = len(rows)
        self.width = max(len(r) for r in rows)
        self.locked = sorted(s for s, t in blocks.items() if t == "LOCKED")
        self.gates = sorted(s for s, t in blocks.items() if t == "GATE")
        self.windy = self.find_windy_holes()
        self.build_graph()

    def find_windy_holes(self):
        """Casas de buraco na faixa de vento de um ventilador, com a geometria
        de mechanics/wind.gd: a faixa sai da base do ventilador, 8 px abaixo
        do centro da casa, e vai até WIND_REACH casas na direção do vento. O
        vento de lado cobre a fileira do ventilador e a de baixo, e o vento
        para cima ou para baixo, só a coluna dele."""
        windy = set()
        for character, (dx, dy) in FANS.items():
            for fan in self.cells_of(character):
                for k in range(1, WIND_REACH + 1):
                    for extra in (0, 1) if dy == 0 else (0,):
                        cell = (fan[0] + dx * k, fan[1] + dy * k + extra)
                        if self.tile(cell) == HOLE:
                            windy.add(cell)
        return windy

    def room_of_cell(self, cell):
        return room_of((cell[0] // ROOM_W, cell[1] // ROOM_H), self.rooms)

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
        if character in SOLID or character in LOCATIONS:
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
        if slot == ABYSS or slot == WINDY:
            # O abismo só o voo planado passa, por cima (find_glides), e o
            # buraco no vento só o puxão da guia.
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
            need = self.gate_need.get(slot, 0)
            if need and not tools & need:
                return False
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
            # Só a bazuca abre: a coleira de fusão com a bomba e a chama.
            return has_all(tools, "FUSION", "BOMB", "FIRE")
        if kind == "ETERNAL_ICE":
            # Só o lança-chamas derrete: a coleira com a ventarola e a chama.
            return has_all(tools, "FUSION", "FAN", "FIRE")
        if kind == "LOCKED":
            return slot in opened
        if kind == "BOSS_DOOR":
            return bool(tools & bit("BOSS_KEY"))
        if kind in FREE_TYPES:
            return True
        if kind in ("FIRE_WALL", "PINWHEEL_DOOR"):
            # A parede de fogo e a porta do cata-vento passam com a
            # ventarola. A porta exige o cata-vento na sala (ROOM_NEEDS).
            return bool(tools & bit("FAN"))
        if kind == "TORCH_DOOR":
            return bool(tools & (bit("FIRE") | bit("STRONG_FIRE")))
        if kind == "EYE_DOOR":
            # O olho de pedra da sala só abre com o osso bumerangue.
            return bool(tools & bit("BOOMERANG"))
        if kind == "TIMED_GATE":
            # A grade verde abre com a placa da sala pisada: passa quando a
            # região de alguma placa da sala é alcançada.
            return self.plate_reached(node, reached_nodes, tools)
        return False

    def plate_reached(self, node, reached_nodes, tools=0):
        """Verdadeiro se a região de alguma placa da sala da grade verde já
        foi alcançada, ou, com o osso, a região de onde ele alcança a placa."""
        if reached_nodes is None:
            return False
        if any(p in reached_nodes for p in self.plate_sources.get(node, ())):
            return True
        throws = self.plate_throws.get(node, ())
        return bool(tools & bit("BOOMERANG")) and any(t in reached_nodes for t in throws)

    def block_reaches(self, block, switch):
        """Como o bloco chega ao interruptor em linha reta: "push" se há chão
        atrás dele para empurrar, "pull" se não há (encostado na parede ou num
        buraco), e aí só a guia o puxa para fora, ou None se não chega. Os dois
        ficam na mesma linha ou coluna, com chão de verdade entre eles."""
        dx, dy = switch[0] - block[0], switch[1] - block[1]
        if (dx == 0) == (dy == 0):
            return None
        step = (dx // abs(dx) if dx else 0, dy // abs(dy) if dy else 0)
        cell = (block[0] + step[0], block[1] + step[1])
        while cell != switch:
            if self.tile(cell) not in FLOORS:
                return None
            cell = (cell[0] + step[0], cell[1] + step[1])
        behind = (block[0] - step[0], block[1] - step[1])
        return "push" if self.tile(behind) in FLOORS else "pull"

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
        self.find_gate_needs()
        self.find_plate_sources()
        self.find_leash_pulls()
        self.find_glides()
        self.find_leaps()
        edges = set()
        for cell, node in self.node_of.items():
            for target in self.targets(cell):
                to = self.node_of[target[0]]
                if to != node:
                    edges.add((node, to, target[1], target[2]))
        self.edges = sorted(edges)
        self.location_nodes = {}
        for y, row in enumerate(self.rows):
            for x, character in enumerate(row):
                if character in LOCATIONS:
                    self.location_nodes[character] = [
                        self.node_of[(x + dx, y + dy)]
                        for dx, dy in STEPS
                        if (x + dx, y + dy) in self.node_of
                    ]

    def targets(self, cell):
        """Passos que saem da casa: os quatro vizinhos e, com a guia, o
        puxão até a estaca."""
        found = []
        for step in STEPS:
            target = self.step_target(cell, step)
            if target is not None:
                found.append(target)
        return found + self.leash_pulls.get(cell, []) + self.glides.get(cell, [])

    def find_leash_pulls(self):
        """Puxões da guia até uma estaca. A guia puxa o Giorgino em linha reta
        até a casa diante da estaca (items/leash.gd), que precisa ser chão,
        senão ele cai nela. Da estaca para fora: essa casa de chão e depois
        até LEASH_REACH casas de chão, buraco ou grade verde. Cada casa de
        chão dessa linha é de onde se lança. O puxão passa por cima dos
        buracos e pela grade verde aberta, e exige a guia. Com uma grade no
        caminho, guarda a grade, que passa com a placa da sala alcançada, e
        também o puxão que para nela fechada, na casa diante dela."""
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
                    if character == HOLE:
                        continue
                    if cell not in self.node_of or self.slot_of(cell):
                        break
                    pulls = self.leash_pulls.setdefault(cell, [])
                    pulls.append((landing, bit("LEASH"), tuple(sorted(set(gates)))))
                    if gates and stop != cell and stop in self.node_of and not self.slot_of(stop):
                        # Com a grade fechada, o puxão para na casa de chão
                        # diante dela, do lado de quem lançou.
                        pulls.append((stop, bit("LEASH"), ()))

    def find_glides(self):
        """Voos planados: de uma casa de chão livre, em linha reta, por até
        GLIDE_GAP casas de abismo ou buraco, com pelo menos um abismo, até a
        casa de chão livre do outro lado, no mesmo nível. Exigem a coleira de
        fusão, as orelhas e a ventarola."""
        self.glides = {}
        need = bit("FUSION") | bit("EARS") | bit("FAN")
        for cell in self.node_of:
            if self.tile(cell) not in FLOORS:
                continue
            for dx, dy in STEPS:
                n = (cell[0] + dx, cell[1] + dy)
                pits, abyss = 0, False
                while self.tile(n) in PITS and pits <= GLIDE_GAP:
                    abyss = abyss or self.tile(n) == ABYSS
                    pits += 1
                    n = (n[0] + dx, n[1] + dy)
                if not abyss or pits > GLIDE_GAP:
                    continue
                if self.tile(n) not in FLOORS or LEVELS[self.tile(n)] != LEVELS[self.tile(cell)]:
                    continue
                self.glides.setdefault(cell, []).append((n, need, ()))

    def find_leaps(self):
        """Pulos por cima de buraco, como passagens entre regiões: de cada casa de
        chão até as outras que ficam depois de buraco, comum ou no vento, a até
        LEAPS casas. O abismo derruba quem pula."""
        self.leaps = set()
        for cell, node in self.node_of.items():
            if self.slot_of(cell) in (HOLE, WINDY, ABYSS):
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
                    if self.slot_of(to) not in (HOLE, WINDY):
                        if at != cell and self.node_of[to] != node and self.slot_of(to) != ABYSS:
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

    def bone_sources(self, plate):
        """Regiões de onde o osso alcança a placa: as casas de chão da mesma
        sala na linha ou na coluna dela, a até BONE_REACH casas, com buraco,
        abismo ou chão no meio. Parede, bloqueio e os objetos em que o osso
        bate (BONE_STOPS) cortam a linha."""
        sources = set()
        room = self.room_of_cell(plate)
        for dx, dy in STEPS:
            for k in range(1, BONE_REACH + 1):
                cell = (plate[0] + dx * k, plate[1] + dy * k)
                if cell not in self.node_of or self.room_of_cell(cell) != room:
                    break
                if self.tile(cell) in BONE_STOPS:
                    break
                slot = self.slot_of(cell)
                if slot in (HOLE, WINDY, ABYSS):
                    continue
                if slot:
                    break
                sources.add(self.node_of[cell])
        return sources

    def find_gate_sources(self):
        """Região do interruptor de cada grade: um interruptor na mesma sala,
        numa região vizinha da grade. Sem ele, a grade nunca abre."""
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
            for switch in self.gate_switches[slot]:
                node = self.node_of.get(switch)
                if node in neighbors:
                    self.gate_source[slot] = node
                    break

    def find_gate_needs(self):
        """Ferramenta que cada grade exige além do interruptor: a guia, se
        nenhum bloco da sala se empurra até o interruptor e algum só chega
        puxado, encostado numa parede ou num buraco."""
        self.gate_need = {}
        for slot in self.gates:
            if slot not in self.gate_source:
                continue
            room = self.room_of_cell(self.gate_cells[slot][0])
            blocks = [b for b in self.cells_of("0") if self.room_of_cell(b) == room]
            ways = set()
            for switch in self.gate_switches[slot]:
                if self.node_of.get(switch) != self.gate_source[slot]:
                    continue
                ways |= {self.block_reaches(block, switch) for block in blocks}
            if "push" not in ways and "pull" in ways:
                self.gate_need[slot] = bit("LEASH")

    def gates_open(self, gates, reached_nodes, tools=0):
        """As grades verdes no caminho de um puxão abrem: a placa de cada uma
        já foi alcançada."""
        return all(self.plate_reached(gate, reached_nodes, tools) for gate in gates)

    def can_pass(self, edge, tools, opened, reached, open_gates=()):
        if tools & edge[2] != edge[2]:
            return False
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
        return out + self.leaps_from.get(node, []) if leaping else out

    def reachable_nodes(self, start, tools, opened, open_gates=(), stop=(), leaping=False):
        """Regiões alcançadas a partir de start. Uma passagem recusada fica
        guardada e é tentada de novo quando o alcance cresce, porque uma
        grade depende do que já foi alcançado. Com stop, a busca para assim
        que chega a uma região de stop. Com leaping, ele também pula buracos."""
        reached = {start}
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
                reached.add(edge[1])
                if edge[1] in stop:
                    return reached
                pending.extend(self.edges_out(edge[1], leaping))
            pending = refused
        return reached

    def open_gates_from(self, reached, tools):
        """Grades que já abriram de vez, com a região do interruptor alcançada
        e a ferramenta que o bloco exige."""
        return {
            slot
            for slot in self.gates
            if self.gate_source.get(slot) in reached
            and tools & self.gate_need.get(slot, 0) == self.gate_need.get(slot, 0)
        }

    def reachable_cells(self, start, tools, opened):
        """Alcance casa por casa, só para conferir o grafo. Uma grade cujo
        interruptor acaba de ser alcançado reabre a busca a partir das casas
        vizinhas dela."""
        reached = {start}
        nodes = {self.node_of[start]}
        frontier = [start]

        def reopen(cells):
            """Volta à busca nas casas já alcançadas em volta destas."""
            for x, y in cells:
                around = {(x + dx, y + dy) for dx, dy in STEPS}
                if (x, y) not in reached:
                    frontier.extend(around & reached - set(frontier))

        while True:
            while frontier:
                cell = frontier.pop()
                for target in self.targets(cell):
                    if target[0] in reached:
                        continue
                    if tools & target[1] != target[1]:
                        continue
                    if not self.gates_open(target[2], nodes, tools):
                        continue
                    if not self.can_enter_slot(
                        self.slot_of(target[0]),
                        tools,
                        opened,
                        nodes,
                        (),
                        self.node_of[target[0]],
                    ):
                        continue
                    reached.add(target[0])
                    nodes.add(self.node_of[target[0]])
                    frontier.append(target[0])
            # Uma grade verde cuja placa acaba de ser alcançada reabre a
            # busca nas casas vizinhas dela.
            for node in self.plate_sources:
                if self.plate_reached(node, nodes, tools):
                    reopen(self.node_cells(node))
            # Um puxão pela grade verde cuja placa acaba de ser alcançada
            # reabre a busca na casa de onde se lança.
            for cell, pulls in self.leash_pulls.items():
                if cell not in reached or cell in frontier:
                    continue
                for target in pulls:
                    if (
                        target[2]
                        and target[0] not in reached
                        and tools & target[1]
                        and self.gates_open(target[2], nodes, tools)
                    ):
                        frontier.append(cell)
                        break
            for slot in self.gates:
                if self.gate_source.get(slot) in nodes:
                    reopen(self.gate_cells[slot])
            if not frontier:
                return reached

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
        start = self.node_of[self.find("@")]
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
        """Uma casa de cada pedaço de chão da sala sem saída nem cristal ao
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
                    free = free or self.tile(cell) == CRYSTAL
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


def room_of(screen, rooms):
    """Sala maior que contém a tela, como (x, y, w, h), ou a própria tela."""
    for room in rooms:
        x, y, w, h = room
        if x <= screen[0] < x + w and y <= screen[1] < y + h:
            return room
    return (screen[0], screen[1], 1, 1)


def check_geometry(m, blocks, items, goal, rooms, errors):
    rooms_x = (m.width + ROOM_W - 1) // ROOM_W
    rooms_y = m.height // ROOM_H
    if m.height % ROOM_H:
        errors.append("altura do mapa não é múltipla de %d" % ROOM_H)
    counts = Counter("".join(m.rows))
    for character in counts:
        allowed = SOLID + PITS + FLOORS + LOCATIONS + SLOTS + ACTORS
        if character not in allowed:
            errors.append("caractere desconhecido %r" % character)
    if counts["@"] != 1:
        errors.append("o mapa precisa de exatamente um @")
    if counts[goal] != 1:
        errors.append("o mapa precisa de exatamente um alvo %r" % goal)
    present = set()
    for ry in range(rooms_y):
        for rx in range(rooms_x):
            cells = [
                (rx * ROOM_W + x, ry * ROOM_H + y)
                for y in range(ROOM_H)
                for x in range(ROOM_W)
            ]
            if all(m.tile(c) == " " for c in cells):
                continue
            present.add((rx, ry))
            if any(m.tile(c) == " " for c in cells):
                errors.append("sala %s tem casas vazias" % ((rx, ry),))
            room = room_of((rx, ry), rooms)
            for x in range(ROOM_W):
                for y in range(ROOM_H):
                    border = x in (0, ROOM_W - 1) or y in (0, ROOM_H - 1)
                    cell = (rx * ROOM_W + x, ry * ROOM_H + y)
                    if not border or m.tile(cell) == "#":
                        continue
                    # Abertura na borda: precisa continuar na sala vizinha.
                    if x == 0:
                        other, neighbor = (cell[0] - 1, cell[1]), (rx - 1, ry)
                    elif x == ROOM_W - 1:
                        other, neighbor = (cell[0] + 1, cell[1]), (rx + 1, ry)
                    elif y == 0:
                        other, neighbor = (cell[0], cell[1] - 1), (rx, ry - 1)
                    else:
                        other, neighbor = (cell[0], cell[1] + 1), (rx, ry + 1)
                    if room_of(neighbor, rooms) == room:
                        # Dentro de uma sala maior, a borda da tela não é borda.
                        continue
                    if m.tile(other) in "# ":
                        errors.append("porta sem continuação em %s" % (cell,))
                    # Bloqueio na borda fica na beira da tela, onde não se vê
                    # direito. Ele vai uma casa para dentro, num nicho.
                    if m.tile(cell) in SLOTS:
                        errors.append(
                            "bloqueio %s na borda da sala em %s: ponha uma casa para dentro"
                            % (m.tile(cell), cell)
                        )
    # Salas maiores: todas as telas existem, e cada duas telas vizinhas se
    # comunicam por dentro da sala.
    for room in rooms:
        x, y, w, h = room
        screens = [(x + dx, y + dy) for dy in range(h) for dx in range(w)]
        for screen in screens:
            if screen not in present:
                errors.append("sala maior %s inclui a tela vazia %s" % (room, screen))
        for sx, sy in screens:
            if sx + 1 < x + w:
                column = (sx + 1) * ROOM_W - 1
                if all(m.tile((column, sy * ROOM_H + i)) == "#" for i in range(ROOM_H)):
                    errors.append("sala maior %s tem parede inteira entre as telas em x=%d" % (room, column))
            if sy + 1 < y + h:
                line = (sy + 1) * ROOM_H - 1
                if all(m.tile((sx * ROOM_W + i, line)) == "#" for i in range(ROOM_W)):
                    errors.append("sala maior %s tem parede inteira entre as telas em y=%d" % (room, line))
    # Vagas: cada caractere forma um retângulo cheio, e o tipo existe.
    # Chão alto só se alcança pelo degrau: ele nunca encosta no chão de outro
    # nível (pedido de Marcelo em 2026-11-12, depois de subir por trás numa
    # plataforma da Galeria).
    levels = {".": 0, ":": 1, "^": 2}
    for y, row in enumerate(m.rows):
        for x, c in enumerate(row):
            for nx, ny in ((x + 1, y), (x, y + 1)):
                if ny < len(m.rows) and nx < len(m.rows[ny]):
                    d = m.rows[ny][nx]
                    if c in levels and d in levels and levels[c] != levels[d]:
                        errors.append("chão de níveis diferentes encostado em (%d, %d)" % (x, y))

    for slot in sorted(set(c for c in "".join(m.rows) if c in SLOTS)):
        cells = [(x, y) for y, row in enumerate(m.rows) for x, c in enumerate(row) if c == slot]
        if blocks.get(slot) in MECH_TYPES:
            check_mech_slot(m, slot, blocks[slot], errors)
            continue
        (left, top), w, h = bounds(cells)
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
        if kind in LEDGES:
            if h != LEDGES[kind]:
                errors.append(
                    "degrau %s precisa ocupar %d linha(s), ocupa %d" % (slot, LEDGES[kind], h)
                )
            for x in range(left, left + w):
                above = m.tile((x, top - 1))
                below = m.tile((x, top + h))
                # Um inimigo em cima do chão alto toma o caractere da casa, e
                # aí o nível fica a cargo de check_heights.
                if above in FLOORS and LEVELS[above] < LEDGES[kind]:
                    errors.append("degrau %s sem chão alto o bastante logo ao norte em %s" % (slot, (x, top)))
                elif above not in FLOORS and above not in ACTORS and above not in PITS:
                    errors.append("degrau %s sem chão logo ao norte em %s" % (slot, (x, top)))
                if below in "# " or below in SLOTS or below in LOCATIONS:
                    errors.append("degrau %s sem chão logo ao sul em %s" % (slot, (x, top + h - 1)))
    for slot in blocks:
        if slot not in "".join(m.rows):
            errors.append("BLOCKS cita a vaga %s, que não está no mapa" % slot)
    check_switches(m, errors)
    # Baús: chão logo ao sul, para que a espada nunca alcance um baú através de
    # uma parede ou de um bloqueio.
    map_locations = set(c for c in "".join(m.rows) if c in LOCATIONS)
    for location in map_locations:
        x, y = m.find(location)
        if m.tile((x, y + 1)) not in FLOORS:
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
    return present


def bounds(cells):
    """O canto e os lados do menor retângulo que cobre estas casas."""
    xs, ys = zip(*cells)
    return (min(xs), min(ys)), max(xs) - min(xs) + 1, max(ys) - min(ys) + 1


def check_mech_slot(m, slot, kind, errors):
    """Porta de mecanismo: cada grupo de casas vizinhas é um retângulo cheio,
    e a sala tem o objeto que abre a porta."""
    nodes = sorted(set(n for n, s in enumerate(m.node_slot) if s == slot))
    for node in nodes:
        cells = m.node_cells(node)
        where, w, h = bounds(cells)
        if w * h != len(cells):
            errors.append("vaga %s em %s não é um retângulo" % (slot, where))
        needs = ROOM_NEEDS.get(kind)
        if needs:
            room = m.room_of_cell(cells[0])
            found = any(
                m.room_of_cell(c) == room for character in needs for c in m.cells_of(character)
            )
            if not found:
                errors.append("vaga %s em %s: a sala não tem o que abre (%s)" % (slot, where, needs))


def check_switches(m, errors):
    """Mecanismo do bloco sobre o interruptor. Toda grade tem na mesma sala
    um interruptor numa região vizinha dela e um bloco pesado alinhado com o
    interruptor, com chão livre entre os dois e atrás do bloco, para o
    personagem ter de onde empurrar. Todo interruptor e todo bloco servem a
    uma grade da sala."""
    used_switches, used_blocks = set(), set()
    for slot in m.gates:
        if slot not in m.gate_source:
            errors.append("grade %s sem interruptor numa região vizinha, na mesma sala" % slot)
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
    """Sala do cristal: com a barreira azul fechada ou com a laranja, cada
    pedaço de chão da sala tem uma saída ou um cristal ao lado. O cristal pode
    trocar com o jogador em qualquer canto dela, por uma bomba deixada para
    trás ou por um golpe de inimigo, e um canto sem nenhum dos dois o prende."""
    slots = [slot for slot, kind in m.blocks.items() if kind in BARRIERS]
    rooms = {m.room_of_cell(cell) for slot in slots for cell in m.cells_of(slot)}
    for room, closed in itertools.product(sorted(rooms), BARRIERS):
        for cell in m.sealed_corners(room, closed):
            errors.append("%s fechada prende o jogador perto de %s" % (closed, cell))


def check_heights(m, errors):
    """As alturas fecham: casas vizinhas sem face de degrau entre elas estão
    no mesmo nível, e cada face separa dois níveis com a diferença certa."""
    component = {}
    levels = []
    firsts = []
    for y, row in enumerate(m.rows):
        for x, character in enumerate(row):
            cell = (x, y)
            if character in SOLID or m.is_ledge(cell) or cell in component:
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
                    if n in component or m.tile(n) in SOLID or m.is_ledge(n):
                        continue
                    component[n] = index
                    frontier.append(n)
            if len(found) > 1:
                errors.append(
                    "alturas misturadas %s na região que começa em %s: falta uma face de degrau"
                    % (sorted(found), cell)
                )
            levels.append(found.pop() if len(found) == 1 else None)
            firsts.append(cell)
    for slot in sorted(set(c for c in "".join(m.rows) if c in SLOTS)):
        kind = m.blocks.get(slot)
        if kind not in LEDGES:
            continue
        cells = [(x, y) for y, row in enumerate(m.rows) for x, c in enumerate(row) if c == slot]
        top = min(c[1] for c in cells)
        bottom = max(c[1] for c in cells)
        for x in sorted(set(c[0] for c in cells)):
            above = component.get((x, top - 1))
            below = component.get((x, bottom + 1))
            if above is None or below is None:
                continue
            if levels[above] is None or levels[below] is None:
                errors.append("degrau %s entre regiões sem nível de chão em %s" % (slot, (x, top)))
            elif levels[above] - levels[below] != LEDGES[kind]:
                errors.append(
                    "degrau %s sobe de %d para %d em %s, precisa subir %d"
                    % (slot, levels[below], levels[above], (x, top), LEDGES[kind])
                )


def check_logic(m, items, goal, goal_mask, errors):
    start = m.find("@")
    start_node = m.node_of[start]
    # Só as ferramentas que o capítulo dá, ou com que o personagem chega,
    # mudam o alcance. Testar as outras só multiplicaria as combinações
    # (com os itens novos de 2026-12-04 eram 2 elevado a 13).
    found = set(items.values())
    found |= {UPGRADES[t] for t in found if t in UPGRADES}
    relevant = [t for t in PERMANENT if t in found or m.starting & bit(t)]
    permanent_bits = [bit(t) for t in relevant]
    # Para toda combinação de ferramentas e portas abertas: o grafo concorda
    # com o alcance casa por casa, e de toda casa alcançável, mesmo pulando por
    # cima de buraco, dá para voltar ao início, ou seja, nada prende o jogador.
    trap_found = False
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
                    nodes = m.reachable_nodes(start_node, tools, opened)
                    if {m.node_of[c] for c in cells} != nodes:
                        errors.append("grafo e casas discordam com %s %s" % (tools, opened))
                    if trap_found:
                        continue
                    nodes = m.reachable_nodes(start_node, tools, opened, leaping=True)
                    open_gates = m.open_gates_from(nodes, tools)
                    # Quem chega a uma região que volta ao início também
                    # volta, então a busca para na primeira dessas.
                    returns = {start_node}
                    for node in sorted(nodes):
                        back = m.reachable_nodes(node, tools, opened, open_gates, returns, True)
                        if back & returns:
                            returns.add(node)
                        else:
                            cell = next(c for c, n in m.node_of.items() if n == node)
                            errors.append(
                                "armadilha perto de %s com ferramentas %d e portas %s"
                                % (cell, tools, sorted(opened))
                            )
                            trap_found = True
                            break
    _, _, _, order = m.settle(items, frozenset(m.locked))
    stuck = []
    if not m.is_beatable(items, goal, goal_mask, stuck):
        errors.append("o capítulo não é vencível, preso com as portas %s" % stuck)
    keys = sum(1 for item in items.values() if item == "KEY")
    if keys < len(m.locked):
        errors.append("%d chaves para %d portas trancadas" % (keys, len(m.locked)))
    return order, keys


def main(path):
    rows, blocks, items, goal, goal_mask, starting, rooms, slot_tools = parse(path)
    m = Map(rows, blocks, starting, rooms, slot_tools)
    errors = []
    present = check_geometry(m, blocks, items, goal, rooms, errors)
    check_heights(m, errors)
    check_crystals(m, errors)
    order, keys = check_logic(m, items, goal, goal_mask, errors)
    big = sum(r[2] * r[3] for r in rooms)
    print("telas: %d, salas: %d, maiores: %s" % (len(present), len(present) - big + len(rooms), rooms))
    print(
        "regiões: %d, passagens: %d, portas trancadas: %d, chaves: %d"
        % (len(m.node_slot), len(m.edges), len(m.locked), keys)
    )
    print("esferas dos baús, com todas as portas abertas:")
    for i, sphere in enumerate(order):
        print("  %d: %s" % (i, ", ".join("%s=%s" % (l, items[l]) for l in sorted(sphere))))
    for error in errors:
        print("ERRO:", error)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
