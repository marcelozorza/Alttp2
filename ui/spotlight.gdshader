shader_type canvas_item;
// Véu com um círculo aberto em volta de um ponto (ui/spotlight.gd). A borda do
// círculo cai em degraus, em pixels de arte.

// Meio e raio do círculo, em pixels de arte.
uniform vec2 center = vec2(480.0, 270.0);
uniform float radius = 700.0;

const vec2 SCREEN = vec2(960.0, 540.0);
const float SOFT = 72.0;
const float STEPS = 6.0;

void fragment() {
	vec2 at = floor(UV * SCREEN) + 0.5;
	float away = (distance(at, center) - radius) / SOFT;
	COLOR.a *= clamp(ceil(away * STEPS) / STEPS, 0.0, 1.0);
}
