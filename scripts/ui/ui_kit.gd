class_name UIKit
extends RefCounted
## Helper pembuatan UI dari kode: tema pixel (font bitmap + 9-slice dari ui.png),
## tombol, label, panel. Semua menu memakai ini supaya tampilannya konsisten.

const PINK := Color(1.0, 0.25, 0.63)
const PURPLE := Color(0.72, 0.45, 1.0)
const CYAN := Color(0.0, 0.85, 0.9)
const YELLOW := Color(1.0, 0.85, 0.2)
const DARK := Color(0.07, 0.05, 0.12)

static var _theme: Theme


static func _box(name: String, margin_h := 8.0, margin_v := 5.0) -> StyleBoxTexture:
	var sb := StyleBoxTexture.new()
	sb.texture = Game.ui_tex(name)
	sb.texture_margin_left = 4
	sb.texture_margin_right = 4
	sb.texture_margin_top = 4
	sb.texture_margin_bottom = 4
	sb.content_margin_left = margin_h
	sb.content_margin_right = margin_h
	sb.content_margin_top = margin_v
	sb.content_margin_bottom = margin_v
	return sb


static func theme() -> Theme:
	if _theme:
		return _theme
	var t := Theme.new()
	t.default_font = Game.font
	t.default_font_size = 16
	t.set_stylebox("normal", "Button", _box("button"))
	t.set_stylebox("hover", "Button", _box("button_hover"))
	t.set_stylebox("pressed", "Button", _box("button_hover"))
	t.set_stylebox("focus", "Button", _box("button_hover"))
	t.set_stylebox("disabled", "Button", _box("button_disabled"))
	t.set_color("font_color", "Button", Color.WHITE)
	t.set_color("font_hover_color", "Button", Color.WHITE)
	t.set_color("font_pressed_color", "Button", Color.WHITE)
	t.set_color("font_focus_color", "Button", Color.WHITE)
	t.set_color("font_disabled_color", "Button", Color(0.5, 0.5, 0.55))
	t.set_stylebox("panel", "PanelContainer", _box("panel", 12, 10))
	t.set_stylebox("panel", "Panel", _box("panel", 12, 10))
	t.set_constant("outline_size", "Label", 0)
	t.set_color("font_outline_color", "Label", DARK)
	t.set_constant("separation", "VBoxContainer", 6)
	t.set_constant("separation", "HBoxContainer", 6)
	_theme = t
	return t


static func label(text: String, size := 16, color := Color.WHITE, outline := 0) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", color)
	if outline > 0:
		l.add_theme_constant_override("outline_size", outline)
		l.add_theme_color_override("font_outline_color", DARK)
	return l


static func button(text: String, cb: Callable, min_w := 150.0) -> Button:
	var b := Button.new()
	b.text = text
	b.custom_minimum_size = Vector2(min_w, 28)
	b.focus_mode = Control.FOCUS_NONE
	b.pressed.connect(func():
		Audio.play("ui_click")
		cb.call())
	return b


static func panel() -> PanelContainer:
	return PanelContainer.new()


## Overlay gelap layar penuh dengan konten terpusat.
static func overlay(alpha := 0.7) -> Control:
	var root := Control.new()
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_STOP
	var bg := ColorRect.new()
	bg.color = Color(DARK, alpha)
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.add_child(bg)
	return root


static func centered(parent: Control, child: Control) -> void:
	var c := CenterContainer.new()
	c.set_anchors_preset(Control.PRESET_FULL_RECT)
	parent.add_child(c)
	c.add_child(child)


static func icon(name: String, scale_k := 1.0) -> TextureRect:
	var tr_ := TextureRect.new()
	tr_.texture = Game.ui_tex(name)
	tr_.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	tr_.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	var r := Game.ui_rect(name)
	tr_.custom_minimum_size = r.size * scale_k
	return tr_
