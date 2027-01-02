class_name Slots
## Conta quem ocupa lugar na placa de vídeo, para os testes. Cada nó cujo material tem
## uniformes por instância (`instance uniform`) ocupa um dos 256 lugares que ela reserva, à
## vista ou não. Quem fica sem lugar lê zero em todos: com o corpo, era só o contorno na tela.

const MOST := 256
## O que um lugar pode ocupar com tudo parado. Sobra outro tanto para o que a luta cria e para
## o que duas telas dividem.
const AT_REST := MOST / 2

## Se cada shader ocupa lugar, para não ler o código dele de novo.
static var _known := {}


static func used(root: Node) -> int:
	var total := 0
	for item: CanvasItem in root.find_children("*", "CanvasItem", true, false):
		var look := item.material as ShaderMaterial
		if look and look.shader:
			total += int(takes(look.shader))
	return total


static func takes(shader: Shader) -> bool:
	if shader not in _known:
		_known[shader] = _reads_own(shader.code, [])
	return _known[shader]


## Verdadeiro para o código com um uniforme por instância que vale para ele, contando o que ele
## inclui. defined são os #define até ali.
static func _reads_own(code: String, defined: Array[String]) -> bool:
	# Para cada #ifdef ou #ifndef aberto, se o trecho de agora vale.
	var open: Array[bool] = []
	for line: String in code.split("\n"):
		var words := line.strip_edges().split(" ", false)
		if words.is_empty():
			continue
		match words[0]:
			"#ifdef":
				open.append(words[1] in defined)
			"#ifndef":
				open.append(words[1] not in defined)
			"#else":
				open.append(not open.pop_back())
			"#endif":
				open.pop_back()
			"#define":
				defined.append(words[1])
			"#include":
				var part := load(line.get_slice('"', 1)) as ShaderInclude
				if false not in open and _reads_own(part.code, defined):
					return true
			"instance":
				if false not in open:
					return true
	return false
