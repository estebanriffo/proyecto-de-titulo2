extends SceneTree

func _initialize() -> void:
	call_deferred("_test")

func _test() -> void:
	for kind in ["relacionar", "clasificar", "elegir", "ordenar"]:
		var content = JSON.parse_string(FileAccess.get_file_as_string("res://examples/" + kind + ".json"))
		var scene = load("res://" + kind + ".tscn")
		assert(scene != null)
		var instance = scene.instantiate()
		root.add_child(instance)
		instance.configure(content.items[0])
		assert(instance.get_child_count() > 0)
		var captured: Array = []
		instance.answer.connect(func(selection, element_id): captured.append({"selection": selection, "element_id": element_id}))
		if kind in ["relacionar", "clasificar"]:
			var first_row = instance.get_child(0)
			first_row.get_child(1).select(1)
			first_row.get_child(2).pressed.emit()
			assert(captured.size() == 1)
			assert(captured[0].element_id == "oveja")
			assert(captured[0].selection == "animales")
		elif kind == "elegir":
			instance.get_child(0).button_pressed = true
			instance.get_child(instance.get_child_count() - 1).pressed.emit()
			assert(captured[0].selection == "animales")
		else:
			var previous = instance.ordered[0].id
			instance.get_child(0).get_child(2).pressed.emit()
			assert(instance.ordered[1].id == previous)
			instance.get_child(instance.get_child_count() - 1).pressed.emit()
			assert(captured[0].selection.size() == 3)
		print("SCENE_OK " + kind)
		instance.queue_free()
	quit()
