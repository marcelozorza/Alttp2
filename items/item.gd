class_name Item
## Itens que um baú pode conter. As ferramentas também são as chaves do mapa.
##
## As funções estáticas daqui não podem repetir o nome de um método da classe
## Script do Godot: uma função is_tool, por exemplo, é ignorada, e
## Item.is_tool(id) chama o método do Script, que não recebe argumentos e trava
## o jogo.
##
## A chave pequena abre uma porta trancada e some ao abrir, então conta como
## quantidade. A chave grande abre a porta do chefe e nunca se gasta, então
## entra no conjunto de bits junto com as ferramentas.
##
## A chama forte e a mola forte são melhorias: não ganham botão, mas mudam a
## ferramenta. A chama forte derrete o gelo grosso e queima mais, e a mola
## forte dá um pulo mais alto, que sobe o degrau duplo.
##
## As melhorias são progressivas, como no randomizer do A Link to the Past: a
## primeira mola encontrada é a mola e a segunda é a mola forte, seja qual for
## a ordem dos baús, e o mesmo vale para a chama. Sem isso, uma seed podia dar
## a mola forte antes da mola, e o jogador não pulava nem com a lógica achando
## que sim (seed travada que Marcelo pegou em 2026-11-07). O jogo e a lógica
## passam todo item por progressive antes de ganhá-lo.
##
## A bomba forte (2026-11-11) é a melhoria da bomba: a explosão abre a parede
## rachada com tábua, que a bomba comum só faz tremer. Ela fica no fim da
## lista porque o número de cada item é o bit dele nos salvamentos.
##
## A espada forte (2026-11-13) é a melhoria da espada: metade a mais de dano. A x3
## (2026-12-27), do castelo final, dá o dobro da comum (ver Sword.POWER). Elas não abrem nada,
## então ficam fora da lógica das sementes. A espada comum não é um item: ele chega com ela.
##
## O castelo final dá mais três melhorias (Marcelo, 2026-12-27): as Orelhas x2, que voam por cima
## do buraco negro (world/hole_field.gd), o Fogo x3, que derrete o gelo eterno, e a Bomba x3,
## que abre a muralha de ferro e parte a armadura do Rei de Ferro. Elas tomam o lugar da
## coleira de fusão, que combinava dois botões: as Orelhas x2 ficam com o número dela, e a
## partida salva de quem a tinha abre com elas.

## O número de cada item é o bit dele, então item novo entra no fim.
enum Id {
	NONE,
	BOMB,
	FIRE,
	SPRING,
	STRONG_FIRE,
	STRONG_SPRING,
	HEART,
	KEY,
	BOSS_KEY,
	STRONG_BOMB,
	STRONG_SWORD,
	BOOMERANG,
	FAN,
	EARS,
	LEASH,
	STRONG_EARS,
	FIERCE_FIRE,
	HEAVY_BOMB,
	FIERCE_SWORD,
}

## Itens que ficam para sempre e entram na lógica como bits: as ferramentas,
## as melhorias e a chave grande.
const PERMANENT := [
	Id.BOMB,
	Id.FIRE,
	Id.SPRING,
	Id.STRONG_FIRE,
	Id.STRONG_SPRING,
	Id.BOSS_KEY,
	Id.STRONG_BOMB,
	Id.STRONG_SWORD,
	Id.BOOMERANG,
	Id.FAN,
	Id.EARS,
	Id.LEASH,
	Id.STRONG_EARS,
	Id.FIERCE_FIRE,
	Id.HEAVY_BOMB,
	Id.FIERCE_SWORD,
]
## Os graus de cada ferramenta que melhora, do primeiro ao último.
const GRADES := {
	Id.BOMB: [Id.BOMB, Id.STRONG_BOMB, Id.HEAVY_BOMB],
	Id.FIRE: [Id.FIRE, Id.STRONG_FIRE, Id.FIERCE_FIRE],
	Id.SPRING: [Id.SPRING, Id.STRONG_SPRING],
	Id.EARS: [Id.EARS, Id.STRONG_EARS],
	Id.STRONG_SWORD: [Id.STRONG_SWORD, Id.FIERCE_SWORD],
}


## Bit do item num conjunto de ferramentas guardado como inteiro.
static func bit(id: int) -> int:
	return 1 << id


## Conjunto com estes itens.
static func bits(ids: Array) -> int:
	var tools := 0
	for id: int in ids:
		tools |= bit(id)
	return tools


static func has(tools: int, id: int) -> bool:
	return (tools & bit(id)) != 0


## A ferramenta de que o item é um grau, ou ele mesmo.
static func base_of(id: int) -> int:
	for base: int in GRADES:
		if id in GRADES[base]:
			return base
	return id


## Quantas vezes o item vale a ferramenta dele: 1, 2 ou 3. O primeiro grau da espada que se
## acha já é o x2.
static func grade(id: int) -> int:
	var base := base_of(id)
	return GRADES.get(base, [id]).find(id) + (2 if base == Id.STRONG_SWORD else 1)


## O grau da espada de quem tem estas ferramentas: 1 é a comum.
static func sword_grade(tools: int) -> int:
	return grade(shown(tools, Id.STRONG_SWORD)) if has(tools, Id.STRONG_SWORD) else 1


## O que um item vale para quem tem estas ferramentas: o primeiro grau que ainda falta, seja
## qual for o que está no baú. Com todos, ele mesmo.
static func progressive(tools: int, id: int) -> int:
	for step: int in GRADES.get(base_of(id), []):
		if not has(tools, step):
			return step
	return id


## As ferramentas depois de ganhar o item, já progressivo.
static func collect(tools: int, id: int) -> int:
	return tools | bit(progressive(tools, id))


## O item que aparece no botão e no menu: o maior grau que ele tem.
static func shown(tools: int, id: int) -> int:
	var best := id
	for step: int in GRADES.get(id, []):
		if has(tools, step):
			best = step
	return best
