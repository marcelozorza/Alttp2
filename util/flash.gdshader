shader_type canvas_item;
// Clarão de golpe: mistura o desenho com uma cor chapada. Todos os
// personagens usam o mesmo material, e cada um tem a sua cor, então o desenho
// segue num lote só.
instance uniform vec4 flash : source_color = vec4(1.0, 1.0, 1.0, 0.0);

void fragment() {
	COLOR.rgb = mix(COLOR.rgb, flash.rgb, flash.a);
}
