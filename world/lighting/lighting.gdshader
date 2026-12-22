shader_type canvas_item;
render_mode blend_mul;
// Multiplica o mundo pelo mapa de luz e escurece de leve os cantos da tela.
uniform float vignette = 0.22;

void fragment() {
	vec3 light = texture(TEXTURE, UV).rgb;
	vec2 off = (UV - 0.5) * vec2(1.0, 0.8);
	light *= 1.0 - vignette * smoothstep(0.32, 0.72, length(off));
	COLOR = vec4(light, 1.0);
}
