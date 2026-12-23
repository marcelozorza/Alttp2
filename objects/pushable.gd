class_name Pushable
extends MomentumBody
## Objeto que pode ser empurrado andando e arremessado com batidas fortes.
##
## A massa define o comportamento. Mais leve que o personagem, é empurrado com
## facilidade e voa longe numa batida. Mais pesado, anda devagar quando
## empurrado e devolve a batida para o personagem.

const SHADOW_WIDTH := 34.0


func _ready() -> void:
	# Arremessado, bate em paredes e em inimigos.
	collision_layer = Layers.SCENERY
	collision_mask = Layers.SCENERY | Layers.ENEMY


func _physics_process(delta: float) -> void:
	velocity = velocity.move_toward(Vector2.ZERO, friction * delta)
	if velocity != Vector2.ZERO:
		move_with_impacts()


func _draw() -> void:
	GroundShadow.draw(self, Vector2(0.0, -2.0), SHADOW_WIDTH)
