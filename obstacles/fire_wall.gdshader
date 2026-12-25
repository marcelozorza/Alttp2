shader_type canvas_item;
// Parede de fogo (obstacles/fire_wall.gd): um fogo só, do tamanho da passagem. O leito é
// a faixa do chão que arde, e dele saem as línguas, de trás para a frente. A base de cada
// uma se funde com o que já queima ali, e a ponta cobre o que fica atrás dela. Cada pixel
// tem um calor, e o calor escolhe o tom da rampa. Embaixo fica o chão queimado, que o fogo
// apagado deixa à vista por alguns segundos, com as brasas que esfriam nele. Tudo é medido
// em pixels de arte, a partir do canto da parede.

#include "res://util/noise.gdshaderinc"

// Os tons do fogo, do escuro ao claro, em blocos iguais.
uniform sampler2D ramp : filter_nearest, repeat_disable;
// Os lados da parede.
instance uniform vec2 area = vec2(96.0, 48.0);
// Segundos de jogo, para o fogo parar com ele.
instance uniform float seconds = 0.0;
// Quanto do fogo ainda queima, de 0 a 1.
instance uniform float force = 1.0;
// O vento que dobra as línguas. Com 1, a ponta deita tanto quanto a língua sobe.
instance uniform vec2 wind = vec2(0.0);
// O que muda o desenho de uma parede para a outra.
instance uniform float seed = 0.0;
// O tom mais escuro do piso, para o chão queimado, e quanto dele ainda se vê.
instance uniform vec4 soot : source_color = vec4(0.0);
// Segundos desde que o fogo apagou, para as brasas.
instance uniform float spent = 0.0;

const float DENSITY = 1.5;
const float TONES = 6.0;
// O calor em que cada tom começa, do vermelho ao creme. Abaixo do primeiro não há fogo.
const float CUTS[5] = {0.0, 0.2, 0.4, 0.64, 0.92};
// Faixa de calor em que dois corpos vizinhos se fundem.
const float MELT = 0.45;
// Até que altura a língua ainda é do corpo do fogo, e de onde em diante ela é só dela.
const vec2 OWN = vec2(0.28, 0.62);
// A maior altura de uma língua, em alturas dela.
const float REACH = 1.4;
// Quanto do fogo falta para o primeiro canto apagar. Os outros resistem mais.
const float UNEVEN = 0.6;
// Lado da casa em que cabe uma brasa, e o dela.
const float EMBER_LOT = 6.0;
const float EMBER = 2.0;

varying vec2 world;

void vertex() {
	world = VERTEX * DENSITY;
}

// Os quatro números que fazem uma língua diferente das outras.
vec4 luck_of(vec2 place) {
	vec2 at = place * vec2(1.0, 3.0) + seed;
	return vec4(
		hash(at + vec2(7.0, 11.0)),
		hash(at + vec2(14.0, 22.0)),
		hash(at + vec2(21.0, 33.0)),
		hash(at + vec2(28.0, 44.0))
	);
}

// Quanto do fogo ainda queima num ponto do leito, porque ele apaga aos pedaços.
float left_at(vec2 at) {
	return clamp(force * (1.0 + UNEVEN) - UNEVEN * noise(at / 18.0 + seed), 0.0, 1.0);
}

// Calor do leito. De frente ele é uma faixa deitada, e de lado, uma em pé.
float bed_heat(vec2 at, vec4 bed, bool ahead) {
	float along = ahead ? at.x : at.y;
	float slow = noise(vec2(along / 12.0 + 5.0 + seed, seconds * 2.2 + 3.0)) * 2.0 - 1.0;
	float fast = noise(vec2(along / 7.0 + 40.0 + seed, seconds * 4.0 + 9.0)) * 2.0 - 1.0;
	float across;
	float past;
	if (ahead) {
		across = (at.y - bed.w + 8.0 + max(slow, -0.3) * 3.0) / (10.0 + fast * 2.0);
		past = max(bed.x + 6.0 - at.x, at.x - bed.z + 6.0) / 7.0;
	} else {
		across = (at.x - (bed.x + bed.z) / 2.0 + slow * 3.0) / (13.0 + fast * 2.0);
		past = max(bed.y - at.y, at.y - bed.w + 4.0) / 6.0;
	}
	past = max(past, 0.0);
	float heat = (1.0 - across * across - past * past) * (1.0 + 0.1 * slow + 0.06 * fast);
	return max(heat - 1.4 * (1.0 - left_at(at)), -1.0);
}

// Calor de uma língua num ponto, com a altura dele nela em up.
float tongue_heat(vec2 at, vec2 foot, vec2 size, float lean, vec4 luck, out float up) {
	float high = (foot.y - at.y) / size.y;
	up = clamp(high, 0.0, 1.0);
	if (high > 1.0 || at.y > foot.y + 5.0) {
		return -1.0;
	}
	float turn = (seconds * (1.05 + 0.5 * luck.x) + luck.y) * TAU;
	float sway = sin(turn - up * 4.2 + luck.z * 6.0) * 0.45;
	sway += sin(turn * 2.0 - up * 7.0 + luck.x * 9.0) * 0.22;
	float middle = foot.x + sway * up * size.x + lean * pow(up, 1.5) * size.y;
	float wide;
	if (at.y > foot.y) {
		float below = (at.y - foot.y) / 5.0;
		wide = 0.92 * sqrt(1.0 - below * below);
	} else {
		float belly = (up - 0.22) / 0.8;
		wide = sqrt(max(1.0 - belly * belly, 0.0)) * pow(1.18 - up, 0.75);
		wide *= 1.0 + (0.08 + 0.8 * up * up * up) * sin(turn * 2.0 - up * 8.0 + luck.y * 9.0);
	}
	wide *= size.x;
	if (wide < 0.7) {
		return -1.0;
	}
	float off = (at.x - middle) / wide;
	return max((1.0 - off * off) * (0.88 - 0.56 * up), -1.0);
}

// Tom de uma fagulha que passa pelo ponto, ou zero. Cada uma sobe do leito, encolhe e
// recomeça noutro lugar.
float spark_tone(vec2 at, vec4 bed) {
	int count = int(max(area.x, area.y) / 24.0);
	for (int i = 0; i < count; i++) {
		float turn = seconds * 0.7 + hash(vec2(float(i) + 5.0, seed));
		float age = fract(turn);
		vec2 lot = vec2(float(i), floor(turn));
		vec3 luck = vec3(hash(lot + 3.0), hash(lot + 17.0), hash(lot + 31.0));
		vec2 spot = mix(bed.xy, bed.zw, luck.xy) - vec2(0.0, 16.0 + (46.0 + 34.0 * luck.z) * age);
		spot += vec2(sin(age * 7.0 + luck.z * 9.0) * 5.0, 0.0) + wind * age * 60.0;
		vec2 off = abs(at - floor(spot));
		if (luck.z < force && max(off.x, off.y) < (age < 0.55 ? 1.5 : 1.0)) {
			return 5.0 - floor(age * 4.0);
		}
	}
	return 0.0;
}

// Quanto o chão queimou num ponto: passa um pouco do leito, com a borda roída, e para na
// parede de cada lado da passagem.
float burnt(vec2 at, vec4 bed, bool ahead) {
	vec2 half_size = ahead ? vec2((bed.z - bed.x) / 2.0 + 6.0, 15.0) : vec2(19.0, (bed.w - bed.y) / 2.0 + 6.0);
	vec2 center = ahead ? vec2(area.x / 2.0, bed.w - 7.0) : (bed.xy + bed.zw) / 2.0;
	vec2 past = max(abs(at - center) - half_size + 14.0, 0.0) / 14.0;
	float side = ahead ? min(at.x, area.x - at.x) : min(at.y, area.y - at.y);
	float bite = 0.6 * noise(at / 5.0 + seed) + 0.4 * noise(at / 2.5 + seed * 2.0);
	return side < 0.0 ? 0.0 : 1.35 - dot(past, past) - bite;
}

// Tom de uma brasa no ponto, ou zero. As do meio esfriam por último.
float ember_tone(vec2 at, float burn) {
	vec2 lot = floor(at / EMBER_LOT);
	vec2 corner = floor(vec2(hash(lot + seed), hash(lot + 9.0 + seed)) * (EMBER_LOT - EMBER + 1.0));
	vec2 off = at - lot * EMBER_LOT - corner;
	if (off.x < 0.0 || off.y < 0.0 || off.x > EMBER || off.y > EMBER) {
		return 0.0;
	}
	float luck = hash(lot + 21.0 + seed);
	return luck > 0.34 ? 0.0 : max(floor(2.0 + 4.0 * burn - spent * (1.4 + 7.0 * luck)), 0.0);
}

void fragment() {
	vec2 at = floor(world) + 0.5;
	bool ahead = area.x >= area.y;
	// O leito, de canto a canto, e as línguas dele: uma por casa de gap.
	vec4 bed = ahead ? vec4(2.0, 24.0, area - vec2(2.0, 3.0)) : vec4(14.0, 6.0, area - vec2(14.0, 4.0));
	vec2 gap = ahead ? vec2(15.0, 11.0) : vec2(30.0, 16.0);
	vec2 size = ahead ? vec2(10.5, 62.0) : vec2(9.5, 48.0);
	ivec2 count = ivec2(max(round((bed.zw - bed.xy) / gap), vec2(1.0)));
	gap = (bed.zw - bed.xy) / vec2(count);
	vec2 center = (bed.xy + bed.zw) / 2.0;

	float heat = bed_heat(at, bed, ahead);
	float rise = clamp((bed.w - at.y) / size.y, 0.0, 1.0);
	int column = int(floor((at.x - bed.x - wind.x * pow(rise, 1.5) * size.y) / gap.x));
	int row = max(int(floor((at.y - 5.0 - bed.y) / gap.y - 0.8)), 0);
	int last_row = min(row + int(ceil(size.y * REACH / gap.y)) + 1, count.y - 1);
	for (int j = row; j <= last_row; j++) {
		for (int i = max(column - 2, 0); i <= min(column + 2, count.x - 1); i++) {
			vec4 luck = luck_of(vec2(float(i), float(j)));
			vec2 foot = bed.xy + (vec2(float(i), float(j)) + 0.5 + (luck.xy - 0.5) * vec2(0.7, 0.6)) * gap;
			float lean;
			float tall = size.y * (0.7 + 0.45 * luck.z);
			if (ahead) {
				// As da ponta são mais baixas e abrem para fora.
				float out_there = (foot.x - center.x) / (center.x - bed.x);
				lean = 0.44 * sign(out_there) * max(abs(out_there) - 0.6, 0.0);
				tall *= 0.72 + 0.28 * min(min(foot.x - bed.x, bed.z - foot.x) / 18.0, 1.0);
			} else {
				// De lado elas vão em zigue-zague, cada uma aberta para o lado dela.
				foot.x = center.x + (j % 2 == 0 ? -4.0 : 4.0) * (1.0 + luck.x);
				lean = 0.03 * (foot.x - center.x);
			}
			float left = left_at(foot);
			if (left <= 0.0) {
				continue;
			}
			tall *= left * (1.0 - wind.y * (wind.y < 0.0 ? 0.2 : 0.5));
			tall *= 0.86 + 0.14 * sin((seconds * (1.05 + 0.5 * luck.x) + luck.y) * TAU + luck.z * 9.0);
			float wide = size.x * (0.85 + 0.35 * luck.w) * (0.5 + 0.5 * left);
			float up;
			float own = tongue_heat(at, foot, vec2(wide, tall), lean + wind.x, luck, up);
			float both = max(MELT - abs(heat - own), 0.0);
			float melted = max(heat, own);
			if (melted > -0.5) {
				melted += both * both / (4.0 * MELT);
			}
			heat = own > 0.0 ? mix(melted, own, smoothstep(OWN.x, OWN.y, up)) : melted;
		}
	}
	float tone = 0.0;
	for (int i = 0; i < 5; i++) {
		tone += heat > CUTS[i] ? 1.0 : 0.0;
	}
	float burn = burnt(at, bed, ahead);
	if (tone == 0.0 && burn > 0.35 && spent > 0.0) {
		tone = min(ember_tone(at, burn), 5.0);
	}
	if (tone == 0.0) {
		tone = spark_tone(at, bed);
	}
	if (tone > 0.0) {
		COLOR = texture(ramp, vec2((tone + 0.5) / TONES, 0.5));
	} else {
		// O miolo da mancha é mais escuro que a borda dela.
		COLOR = vec4(soot.rgb, soot.a * (burn > 0.45 ? 0.72 : burn > 0.12 ? 0.4 : 0.0));
	}
}
