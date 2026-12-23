shader_type canvas_item;
// Vento na folhagem: o alto do desenho balança, e o pé fica parado. Como a
// arte não é filtrada, cada linha anda pixels inteiros. A fase vem da posição
// de cada planta, então o vento corre pelo mundo em ondas. Quem está perto do
// personagem deita para longe dele, e volta quando ele passa.

uniform float ticks = 0.0;
// Quanto balança cada pixel de altura.
uniform float strength = 0.012;
// Pés do personagem, no mundo. Longe de tudo, ninguém deita.
uniform vec2 walker = vec2(-9999.0);

// Até onde ele empurra, em pixels do mundo, e quanto deita e abaixa cada pixel
// de altura.
const float REACH = 24.0;
const float LEAN = 0.75;
const float DUCK = 0.35;

void vertex() {
	vec2 at = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xy;
	float tall = max(0.0, -VERTEX.y);
	float phase = at.x * 0.021 + at.y * 0.013;
	float wind = sin(ticks * 0.021 - phase) + 0.5 * sin(ticks * 0.047 - phase * 2.3);
	vec2 gap = at - walker;
	float push = 1.0 - smoothstep(0.3, 1.0, length(gap * vec2(1.0, 1.5)) / REACH);
	VERTEX.x += tall * (wind * strength + push * LEAN * clamp(gap.x / 7.0, -1.0, 1.0));
	VERTEX.y += tall * push * DUCK;
}
