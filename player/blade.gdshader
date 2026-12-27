shader_type canvas_item;
// O rastro do golpe e a carga (player/sword.gd), na cor da espada que ele tem.

#include "res://player/blade.gdshaderinc"

uniform int grade = 1;

// A carga e o giro são de ouro. Com a espada de ouro eles sumiriam no resto, e por isso ficam um
// passo mais quentes que ela, em brasa.
const vec3 GOLD[4] = {
	vec3(0.725, 0.451, 0.133), vec3(0.902, 0.647, 0.192), vec3(0.984, 0.831, 0.369),
	vec3(1.0, 0.957, 0.722)
};
const vec3 EMBER[4] = {
	vec3(0.663, 0.173, 0.133), vec3(0.898, 0.341, 0.114), vec3(1.0, 0.580, 0.165),
	vec3(1.0, 0.812, 0.322)
};

vec3 heated(vec3 color) {
	for (int i = 0; i < 4; i++) {
		if (distance(color, GOLD[i]) < SAME) {
			return EMBER[i];
		}
	}
	return color;
}

void fragment() {
	COLOR.rgb = forged(grade > 2 ? heated(COLOR.rgb) : COLOR.rgb, grade);
}
