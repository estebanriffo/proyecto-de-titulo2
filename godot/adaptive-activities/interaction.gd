extends VBoxContainer

signal answer(selection: Variant, element_id: Variant)
@export var activity_kind: String = "elegir"
var current: Dictionary = {}
var ordered: Array = []
var group: ButtonGroup

func configure(item: Dictionary) -> void:
	current = item
	add_theme_constant_override("separation", 14)
	if activity_kind == "relacionar" or activity_kind == "clasificar":
		var elements: Array = item.get("left", item.get("elements", []))
		var categories: Array = item.get("right", item.get("categories", []))
		for element in elements:
			var row := HBoxContainer.new()
			var label := Label.new()
			label.text = element.label
			label.custom_minimum_size.x = 230
			row.add_child(label)
			var options := OptionButton.new()
			options.add_item("Elige un grupo", -1)
			for category in categories:
				options.add_item(category.label)
			options.custom_minimum_size = Vector2(220, 48)
			row.add_child(options)
			var button := Button.new()
			button.text = "Comprobar"
			button.custom_minimum_size.y = 48
			button.pressed.connect(_submit_group.bind(options, categories, str(element.id)))
			row.add_child(button)
			add_child(row)
	elif activity_kind == "elegir":
		group = ButtonGroup.new()
		for option in item.options:
			var button := CheckBox.new()
			button.text = option.label
			button.button_group = group
			button.set_meta("option_id", option.id)
			button.custom_minimum_size.y = 48
			add_child(button)
		var submit := Button.new()
		submit.text = "Comprobar respuesta"
		submit.custom_minimum_size.y = 50
		submit.pressed.connect(func():
			var selected := group.get_pressed_button()
			if selected:
				answer.emit(selected.get_meta("option_id"), null))
		add_child(submit)
	else:
		ordered = item.elements.duplicate(true)
		_draw_order()
	call_deferred("_focus_first")

func _focus_first() -> void:
	if not is_inside_tree() or is_queued_for_deletion():
		return
	var controls := find_children("*", "BaseButton", true, false)
	if not controls.is_empty():
		controls[0].grab_focus()

func _submit_group(options: OptionButton, categories: Array, element_id: String) -> void:
	if options.selected > 0:
		answer.emit(categories[options.selected - 1].id, element_id)

func _draw_order() -> void:
	for child in get_children():
		remove_child(child)
		child.queue_free()
	for index in range(ordered.size()):
		var row := HBoxContainer.new()
		var label := Label.new()
		label.text = str(index + 1) + ". " + ordered[index].label
		label.custom_minimum_size.x = 360
		row.add_child(label)
		for delta in [-1, 1]:
			var button := Button.new()
			button.text = "Subir" if delta == -1 else "Bajar"
			button.disabled = index + delta < 0 or index + delta >= ordered.size()
			button.custom_minimum_size.y = 48
			button.pressed.connect(_move.bind(index, delta))
			row.add_child(button)
		add_child(row)
	var submit := Button.new()
	submit.text = "Comprobar secuencia"
	submit.custom_minimum_size.y = 50
	submit.pressed.connect(func():
		var ids: Array = []
		for element in ordered:
			ids.append(element.id)
		answer.emit(ids, null))
	add_child(submit)

func _move(index: int, delta: int) -> void:
	var other: int = index + delta
	var previous = ordered[index]
	ordered[index] = ordered[other]
	ordered[other] = previous
	_draw_order()
	var row := get_child(other)
	var button := row.get_child(1 if delta == -1 else 2) as Button
	if button.disabled:
		button = row.get_child(2 if delta == -1 else 1) as Button
	button.grab_focus()
