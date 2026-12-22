shader_type canvas_item;
// Vento na folhagem: o alto do desenho balança, e o pé fica parado. Como a
// arte não é filtrada, cada linha anda pixels inteiros. O material é um só
// para todas as plantas, e a fase vem da posição de cada uma.

uniform float ticks = 0.0;
// Quanto balança cada pixel de altura.
uniform float strength = 0.012;

void vertex() {
	vec2 at = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xy;
	float phase = at.x * 0.021 + at.y * 0.013;
	float wind = sin(ticks * 0.021 - phase) + 0.5 * sin(ticks * 0.047 - phase * 2.3);
	VERTEX.x += wind * strength * max(0.0, -VERTEX.y);
}
