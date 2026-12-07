"""Identidad canónica del contenido y unidades sin soluciones ni respuestas."""

import hashlib
import json

from adaptations.schemas import validate_activity_content


def content_snapshot(adaptation):
    content = validate_activity_content(
        adaptation.content, activity_type=adaptation.activity_type,
        learning_objective=adaptation.learning_objective, supports=adaptation.supports,
    )
    encoded = json.dumps(
        content, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False,
    ).encode("utf-8")
    units = []
    for item in content["items"]:
        if content["activity_type"] in ("relacionar", "clasificar"):
            elements = item["left"] if content["activity_type"] == "relacionar" else item["elements"]
            identifiers = [element["id"] for element in elements]
        else:
            identifiers = [None]
        for identifier in identifiers:
            units.append({
                "unit_key": f"{item['id']}:{identifier}" if identifier is not None else item["id"],
                "item_id": item["id"], "element_id": identifier,
                "hint_count": len(item["hints"]) if content["supports"]["graded_hints"] else 0,
            })
    return {
        "content_revision": adaptation.revision,
        "content_sha256": hashlib.sha256(encoded).hexdigest(),
        "unit_manifest": units,
    }
