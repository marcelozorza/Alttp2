class_name Layers
## Camadas de colisão do jogo.
##
## Tudo o que é sólido no chão fica em SCENERY: paredes, blocos, baús, portas,
## bombas, chefes e o personagem com os pés no chão. Os inimigos comuns ficam
## em ENEMY, e o personagem no ar em AIR. Os inimigos veem SCENERY e ENEMY,
## nunca AIR, e o personagem no ar vê só SCENERY: assim ele passa por cima
## dos inimigos, e só deles (pedido de Marcelo em 2026-11-07). Os chefes veem
## as três camadas, porque ninguém pula por cima de um chefe.
##
## HOLE são as casas de buraco (world/hole_field.gd), que só os chefes veem:
## eles nunca entram num buraco, e os outros caem nele.
##
## ANCHORED marca, além de ENEMY, o inimigo que não sai do lugar, para os outros darem a
## volta nele (enemies/pursuit.gd). Nada bate nessa camada.

const SCENERY := 1
const ENEMY := 2
const AIR := 4
const HOLE := 8
const ANCHORED := 16
