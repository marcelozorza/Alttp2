// A lâmina da espada melhorada (Sword.grade): azul na x2 e de ouro na x3.
//
// O Giorgino e o rastro do golpe são desenhados uma vez só, com a lâmina de aço. A cor nova entra
// na hora de desenhar, no lugar do aço, porque outra folha inteira dele para cada espada custaria
// memória à toa. Nos quadros dele, só a lâmina tem estes tons.

const int TONES = 5;
// Do lado da sombra ao fio: os tons do aço, em tools/pixel/palette.py.
const vec3 STEEL[5] = {
	vec3(0.243, 0.290, 0.439), vec3(0.400, 0.467, 0.620), vec3(0.592, 0.671, 0.788),
	vec3(0.788, 0.851, 0.918), vec3(0.965, 0.988, 1.0)
};
// Os que entram no lugar: cinco da x2 e cinco da x3.
const vec3 FORGED[10] = {
	vec3(0.114, 0.184, 0.439), vec3(0.165, 0.325, 0.659), vec3(0.247, 0.518, 0.847),
	vec3(0.435, 0.729, 0.945), vec3(0.925, 0.984, 1.0),
	vec3(0.502, 0.263, 0.122), vec3(0.725, 0.451, 0.133), vec3(0.902, 0.647, 0.192),
	vec3(0.984, 0.831, 0.369), vec3(1.0, 0.957, 0.722)
};
// Quanto uma cor da folha pode se afastar da paleta, que ela guarda em 8 bits.
const float SAME = 0.012;

vec3 forged(vec3 color, int grade) {
	if (grade > 1) {
		for (int i = 0; i < TONES; i++) {
			if (distance(color, STEEL[i]) < SAME) {
				return FORGED[(grade - 2) * TONES + i];
			}
		}
	}
	return color;
}
