shader_type canvas_item;
// Brilho que corre pelo logotipo (ui/title_art.gd): uma faixa inclinada clareia a
// face das letras e o friso dourado, e o contorno fica escuro.

// Onde a faixa está na linha de cima, em pixels de arte.
uniform float at = -1000.0;

// Quanto a faixa se inclina, meia largura do meio dela e da borda, e quanto cada uma
// clareia.
const float SLANT = 0.6;
const vec2 HALF = vec2(9.0, 21.0);
const vec2 GAIN = vec2(0.7, 0.3);
const vec3 SHINE = vec3(1.0, 0.99, 0.96);

void fragment() {
	vec2 pixel = floor(UV * vec2(textureSize(TEXTURE, 0)));
	float away = abs(pixel.x + pixel.y * SLANT - at);
	float gain = away < HALF.x ? GAIN.x : (away < HALF.y ? GAIN.y : 0.0);
	float light = max(COLOR.r, max(COLOR.g, COLOR.b));
	COLOR.rgb = mix(COLOR.rgb, SHINE, gain * smoothstep(0.6, 0.85, light));
}
