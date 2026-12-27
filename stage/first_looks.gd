class_name FirstLooks
extends Node2D
## Monta na placa de vídeo os shaders do que só aparece no meio do jogo. Ela monta cada um
## na primeira vez em que o desenha, e o quadro atrasa: a primeira parede de fogo, a primeira
## poça ou o primeiro buraco à vista davam um tranco. Um ponto de cada, embaixo da cortina
## que abre o jogo (Stage), paga essa conta antes de a tela aparecer. As constantes seguram
## os shaders montados até o jogo fechar.

const SHADERS: Array[Shader] = [
	preload("res://enemies/fire_ring.gdshader"),
	preload("res://enemies/goo_brink.gdshader"),
	preload("res://enemies/shockwave.gdshader"),
	preload("res://obstacles/fire_wall.gdshader"),
	preload("res://obstacles/puddle.gdshader"),
	preload("res://ui/rays.gdshader"),
	preload("res://world/black_hole.gdshader"),
	preload("res://world/lighting/cast_shadows.gdshader"),
	preload("res://world/lighting/still.gdshader"),
	preload("res://world/mirror.gdshader"),
	preload("res://world/pit.gdshader"),
]
## O material da sombra que desconta luz, que também se monta à parte.
const SHADE := preload("res://world/lighting/shade.tres")
const CORNER: PackedVector2Array = [Vector2.ZERO, Vector2.RIGHT, Vector2.DOWN]


func _init() -> void:
	var looks: Array[Material] = [SHADE]
	for shader: Shader in SHADERS:
		var look := ShaderMaterial.new()
		look.shader = shader
		looks.append(look)
	for look: Material in looks:
		var dot := Node2D.new()
		dot.material = look
		dot.draw.connect(dot.draw_rect.bind(Rect2(Vector2.ZERO, Vector2.ONE), Color.WHITE))
		add_child(dot)
	# O polígono liso, da sombra dos blocos soltos e da correia da guia, também se monta à parte.
	var plain := Node2D.new()
	plain.draw.connect(plain.draw_colored_polygon.bind(CORNER, Color.WHITE))
	add_child(plain)
