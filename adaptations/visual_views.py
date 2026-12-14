from allauth.account.decorators import verified_email_required
from django.http import FileResponse,Http404
from django.shortcuts import get_object_or_404
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe
from activities.access import visible_activities
from .access import visible_sources,visible_adaptations
from .models import AdaptationVisualAsset


def png_response(asset):
    import hashlib
    from io import BytesIO
    try:
        with asset.file.open("rb") as file:data=file.read(512*1024+1)
    except OSError:raise Http404 from None
    if len(data)!=asset.size or hashlib.sha256(data).hexdigest()!=asset.sha256:raise Http404
    response=FileResponse(BytesIO(data),content_type="image/png")
    response["X-Content-Type-Options"]="nosniff"
    response["Content-Security-Policy"]="sandbox; default-src 'none'"
    return response


@never_cache
@require_safe
@verified_email_required
def candidate(request,asset_id):
    asset=get_object_or_404(AdaptationVisualAsset,pk=asset_id,source__in=visible_sources(request.user))
    return png_response(asset)


@never_cache
@require_safe
@verified_email_required
def attached(request,adaptation_id,key):
    draft=get_object_or_404(visible_adaptations(request.user),pk=adaptation_id)
    if request.GET.get("revision")!=str(draft.revision):raise Http404
    if key not in draft.content.get("visual_assets",{}):raise Http404
    attachment=get_object_or_404(draft.visual_attachments.select_related("asset"),resource_key=key)
    return png_response(attachment.asset)


@never_cache
@require_safe
@verified_email_required
def published(request,pk,key):
    activity=get_object_or_404(visible_activities(request.user),pk=pk,is_active=True)
    try:draft=activity.adaptation
    except Exception:raise Http404 from None
    if draft.status!="published" or request.GET.get("revision")!=str(draft.revision):raise Http404
    if key not in draft.content.get("visual_assets",{}):raise Http404
    attachment=get_object_or_404(draft.visual_attachments.select_related("asset"),resource_key=key)
    return png_response(attachment.asset)


def visual_urls(draft,*,activity=None):
    from django.urls import reverse
    if not draft:return {}
    return {key:(reverse("activities:visual",args=[activity.pk,key]) if activity else reverse("adaptations:visual_attached",args=[draft.pk,key]))
        +"?revision="+str(draft.revision) for key in draft.content.get("visual_assets",{})}
