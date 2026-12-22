"""Estado de ayuda derivado de eventos; el llamador debe autorizar la ejecución."""
from collections import Counter, defaultdict


HINT_FAILURE_THRESHOLD = 3


def hint_states(run, *, events=None):
    """Proyecta disponibilidad sin mutaciones ni texto privado del contenido.

    El manifiesto ya fija a cero las pistas de un apoyo deshabilitado.
    No sustituye los controles de autorización, vigencia y cierre del servicio.
    """
    failures, requested = Counter(), defaultdict(set)
    rows = events if events is not None else run.events.values_list(
        "unit_key", "kind", "is_correct", "hint_index",
    )
    for unit_key, kind, is_correct, hint_index in rows:
        if kind == "answer" and is_correct is False:
            failures[unit_key] += 1
        elif kind == "hint":
            requested[unit_key].add(hint_index)

    states = []
    for unit in run.unit_manifest:
        key, count = unit["unit_key"], unit["hint_count"]
        next_index = next((index for index in range(count) if index not in requested[key]), count)
        states.append({
            "unit_key": key,
            "failed_attempts": failures[key],
            "hints_available": count,
            "unlocked": count > 0 and failures[key] >= HINT_FAILURE_THRESHOLD,
            "next_hint_index": next_index,
            "exhausted": next_index == count,
        })
    return states


def run_hint_state(run, content):
    """Estado autorizado: solo incorpora textos de pistas ya solicitadas."""
    items = {item["id"]: item for item in content["items"]}
    units = {unit["unit_key"]: unit for unit in run.unit_manifest}
    events = list(run.events.values_list("unit_key", "kind", "is_correct", "hint_index"))
    requested = defaultdict(set)
    for key, kind, _correct, index in events:
        if kind == "hint":
            requested[key].add(index)
    states = hint_states(run, events=events)
    for state in states:
        key = state["unit_key"]
        hints = items[units[key]["item_id"]]["hints"]
        state["requested_hints"] = [hints[index] for index in sorted(requested[key])]
    run.refresh_from_db(fields=["status", "last_event_sequence"])
    return {"run_id": str(run.pk), "status": run.status,
            "sequence": run.last_event_sequence, "units": states}
