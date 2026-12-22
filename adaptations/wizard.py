"""Preparación docente: GET consulta, POST guarda o inicia una acción explícita."""
import json
from uuid import uuid4
from django import forms
from allauth.account.decorators import verified_email_required
from django.conf import settings
from django.core.exceptions import ValidationError,PermissionDenied
from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404,render,redirect
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from .access import visible_sources,visible_adaptations
from .models import ActivityPreparation,AdaptationVisualAsset,ActivityAdaptation,GeminiRequest
from .forms import SourceConfigurationForm, SUPPORT_LABELS
from .template_guidance import TEMPLATE_GUIDANCE, INPUT_LABELS, VISUAL_LABELS
from .services.docx import normalized_text
from .services.generation import _user,prepare_adaptation,generate_adaptation
from .services.visual_assets import create_asset,word_images

STAGES=["Material","Actividad","Generación","Edición","Prueba","Publicación"]


@transaction.non_atomic_requests
@never_cache
@require_http_methods(["GET","POST"])
@verified_email_required
def prepare(request,source_id):
    user=_user(request.user.pk)
    source=get_object_or_404(visible_sources(user),pk=source_id)
    workspace=ActivityPreparation.objects.filter(owner=user,source=source).order_by("-updated_at").first()
    try:stage=int(request.GET.get("stage",workspace.stage if workspace else 1))
    except ValueError:raise Http404 from None
    if stage not in range(1,7):raise Http404
    message=None;status=200
    action=request.POST.get("action") if request.method=="POST" else None
    initial={"reviewed_text":normalized_text(source.normalized_content) if source.kind=="docx" else json.dumps(source.normalized_content.get("content",{}),ensure_ascii=False),
        "request_key":uuid4(),"supports":["brief_instructions","worked_examples","graded_hints","one_task_per_screen","unlimited_retries","optional_read_aloud"],
        "visual_mode":"visual","input_mode":"text"}
    if workspace:initial.update(workspace.configuration)
    representation=source.representations.filter(status="ready").order_by("-created_at").first()
    if representation and not initial.get("representation_id"):initial["representation_id"]=str(representation.pk)
    form=SourceConfigurationForm(request.POST if action=="settings" else None,initial=initial)
    try:
        if action=="remove":
            asset=get_object_or_404(source.visual_candidates,pk=request.POST.get("asset_id"))
            with transaction.atomic():
                asset=AdaptationVisualAsset.objects.select_for_update().get(pk=asset.pk)
                if (request.POST.get("confirmed")!="yes" or asset.attachments.exists()
                    or AdaptationVisualAsset.objects.filter(parent=asset).exists()
                    or ActivityPreparation.objects.filter(source=source,selected_assets__contains=[str(asset.pk)]).exists()):
                    raise ValidationError("Confirma la retirada y deselecciona el recurso. No se pueden retirar imágenes en uso o con derivados.")
                asset.delete()
            message="Candidato retirado. El Word original no cambió."
        elif action in {"upload","extract","crop"}:
            if action=="upload":
                upload=request.FILES.get("image")
                if not upload:raise ValidationError("Selecciona una imagen.")
                create_asset(user=user,source=source,data=upload.read(5*1024*1024+1),description=request.POST.get("description",""))
                message="Imagen preparada. Selecciónala para utilizarla."
            elif action=="extract":
                if source.kind!="docx":raise ValidationError("La extracción utiliza un documento Word.")
                existing={item.provenance.get("entry") for item in source.visual_candidates.filter(origin="docx")}
                added=0;rejected=0
                for index,(entry,data) in enumerate(word_images(source)):
                    if entry in existing:continue
                    try:create_asset(user=user,source=source,data=data,description=f"Imagen {index+1} del material. Revisa su descripción.",origin="docx",provenance={"entry":entry})
                    except ValidationError:rejected+=1
                    else:added+=1
                message=f"Imágenes preparadas: {added}. No utilizables o fuera de límite: {rejected}. Selecciona solo las necesarias y revisa sus descripciones."
            else:
                parent=get_object_or_404(source.visual_candidates,pk=request.POST.get("asset_id"))
                rectangle=[int(request.POST[key]) for key in ("left","top","right","bottom")]
                with parent.file.open("rb") as stream:data=stream.read(512*1024+1)
                create_asset(user=user,source=source,data=data,description=request.POST.get("description",""),origin="crop",
                    parent=parent,rotation=int(request.POST.get("rotation",0)),crop=rectangle)
                message="Recorte creado como otro recurso. El original se conserva."
        elif action=="visual_copy":
            from .services.editing import create_visual_version
            original=get_object_or_404(visible_adaptations(user),source=source,pk=request.POST.get("adaptation_id"))
            draft=create_visual_version(user=user,adaptation_id=original.pk,request_key=request.POST.get("request_key"))
            return redirect("adaptations:editor",adaptation_id=draft.pk)
        elif action in {"material","settings"}:
            if action=="settings" and not form.is_valid():raise ValidationError("Revisa los campos de configuración.")
            with transaction.atomic():
                from .models import AdaptationSource
                AdaptationSource.objects.select_for_update().get(pk=source.pk)
                workspace=ActivityPreparation.objects.select_for_update().filter(owner=user,source=source).first()
                expected=int(request.POST.get("workspace_revision","0"))
                if workspace and workspace.revision!=expected:raise ValidationError("La preparación cambió en otra pestaña. No se sobrescribió; compara antes de guardar.")
                if not workspace:workspace=ActivityPreparation(owner=user,source=source)
                if action=="material":
                    ids=request.POST.getlist("selected_assets")
                    if len(ids)>20 or len(set(ids))!=len(ids) or source.visual_candidates.filter(pk__in=ids).count()!=len(ids):
                        raise ValidationError("Selecciona hasta 20 imágenes de este material.")
                    if workspace.selected_assets!=ids and workspace.configuration:
                        workspace.configuration={**workspace.configuration,"request_key":str(uuid4())};workspace.adaptation=None
                    workspace.selected_assets=ids;workspace.stage=2
                else:
                    configuration=json.loads(json.dumps(form.cleaned_data,default=str))
                    previous={k:v for k,v in workspace.configuration.items() if k!="request_key"}
                    current={k:v for k,v in configuration.items() if k!="request_key"}
                    if previous!=current:configuration["request_key"]=str(uuid4());workspace.adaptation=None
                    workspace.configuration=configuration;workspace.stage=3
                workspace.revision+=1;workspace.save()
            return redirect(reverse("adaptations:prepare",args=[source.pk])+"?stage="+str(workspace.stage))
        elif action in {"generate","simulate"}:
            if not workspace or not workspace.configuration:raise ValidationError("Guarda la configuración antes de generar.")
            if int(request.POST.get("workspace_revision","0"))!=workspace.revision:raise ValidationError("La preparación cambió; vuelve a revisarla.")
            config={**workspace.configuration,"selected_assets":workspace.selected_assets}
            if workspace.adaptation_id and workspace.adaptation.input_snapshot.get("provider")!=("simulated" if action=="simulate" else "gemini"):
                raise ValidationError("Para cambiar de proveedor prepara otra solicitud desde Actividad.")
            job=prepare_adaptation(user=user,source=source,configuration=config,request_key=config["request_key"],
                simulated=action=="simulate",parent_id=config.get("parent_id"))
            linked=ActivityPreparation.objects.filter(pk=workspace.pk,revision=workspace.revision).update(
                adaptation=job.adaptation,updated_at=timezone.now())
            if not linked:raise ValidationError("La preparación cambió en otra pestaña. La solicitud anterior se conserva sin reemplazar tus cambios.")
            job,code=generate_adaptation(job.pk,user=user)
            # La reserva y la generación actualizan la relación y el estado en
            # otras instancias. No renderizar la preparación anterior al POST.
            workspace.refresh_from_db()
            if job.status=="succeeded":
                ActivityPreparation.objects.filter(pk=workspace.pk,revision=workspace.revision,adaptation_id=job.adaptation_id).update(stage=4)
                return redirect("adaptations:editor",adaptation_id=job.adaptation_id)
            from .services.gemini import MESSAGES
            message=MESSAGES.get(code,"Solicitud guardada. Consulta nuevamente sin cambiar su clave.")
        elif action=="retry":
            if not workspace or not workspace.adaptation_id or workspace.adaptation.status!="error":raise ValidationError("No hay una generación fallida para reintentar.")
            workspace.configuration={**workspace.configuration,"parent_id":str(workspace.adaptation_id),"request_key":str(uuid4())}
            workspace.adaptation=None;workspace.revision+=1;workspace.save();message="Nueva solicitud preparada. Revisa el resumen antes de generar."
    except (ValidationError,ValueError,KeyError,OSError) as error:
        message=" ".join(error.messages) if isinstance(error,ValidationError) else "No se pudo completar la acción. Revisa el archivo y los campos."
        status=400
    if stage>=4:
        drafts=visible_adaptations(user).filter(source=source,status__in=["draft","published"])
        chosen=request.GET.get("draft") or (workspace.adaptation_id if workspace else None)
        current=get_object_or_404(drafts,pk=chosen) if chosen else drafts.order_by("-created_at").first()
        if current:return redirect({4:"adaptations:editor",5:"adaptations:draft_preview",6:"adaptations:publish"}[stage],adaptation_id=current.pk)
    configuration=workspace.configuration if workspace else {}
    from .diagnostics import diagnostic_messages
    job=GeminiRequest.objects.filter(adaptation_id=workspace.adaptation_id).first() if workspace and workspace.adaptation_id else None
    diagnostics=diagnostic_messages(job.validation_diagnostics) if job else []
    from .services.document_preparation import has_visual_content
    return render(request,"adaptations/wizard/prepare.html",{"source":source,"workspace":workspace,"stage":stage,
        "template_guidance":TEMPLATE_GUIDANCE,"has_visual_content":has_visual_content(source),
        "format_label":dict(ActivityAdaptation.ActivityType.choices).get(configuration.get("activity_type"),"Sin seleccionar"),
        "input_label":INPUT_LABELS.get(configuration.get("input_mode") or "text"),
        "visual_label":VISUAL_LABELS.get(configuration.get("visual_mode") or "text"),
        "support_labels":[label for key,label in SUPPORT_LABELS.items() if (
            configuration.get("supports",{}).get(key,False) if isinstance(configuration.get("supports"),dict)
            else key in configuration.get("supports",[]))],
        "generation_diagnostics":diagnostics,
        "stages":STAGES,"form":form,"message":message,"assets":source.visual_candidates.order_by("created_at"),
        "selected_assets":workspace.selected_assets if workspace else [],"representation":representation,
        "allow_simulated":settings.ADAPTATION_ALLOW_SIMULATED_PROVIDER},status=status)
