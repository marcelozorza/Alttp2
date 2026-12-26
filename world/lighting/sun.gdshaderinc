// O chão e o sol, para as sombras (cast_shadows.gdshader e wall_shadows.gdshader) e
// para quem entra nelas (body.gdshader).

const float TILE = 32.0;

// Uma casa por ponto. No vermelho, a altura do chão: zero no buraco e um na parede.
// No verde, quanto da sombra das tochas aparece.
uniform sampler2D ground : hint_default_white, filter_nearest, repeat_disable;
// Onde o chão já está na sombra do sol, em transparência.
uniform sampler2D shade : hint_default_transparent, filter_linear, repeat_disable;
// O tamanho do mapa, em pixels do mundo.
uniform vec2 area = vec2(1.0);
// Para onde vai a sombra de cada pixel de altura com o sol, ou zero sem ele, e o que
// sobra da cor nela.
uniform vec2 sun = vec2(0.0);
uniform vec3 sunless : source_color = vec3(1.0);

float height_at(vec2 cell) {
	return textureLod(ground, (cell + 0.5) * TILE / area, 0.0).r;
}

// A altura do chão em que pisa quem tem o pé em foot. Quem está na beira de um buraco
// tem o pé um pouco para fora: o que o segura é o meio da base.
float level_under(vec2 foot) {
	float level = height_at(floor((foot - vec2(0.0, 1.0)) / TILE));
	return level > 0.0 ? level : height_at(floor((foot - vec2(0.0, 8.0)) / TILE));
}

// Verdadeiro no ponto do chão que uma parede, da altura de uma casa, ou um chão mais
// alto tapa do sol. O caminho de volta até a ponta da sombra cruza no máximo três
// casas. O que está a high pixels do chão, nesse caminho, só vê as que passam dele.
// mine é a altura do chão em que ele pisa, ou zero: a borda desse chão, vista do buraco
// ao lado, não o tapa.
bool is_behind_wall(vec2 at, float high, float mine) {
	vec2 cell = floor(at / TILE);
	vec2 climb = (at / TILE - cell) / sun;
	vec2 first = cell - (climb.x < climb.y ? vec2(1.0, 0.0) : vec2(0.0, 1.0));
	float here = max(height_at(cell), mine) + 0.01;
	float low = min(climb.x, climb.y);
	if (low < 1.0 && low * TILE >= high && height_at(first) > here) {
		return true;
	}
	low = max(climb.x, climb.y);
	return low < 1.0 && low * TILE >= high && height_at(cell - 1.0) > here;
}
