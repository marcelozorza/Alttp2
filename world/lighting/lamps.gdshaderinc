// As luzes que chegam à tela (world/lighting/lighting.gd): elas esticam a sombra de
// quem está de pé (cast_shadows.gdshader) e acendem a borda dele (body.gdshader).

const int MOST = 64;
// O que uma luz alcança além do clarão que se vê, e como ela enfraquece no caminho.
const float BEYOND = 1.5;
const float FALLOFF = 1.6;
// Quem está em cima da própria luz não tem um lado mais claro.
const float OWN = 6.0;

// O ponto do chão embaixo de cada luz, o alcance e a força, e a cor.
uniform vec4 lamps[MOST];
uniform vec4 tints[MOST] : source_color;
uniform int count = 0;
// A luz do lugar sem nenhuma delas.
uniform float ambient = 1.0;

// Com que força uma luz chega a far pixels dela.
float power_at(int lamp, float far) {
	float near = max(1.0 - far / (lamps[lamp].z * BEYOND), 0.0);
	return lamps[lamp].w * pow(near, FALLOFF);
}
