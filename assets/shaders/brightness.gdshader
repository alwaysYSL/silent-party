shader_type canvas_item;
// Kecerahan layar (pengaturan SET_BRIGHTNESS). Pakai kurva gamma, jadi bagian gelap
// terangkat lebih banyak daripada bagian terang (tidak "pucat" seperti menambah putih).
uniform sampler2D screen_tex : hint_screen_texture, filter_nearest;
uniform float brightness = 1.0;

void fragment() {
	vec3 c = texture(screen_tex, SCREEN_UV).rgb;
	c = pow(max(c, vec3(0.0)), vec3(1.0 / max(brightness, 0.1)));
	COLOR = vec4(c, 1.0);
}
