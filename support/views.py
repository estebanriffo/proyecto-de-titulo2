from uuid import UUID

from allauth.account.decorators import verified_email_required
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters, sensitive_variables
from django.views.decorators.http import require_http_methods, require_safe

from .forms import ContactForm
from .services import configuration_error, issue_token, read_token, result_message, send_support, submission_status, support_user


def _json(request):
    return "application/json" in request.headers.get("Accept", "")


def _result(row):
    return {"ok": row.status == "accepted", "status": row.status, "message": result_message(row),
        "request_key": str(row.pk), "status_url": reverse("accounts:support_status", args=[row.pk])}


def _form_status_url(user, token):
    try:
        return reverse("accounts:support_status", args=[read_token(user, token)])
    except ValidationError:
        return ""


@transaction.non_atomic_requests
@never_cache
@require_http_methods(["GET", "HEAD", "POST"])
@verified_email_required
@sensitive_post_parameters("message", "image", "request_token")
@sensitive_variables()
def contact(request):
    user = support_user(request.user.pk)
    form = ContactForm(request.POST if request.method == "POST" else None,
        request.FILES if request.method == "POST" else None, initial={"request_token": issue_token(user)})
    row, confirmation, show_dialog, status = None, False, False, 200
    if request.method == "POST":
        status = 400
        if form.is_valid():
            try:
                row = send_support(user=user, token=form.cleaned_data["request_token"], category=form.cleaned_data["category"],
                    message=form.cleaned_data["message"], image=form.cleaned_data["image"])
            except ValidationError as error:
                form.add_error(None, error)
                status = 429 if error.code == "rate_limited" else 409 if error.code == "submission_conflict" else 400
                if error.code in {"expired_token", "invalid_token"}:
                    form.data = form.data.copy()
                    form.data["request_token"] = issue_token(user)
            else:
                if row.status == "accepted":
                    if _json(request):
                        token = issue_token(user)
                        return JsonResponse({**_result(row), "request_token": token,
                            "form_status_url": _form_status_url(user, token)})
                    request.session["support_confirmation"] = str(row.pk)
                    return redirect(reverse("accounts:support") + "?sent=" + str(row.pk))
                status = 202 if row.status == "processing" else 503
                form.add_error(None, result_message(row))
                if row.status == "failed":
                    form.data = form.data.copy()
                    form.data["request_token"] = issue_token(user)
        if _json(request):
            data = {"ok": False, "errors": form.errors.get_json_data(), "request_token": form["request_token"].value()}
            data["form_status_url"] = _form_status_url(user, data["request_token"])
            if row:
                data.update(_result(row))
            return JsonResponse(data, status=status)
    elif request.GET.get("sent"):
        try:
            key = UUID(request.GET["sent"])
        except ValueError:
            from django.http import Http404
            raise Http404 from None
        row = submission_status(user=user, key=key)
        confirmation = row.status == "accepted"
        show_dialog = confirmation and request.method == "GET" and request.session.pop("support_confirmation", None) == str(row.pk)
    return render(request, "support/contact.html", {"form": form, "submission": row,
        "form_status_url": _form_status_url(user, form["request_token"].value()),
        "configuration_error": configuration_error(), "confirmation": confirmation, "show_confirmation": show_dialog}, status=status)


@never_cache
@require_safe
def status(request, request_key):
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Inicia sesión para consultar el envío."}, status=401)
    row = submission_status(user=request.user, key=request_key)
    data = _result(row)
    if row.status == "accepted":
        token = issue_token(request.user)
        data.update(request_token=token, form_status_url=_form_status_url(request.user, token))
    return JsonResponse(data)
