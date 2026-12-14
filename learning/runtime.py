"""Presentación estudiantil del controlador HTML/Godot, sin generar por GET."""
from django.core import signing
from django.http import Http404
from django.shortcuts import render
from django.urls import reverse
from accounts.tutorials import adaptive_activity_tutorial

from adaptations.preview import PreviewAnswerForm
from adaptations.services.evaluation import public_content
from activities.views import TOKEN_SALT


def player(request, *, activity, adaptation):
    if adaptation.status != "published":
        raise Http404
    public = public_content(adaptation.content)
    item_id = request.GET.get("item", public["items"][0]["id"])
    item = next((item for item in public["items"] if item["id"] == item_id), None)
    if item is None:
        raise Http404
    token = signing.dumps({"activity": str(activity.pk), "user": request.user.pk}, salt=TOKEN_SALT)
    kind = public["activity_type"]
    elements = item.get("left", item.get("elements", [])) if kind in {"relacionar", "clasificar"} else []
    from adaptations.visual_views import visual_urls
    return render(request, "adaptations/preview.html", {"tutorial": adaptive_activity_tutorial(public), "content": public, "item": item,
        "form": PreviewAnswerForm(item=item, kind=kind), "results": [], "is_runtime": True, "hint_elements": elements,
        "game_url": reverse("activities:asset", kwargs={"token": token, "filename": activity.entrypoint}),
        "packet": {"title": public["title"], "activity_type": kind, "item": item,"schema_version":public["schema_version"],
            "visual_urls":visual_urls(adaptation,activity=activity),"visual_assets":public.get("visual_assets",{}),
            "worked_example_visual":public.get("worked_example_visual")},
        "api_url": reverse("activities:attempt", args=[activity.pk]), "hint_url": reverse("activities:hint", args=[activity.pk]),
        "runs_url": reverse("activities:runs", args=[activity.pk]),
        "runtime_storage_key": f"aprendo-run:{request.user.pk}:{activity.pk}"})
