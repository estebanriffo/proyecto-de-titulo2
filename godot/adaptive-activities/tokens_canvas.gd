extends Control

var spec: Dictionary = {}

func configure(value: Dictionary) -> void:
	spec = value
	custom_minimum_size = Vector2(160, max(48, int(spec.get("rows", 1)) * 28))
	size_flags_horizontal = Control.SIZE_EXPAND_FILL
	queue_redraw()

func _draw() -> void:
	if spec.is_empty():
		return
	var count := clampi(int(spec.get("count", 0)), 0, 64)
	var columns: int = max(1, count) if spec.get("layout", "row") == "row" else clampi(int(spec.get("columns", 1)), 1, 16)
	var rows: int = 1 if spec.get("layout", "row") == "row" else clampi(int(spec.get("rows", 1)), 1, 16)
	var step: float = min(size.x / columns, size.y / rows)
	var radius: float = step * 0.34
	var color := Color(str(spec.get("fill", "#164F89")))
	for index in range(count):
		var row: int = 0 if spec.get("layout", "row") == "row" else int(index / columns)
		var column: int = index if spec.get("layout", "row") == "row" else index % columns
		if spec.get("layout") == "positions":
			if index >= spec.get("positions", []).size():
				return
			row = int(spec.positions[index].row)
			column = int(spec.positions[index].column)
		var center := Vector2((column + 0.5) * step, (row + 0.5) * step)
		match spec.get("shape", "circle"):
			"square":
				var rect := Rect2(center - Vector2.ONE * radius, Vector2.ONE * radius * 2)
				draw_rect(rect, color)
				draw_rect(rect, Color("#17334c"), false, 1.5)
			"triangle":
				var points := PackedVector2Array([center + Vector2(0, -radius), center + Vector2(radius, radius), center + Vector2(-radius, radius)])
				draw_colored_polygon(points, color)
				points.append(points[0])
				draw_polyline(points, Color("#17334c"), 1.5)
			_:
				draw_circle(center, radius, color)
				draw_arc(center, radius, 0, TAU, 24, Color("#17334c"), 1.5)
