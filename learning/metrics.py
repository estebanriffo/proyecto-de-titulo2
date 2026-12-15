"""Métricas derivadas de eventos, sin selecciones ni medición de tiempo activo."""
def run_metrics(run, *, events=None):
    first, resolved, correct, incorrect, hints = {}, set(), 0, 0, 0
    for event in (events if events is not None else run.events.order_by("sequence").all()):
        if event.kind == "hint":
            hints += 1
        else:
            first.setdefault(event.unit_key, event.is_correct)
            if event.is_correct:
                correct += 1
                resolved.add(event.unit_key)
            else:
                incorrect += 1
    expected, answered = len(run.unit_manifest), len(first)
    first_correct = sum(first.values())
    fraction = lambda numerator, denominator: {"numerator": numerator, "denominator": denominator,
        "percent": round(100 * numerator / denominator, 2) if denominator else None}
    return {"units_expected": expected, "units_answered": answered, "units_pending": expected - answered,
        "first_attempt_correct": first_correct, "units_resolved": len(resolved),
        "correct_attempts": correct, "incorrect_attempts": incorrect, "hints_requested": hints,
        "answered_fraction": fraction(answered, expected), "first_correct_fraction": fraction(first_correct, answered),
        "resolved_fraction": fraction(len(resolved), answered), "fully_resolved": len(resolved) == expected}
