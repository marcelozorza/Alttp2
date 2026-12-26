shader_type canvas_item;
// Parede de fogo (obstacles/fire_wall.gd), com o corpo de util/fire.gdshaderinc. De frente é um
// fogo só, com o leito de um canto ao outro da passagem. De lado é uma fila de fogueiras, porque
// um leito em pé, com as línguas em zigue-zague, parecia uma trança. Embaixo fica o chão
// queimado, que o fogo apagado deixa à vista por alguns segundos, com as brasas que esfriam
// nele. Tudo é medido a partir do canto da parede.

#include "res://util/fire.gdshaderinc"

// Os lados da parede.
instance uniform vec2 area = vec2(96.0, 48.0);
// Quanto do fogo ainda queima, de 0 a 1.
instance uniform float force = 1.0;

// A maior altura de uma língua, em alturas dela, de frente e de lado.
const float REACH = 1.4;
const float FIRE_REACH = 1.7;
// De lado, a distância entre duas fogueiras, a cama e a língua de cada uma e a largura da
// faixa em que elas se espalham em volta do meio da passagem.
const float FIRE_GAP = 36.0;
const vec2 FIRE_BED = vec2(18.0, 9.0);
const vec2 FIRE_TONGUE = vec2(9.5, 48.0);
const float FIRE_SPREAD = 12.0;
// Quanto do fogo falta para o primeiro canto apagar. Os outros resistem mais.
const float UNEVEN = 0.6;

// Quanto do fogo ainda queima num ponto do leito, porque ele apaga aos pedaços.
float left_at(vec2 at) {
	return clamp(force * (1.0 + UNEVEN) - UNEVEN * noise(at / 18.0 + seed), 0.0, 1.0);
}

// O calor de um ponto com mais uma língua, do tamanho que ela tem com o que falta do fogo.
float with_part(float heat, vec2 at, vec2 foot, vec2 size, float lean, vec4 luck) {
	float left = left_at(foot);
	if (left <= 0.0) {
		return heat;
	}
	size *= vec2(0.5 + 0.5 * left, left * height_now(luck, wind));
	return with_tongue(heat, at, foot, size, lean + wind.x, luck, 1.0);
}

// O tremor do leito ao longo dele: um lento e um ligeiro, de -1 a 1.
vec2 shiver(float along) {
	float slow = noise(vec2(along / 12.0 + 5.0 + seed, seconds * 2.2 + 3.0));
	float fast = noise(vec2(along / 7.0 + 40.0 + seed, seconds * 4.0 + 9.0));
	return vec2(slow, fast) * 2.0 - 1.0;
}

// Calor do leito da parede de frente, uma faixa deitada de canto a canto.
float bed_heat(vec2 at, vec4 bed) {
	vec2 shake = shiver(at.x);
	float across = (at.y - bed.w + 8.0 + max(shake.x, -0.3) * 3.0) / (10.0 + shake.y * 2.0);
	float past = max(max(bed.x + 6.0 - at.x, at.x - bed.z + 6.0) / 7.0, 0.0);
	float heat = (1.0 - across * across - past * past) * (1.0 + 0.1 * shake.x + 0.06 * shake.y);
	return max(heat - 1.4 * (1.0 - left_at(at)), -1.0);
}

// Calor de um ponto da parede de frente: o leito e as línguas dele, uma por casa de gap.
float front_heat(vec2 at, vec4 bed) {
	vec2 gap = vec2(15.0, 11.0);
	vec2 size = vec2(10.5, 62.0);
	ivec2 count = ivec2(max(round((bed.zw - bed.xy) / gap), vec2(1.0)));
	gap = (bed.zw - bed.xy) / vec2(count);
	float center = (bed.x + bed.z) / 2.0;
	float heat = bed_heat(at, bed);
	float rise = clamp((bed.w - at.y) / size.y, 0.0, 1.0);
	int column = int(floor((at.x - bed.x - wind.x * pow(rise, 1.5) * size.y) / gap.x));
	int row = max(int(floor((at.y - 5.0 - bed.y) / gap.y - 0.8)), 0);
	int last_row = min(row + int(ceil(size.y * REACH / gap.y)) + 1, count.y - 1);
	for (int j = row; j <= last_row; j++) {
		for (int i = max(column - 2, 0); i <= min(column + 2, count.x - 1); i++) {
			vec4 luck = luck_of(vec2(float(i), float(j)));
			vec2 foot = bed.xy + (vec2(float(i), float(j)) + 0.5 + (luck.xy - 0.5) * vec2(0.7, 0.6)) * gap;
			// As da ponta são mais baixas e abrem para fora.
			float out_there = (foot.x - center) / (center - bed.x);
			float lean = 0.44 * sign(out_there) * max(abs(out_there) - 0.6, 0.0);
			float tall = size.y * (0.7 + 0.45 * luck.z);
			tall *= 0.72 + 0.28 * min(min(foot.x - bed.x, bed.z - foot.x) / 18.0, 1.0);
			heat = with_part(heat, at, foot, vec2(size.x * (0.85 + 0.35 * luck.w), tall), lean, luck);
		}
	}
	return heat;
}

// Calor de um ponto da parede de lado: uma fila de fogueiras de tamanhos diferentes, de trás
// para a frente. Cada uma tem a cama dela, duas línguas que abrem para fora e a do meio, mais
// alta, na frente das duas.
float side_heat(vec2 at, vec4 bed) {
	int count = int(max(round((bed.w - bed.y) / FIRE_GAP), 1.0));
	float gap = (bed.w - bed.y) / float(count);
	float heat = -1.0;
	// Só as que chegam a este ponto, com a cama ou com as línguas.
	int row = max(int(floor((at.y - bed.y - FIRE_BED.y * 2.5) / gap - 0.5)), 0);
	int last_row = min(int(floor((at.y - bed.y + FIRE_TONGUE.y * FIRE_REACH) / gap)), count - 1);
	for (int j = row; j <= last_row; j++) {
		vec4 own = luck_of(vec2(5.0, float(j)));
		float big = mix(0.85, 1.25, own.z);
		vec2 middle = vec2((bed.x + bed.z) / 2.0 + (own.x - 0.5) * FIRE_SPREAD, bed.y + FIRE_BED.y);
		vec2 shake = shiver(at.y) * 2.0;
		vec2 off = at - middle - vec2(-shake.x, (float(j) + 0.5) * gap);
		off /= FIRE_BED * big + vec2(shake.y, 0.0);
		heat = max(heat, 1.0 - dot(off, off) - 1.4 * (1.0 - left_at(at)));
		for (int i = 0; i < 3; i++) {
			float side = i < 2 ? float(i * 2 - 1) : 0.0;
			vec4 luck = luck_of(vec2(side, float(j)));
			vec2 foot = middle + vec2(0.0, (float(j) + 0.4 + 0.2 * luck.y) * gap);
			vec2 size = FIRE_TONGUE * vec2(0.5 + 0.5 * big, big);
			float lean = side * 0.14 * (0.4 + luck.y);
			if (i < 2) {
				foot.x += side * mix(9.0, 13.0, luck.x) * (0.4 + 0.6 * big);
				size *= vec2(mix(0.85, 1.05, luck.w), mix(0.6, 0.95, luck.z));
			} else {
				foot += vec2((luck.x - 0.5) * 6.0, 4.0);
				size *= vec2(mix(1.2, 1.5, luck.w), mix(1.0, 1.35, luck.z));
			}
			heat = with_part(heat, at, foot, size, lean, luck);
		}
	}
	return heat;
}

// Tom da fagulha que passa pelo ponto, ou zero.
float any_spark(vec2 at, vec4 bed) {
	int count = int(max(area.x, area.y) / 24.0);
	for (int i = 0; i < count; i++) {
		vec4 spark = spark_of(float(i));
		float tone = spark_tone(at, mix(bed.xy, bed.zw, spark.xy), spark);
		if (tone > 0.0 && spark.z < force) {
			return tone;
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

void fragment() {
	vec2 at = floor(world) + 0.5;
	bool ahead = area.x >= area.y;
	// O leito, de canto a canto.
	vec4 bed = ahead ? vec4(2.0, 24.0, area - vec2(2.0, 3.0)) : vec4(14.0, 6.0, area - vec2(14.0, 4.0));
	float heat = ahead ? front_heat(at, bed) : side_heat(at, bed);
	float tone = tone_of(heat);
	float burn = burnt(at, bed, ahead);
	if (tone == 0.0 && burn > 0.35 && spent > 0.0) {
		tone = min(ember_tone(at, burn), 5.0);
	}
	if (tone == 0.0) {
		tone = any_spark(at, bed);
	}
	if (tone > 0.0) {
		COLOR = fire_color(tone);
	} else {
		// O miolo da mancha é mais escuro que a borda dela.
		COLOR = vec4(soot.rgb, soot.a * (burn > 0.45 ? 0.72 : burn > 0.12 ? 0.4 : 0.0));
	}
}
