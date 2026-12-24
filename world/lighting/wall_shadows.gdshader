shader_type canvas_item;
render_mode blend_mul;
// A sombra que o sol faz das paredes e dos degraus no chão da sala
// (world/lighting/cast_shadows.gd).

#include "res://world/lighting/sun.gdshaderinc"

varying vec2 at;

void vertex() {
	at = VERTEX;
}

void fragment() {
	COLOR = vec4(is_behind_wall(at, 0.0, 0.0) ? sunless : vec3(1.0), 1.0);
}
