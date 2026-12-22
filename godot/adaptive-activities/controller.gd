extends Control

var receiver: JavaScriptObject
var bridge: JavaScriptObject
var layout: VBoxContainer
var feedback: Label
var item_id: String = ""
var visual_resources: Dictionary = {}

func _ready() -> void:
	var activity_theme := Theme.new()
	activity_theme.default_font_size = 24
	activity_theme.set_color("font_color", "Label", Color("#17354a"))
	var dialog_surface := StyleBoxFlat.new()
	dialog_surface.bg_color = Color("#f2faff")
	dialog_surface.set_content_margin_all(12)
	activity_theme.set_stylebox("panel", "AcceptDialog", dialog_surface)
	for state in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color"]:
		activity_theme.set_color(state, "CheckBox", Color.WHITE)
	for control in ["Button", "OptionButton"]:
		for state in ["normal", "hover", "pressed"]:
			var background := StyleBoxFlat.new()
			background.bg_color = Color("#24556b") if state == "normal" else Color("#173e52")
			background.content_margin_left = 12
			background.content_margin_right = 12
			background.content_margin_top = 8
			background.content_margin_bottom = 8
			activity_theme.set_stylebox(state, control, background)
		for state in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color"]:
			activity_theme.set_color(state, control, Color.WHITE)
		var focus_style := StyleBoxFlat.new()
		focus_style.bg_color = Color.TRANSPARENT
		focus_style.border_color = Color("#a26600")
		focus_style.set_border_width_all(3)
		activity_theme.set_stylebox("focus", control, focus_style)
	theme = activity_theme
	var margin := MarginContainer.new()
	margin.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	for side in ["margin_left", "margin_right", "margin_top", "margin_bottom"]:
		margin.add_theme_constant_override(side, 16)
	add_child(margin)
	layout = VBoxContainer.new()
	layout.add_theme_constant_override("separation", 18)
	var scrolling := ScrollContainer.new()
	scrolling.follow_focus = true
	scrolling.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	scrolling.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	margin.add_child(scrolling)
	layout.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	scrolling.add_child(layout)
	var waiting := Label.new()
	waiting.text = "Preparando la actividad…"
	layout.add_child(waiting)
	if OS.has_feature("web"):
		bridge = JavaScriptBridge.get_interface("AprendoBridge")
		receiver = JavaScriptBridge.create_callback(_receive)
		bridge.bind(receiver)

func _receive(arguments: Array) -> void:
	var packet = JSON.parse_string(str(arguments[0]))
	if typeof(packet) != TYPE_DICTIONARY:
		return
	if packet.get("command") == "content":
		_render(packet.payload)
	elif packet.get("command") == "visual_resource":
		if visual_resources.size() < 8 or visual_resources.has(packet.payload.resource_key):
			visual_resources[packet.payload.resource_key] = packet.payload
	elif packet.get("command") == "result" and feedback:
		_show_feedback(packet.payload.feedback)

func _show_feedback(message: String) -> void:
	feedback.text = message
	call_deferred("_ensure_feedback_visible")

func _ensure_feedback_visible() -> void:
	# El texto puede ocupar varias líneas; esperar a que los contenedores
	# calculen su altura antes de desplazar el resultado completo.
	await get_tree().process_frame
	await get_tree().process_frame
	var scrolling := layout.get_parent() as ScrollContainer
	if scrolling and is_instance_valid(feedback) and feedback.is_inside_tree():
		scrolling.ensure_control_visible(feedback)

func _render(payload: Dictionary) -> void:
	for child in layout.get_children():
		layout.remove_child(child)
		child.queue_free()
	var title := Label.new()
	title.text = payload.title
	title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	title.add_theme_font_size_override("font_size", 30)
	layout.add_child(title)
	var instructions := Label.new()
	instructions.text = payload.item.prompt
	instructions.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	layout.add_child(instructions)
	item_id = payload.item.id
	if payload.item.get("visual"):
		var visual := VBoxContainer.new()
		visual.set_script(load("res://visual.gd"))
		layout.add_child(visual)
		visual.configure(payload.item.visual, visual_resources)
	var scene_path: String = "res://" + str(payload.activity_type) + ".tscn"
	if not scene_path in ["res://relacionar.tscn", "res://clasificar.tscn", "res://elegir.tscn", "res://ordenar.tscn"]:
		return
	var scene: PackedScene = load(scene_path)
	var interaction := scene.instantiate()
	layout.add_child(interaction)
	interaction.answer.connect(_answer)
	interaction.validation_error.connect(_show_feedback)
	interaction.visual_resources = visual_resources
	interaction.configure(payload.item)
	feedback = Label.new()
	feedback.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	layout.add_child(feedback)

func _answer(selection: Variant, element_id: Variant) -> void:
	if bridge:
		bridge.answer(JSON.stringify({"item_id": item_id, "selection": selection, "element_id": element_id}))
