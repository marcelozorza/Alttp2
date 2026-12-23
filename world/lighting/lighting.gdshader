shader_type canvas_item;
render_mode blend_disabled;
// Ilumina o mundo já desenhado com o mapa de luz (world/lighting/lighting.gd) e
// escurece de leve os cantos da tela. Até 1, a luz multiplica a cor do desenho.
// O que passa de 1 clareia, tanto menos quanto mais claro o desenho já é: o
// buraco segue escuro ao lado da tocha, e a neve não estoura.
uniform sampler2D screen : hint_screen_texture, repeat_disable, filter_nearest;
uniform float headroom = 2.0;
uniform float vignette = 0.22;

void fragment() {
	vec3 light = texture(TEXTURE, UV).rgb * headroom;
	vec3 drawn = texture(screen, SCREEN_UV).rgb;
	float slack = 1.0 - max(drawn.r, max(drawn.g, drawn.b));
	vec3 lit = drawn * (min(light, vec3(1.0)) + slack * max(light - 1.0, vec3(0.0)));
	vec2 off = (UV - 0.5) * vec2(1.0, 0.8);
	lit *= 1.0 - vignette * smoothstep(0.32, 0.72, length(off));
	COLOR = vec4(lit, 1.0);
}
