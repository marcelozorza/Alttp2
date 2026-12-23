shader_type canvas_item;
render_mode blend_add;
// Raios de luz que saem de um ponto e giram devagar, atrás do Giorgino grande
// (ui/rays.gd). Alargam com a distância e somem num pontilhado, em pixels de
// arte.

// Tamanho da área e o ponto de onde saem, em pixels de arte.
uniform vec2 area = vec2(960.0, 540.0);
uniform vec2 center = vec2(480.0, 270.0);
// Onde a luz começa a cair e onde ela se acaba.
uniform float near = 60.0;
uniform float far = 520.0;
uniform float turn = 0.0;

const float RAYS = 11.0;
const float STEPS = 5.0;

// Limiar do pontilhado, a matriz de Bayer de 4 por 4.
float bayer(vec2 at) {
	return fract(at.x * 0.5 + at.y * at.y * 0.75);
}

void fragment() {
	vec2 pixel = floor(UV * area);
	vec2 at = pixel + 0.5 - center;
	float around = atan(at.y, at.x) / TAU;
	// Dois leques que giram um contra o outro, para nenhum raio ser igual, com
	// uma borda de meia-luz em cada raio.
	float wide = sin((around * RAYS + turn) * TAU);
	float thin = sin((around * (RAYS + 6.0) - turn * 1.6) * TAU);
	float beam = 0.35 * (step(0.0, wide) + step(0.35, wide)) + 0.3 * step(0.6, thin);
	float fade = clamp((far - length(at)) / (far - near), 0.0, 1.0);
	float level = bayer(floor(pixel * 0.5)) * 0.25 + bayer(pixel);
	COLOR.a *= beam * floor(fade * fade * STEPS + level) / STEPS;
}
