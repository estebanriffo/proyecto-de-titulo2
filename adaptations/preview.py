"""Previsualización docente de plantillas; no crea ejecuciones ni resultados."""
import json
from pathlib import Path

from allauth.account.decorators import verified_email_required
from allauth.account.models import EmailAddress
from django import forms
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core import signing
from django.core.exceptions import PermissionDenied, ValidationError
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST, require_safe

from activities.access import can_publish
from activities.audio import AUDIO_BRIDGE_NAME, package_response
from .access import visible_sources, visible_adaptations
from .models import AdaptationSource
from .services.evaluation import evaluate_answer, public_content
from .services.godot import template_record, trusted_file, read_json, default_template_version

SALT = "adaptations.controlled-template"


def private_example(kind):
    if kind not in {"relacionar", "clasificar", "elegir", "ordenar"}:
        raise Http404
    try:
        return read_json((settings.BASE_DIR / "godot/adaptive-activities/examples" / f"{kind}.json").read_bytes())
    except (OSError, ValidationError):
        raise Http404("La plantilla de ejemplo todavía no está preparada.") from None


def _content(request, kind=None, source_id=None, adaptation_id=None):
    if not can_publish(request.user):
        raise PermissionDenied
    if adaptation_id is not None:
        from .models import ActivityAdaptation
        adaptation = get_object_or_404(visible_adaptations(request.user), pk=adaptation_id, status__in=[ActivityAdaptation.Status.DRAFT, ActivityAdaptation.Status.PUBLISHED])
        return adaptation.content, adaptation.template_version
    if source_id is not None:
        source = get_object_or_404(visible_sources(request.user), pk=source_id, kind=AdaptationSource.Kind.GODOT_ZIP)
        return source.normalized_content["content"], source.normalized_content["template_version"]
    return private_example(kind), default_template_version()


class PreviewAnswerForm(forms.Form):
    def __init__(self, *args, item, kind, **kwargs):
        super().__init__(*args, **kwargs)
        self.kind, self.item = kind, item
        if kind in {"relacionar", "clasificar"}:
            elements = item["left"] if kind == "relacionar" else item["elements"]
            targets = item["right"] if kind == "relacionar" else item["categories"]
            for element in elements:
                self.fields[f"choice_{element['id']}"] = forms.ChoiceField(label=element["label"], choices=[("", "Elige un grupo")] + [(e["id"], e["label"]) for e in targets])
        elif kind == "elegir":
            self.fields["choice"] = forms.ChoiceField(label="Tu respuesta", choices=[(e["id"], e["label"]) for e in item["options"]], widget=forms.RadioSelect)
        else:
            for index, element in enumerate(item["elements"]):
                self.fields[f"position_{index}"] = forms.ChoiceField(label=f"Paso {index + 1}", choices=[(e["id"], e["label"]) for e in item["elements"]], initial=element["id"])

    def selections(self):
        if self.kind in {"relacionar", "clasificar"}:
            return [(name.removeprefix("choice_"), value) for name, value in self.cleaned_data.items()]
        if self.kind == "elegir":
            return [(None, self.cleaned_data["choice"])]
        return [(None, [self.cleaned_data[f"position_{i}"] for i in range(len(self.item["elements"]))])]


@never_cache
@require_http_methods(["GET", "POST"])
@verified_email_required
def preview(request, kind=None, source_id=None, adaptation_id=None):
    content, version = _content(request, kind, source_id, adaptation_id)
    kind = content["activity_type"]
    item_id = request.GET.get("item", content["items"][0]["id"])
    item = next((item for item in content["items"] if item["id"] == item_id), None)
    if item is None:
        raise Http404
    form = PreviewAnswerForm(request.POST or None, item=item, kind=kind)
    results = []
    if request.method == "POST" and form.is_valid():
        try:
            results = [evaluate_answer(content, item_id=item_id, element_id=element, selection=selection) for element, selection in form.selections()]
        except ValidationError as error:
            form.add_error(None, error)
    public = public_content(content)
    public_item = next(item for item in public["items"] if item["id"] == item_id)
    token = signing.dumps({"user": request.user.pk, "kind": kind, "version": version}, salt=SALT)
    game_url = None
    try:
        record, _ = template_record(kind, version)
        game_url = reverse("adaptations:preview_asset", kwargs={"token": token, "filename": record["entrypoint"]})
    except ValidationError:
        pass
    route, identifier = ("draft", adaptation_id) if adaptation_id else (("source", source_id) if source_id else ("example", kind))
    api = reverse(f"adaptations:{route}_answer", args=[identifier])
    from .visual_views import visual_urls
    from .models import ActivityAdaptation
    draft = ActivityAdaptation.objects.get(pk=adaptation_id) if adaptation_id else None
    urls=visual_urls(draft) if draft else {}
    return render(request, "adaptations/preview.html", {"content": public, "item": public_item, "form": form, "results": results,
        "draft": draft,
        "game_url": game_url, "packet": {"title": public["title"], "activity_type": kind, "item": public_item,
            "schema_version":public["schema_version"],"visual_urls":urls,"visual_assets":public.get("visual_assets",{}),
            "worked_example_visual":public.get("worked_example_visual")}, "api_url": api,
        "hint_url": reverse(f"adaptations:{route}_hint", args=[identifier])})


@never_cache
@require_POST
@verified_email_required
def answer(request, kind=None, source_id=None, adaptation_id=None):
    content, _ = _content(request, kind, source_id, adaptation_id)
    try:
        if len(request.body) > 8192:
            raise ValidationError("La selección es demasiado grande.")
        data = read_json(request.body)
        if set(data) - {"item_id", "selection", "element_id"} or not {"item_id", "selection"} <= set(data):
            raise ValidationError("Envía únicamente la selección del ejercicio.")
        result = evaluate_answer(content, item_id=data["item_id"], selection=data["selection"], element_id=data.get("element_id"))
        return JsonResponse(result)
    except ValidationError as error:
        return JsonResponse({"error": error.messages[0]}, status=400)


@never_cache
@require_POST
@verified_email_required
def hint(request, kind=None, source_id=None, adaptation_id=None):
    content, _ = _content(request, kind, source_id, adaptation_id)
    try:
        if len(request.body) > 1024:
            raise ValueError
        data = read_json(request.body)
        if set(data) != {"item_id", "hint_index"} or type(data["hint_index"]) is not int:
            raise ValueError
        item = next((item for item in content["items"] if item["id"] == data["item_id"]), None)
        index = data["hint_index"]
        if not content["supports"]["graded_hints"] or item is None or not 0 <= index < len(item["hints"]):
            raise ValueError
        return JsonResponse({"hint": item["hints"][index], "has_more": index + 1 < len(item["hints"])})
    except (ValidationError, ValueError, KeyError, TypeError):
        return JsonResponse({"error": "La pista no está disponible para este ejercicio."}, status=400)


@never_cache
@require_safe
def asset(request, token, filename):
    try:
        payload = signing.loads(token, salt=SALT, max_age=7200)
        user = get_user_model().objects.get(pk=payload["user"], is_active=True)
        if not can_publish(user) or not EmailAddress.objects.filter(user=user, primary=True, verified=True).exists():
            raise Http404
        record, _ = template_record(payload["kind"], payload["version"])
        path = None if filename == AUDIO_BRIDGE_NAME else trusted_file(payload["kind"], payload["version"], filename)
        bridge_url = reverse("adaptations:preview_asset", kwargs={"token": token, "filename": AUDIO_BRIDGE_NAME})
        response = package_response(path, filename=filename, bridge_url=bridge_url)
    except (signing.BadSignature, KeyError, ValueError, ValidationError, OSError, get_user_model().DoesNotExist):
        raise Http404 from None
    entry_url = request.build_absolute_uri(reverse("adaptations:preview_asset", kwargs={"token": token, "filename": record["entrypoint"]}))
    prefix = entry_url.rsplit("/", 1)[0] + "/"
    response["Access-Control-Allow-Origin"] = "*"
    response["Cross-Origin-Resource-Policy"] = "cross-origin"
    response["Referrer-Policy"] = "no-referrer"
    response["Content-Security-Policy"] = (
        "sandbox allow-scripts allow-pointer-lock; default-src 'none'; "
        f"script-src {prefix} 'unsafe-inline' 'unsafe-eval' 'wasm-unsafe-eval'; connect-src {prefix}; "
        f"img-src {prefix} data: blob:; style-src 'unsafe-inline'; worker-src blob:; media-src blob:; "
        "base-uri 'none'; form-action 'none'; frame-ancestors 'self'"
    )
    return response
