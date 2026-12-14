"""Imágenes educativas privadas; los originales y derivados son inmutables."""
import hashlib
import io
import warnings
from pathlib import PurePosixPath
from PIL import Image, ImageOps, UnidentifiedImageError
from django.core.exceptions import ValidationError, PermissionDenied
from django.core.files.base import ContentFile
from django.db import transaction
from adaptations.access import visible_sources
from adaptations.models import AdaptationVisualAsset, AdaptationVisualAttachment, AdaptationSource
from adaptations.schemas import _plain_text
from .generation import _user


def normalized_image(data, *, rotation=0, crop=None):
    if not 0 < len(data) <= 5*1024*1024:
        raise ValidationError("Selecciona una imagen de hasta 5 MiB.")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error",Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(data)) as original:
                if original.format not in {"PNG","JPEG","WEBP"} or getattr(original,"is_animated",False):
                    raise ValidationError("Usa PNG, JPEG o WebP estático.")
                if max(original.size)>4096 or original.width*original.height>16_000_000:
                    raise ValidationError("La imagen supera 4.096 píxeles por lado o 16 megapíxeles.")
                original.load()
                image=ImageOps.exif_transpose(original).convert("RGBA")
        if type(rotation) is not int or rotation not in (0,90,180,270):
            raise ValidationError("El giro debe ser 0, 90, 180 o 270 grados.")
        if rotation:image=image.rotate(-rotation,expand=True)
        if crop is not None:
            if (not isinstance(crop,list) or len(crop)!=4 or any(type(x) is not int for x in crop)
                    or not (0<=crop[0]<crop[2]<=image.width and 0<=crop[1]<crop[3]<=image.height)):
                raise ValidationError("El recorte queda fuera de la imagen.")
            image=image.crop(tuple(crop))
        image.thumbnail((1024,1024),Image.Resampling.LANCZOS)
        output=io.BytesIO();image.save(output,format="PNG",optimize=True)
        result=output.getvalue()
        if len(result)>512*1024:raise ValidationError("El PNG preparado supera 512 KiB. Reduce o recorta la imagen.")
        return result,image.width,image.height
    except (UnidentifiedImageError,OSError,Image.DecompressionBombWarning,Image.DecompressionBombError,ValueError):
        raise ValidationError("La imagen está dañada, es demasiado grande o no es un formato permitido.") from None


def create_asset(*,user,source,data,description,origin="upload",parent=None,rotation=0,crop=None,provenance=None):
    user=_user(user.pk)
    if not visible_sources(user).filter(pk=source.pk).exists():raise PermissionDenied
    try:description=_plain_text(description)
    except ValueError:raise ValidationError("La descripción debe ser texto plano.") from None
    if not isinstance(description,str) or not 1<=len(description)<=600:raise ValidationError("Escribe una descripción de hasta 600 caracteres.")
    if parent and parent.source_id!=source.pk:raise PermissionDenied
    content,width,height=normalized_image(data,rotation=rotation,crop=crop)
    item=AdaptationVisualAsset(owner=user,source=source,origin=origin,parent=parent,
        provenance=provenance or {"rotation":rotation,"crop":crop},sha256=hashlib.sha256(content).hexdigest(),
        width=width,height=height,size=len(content),description=description,file=ContentFile(content,name="image.png"))
    try:
        with transaction.atomic(durable=True):
            AdaptationSource.objects.select_for_update().get(pk=source.pk)
            assets=source.visual_candidates.all()
            if assets.count()>=40 or sum(assets.values_list("size",flat=True))+len(content)>20*1024*1024:
                raise ValidationError("La fuente alcanzó su límite de 40 candidatos o 20 MiB.")
            item._writing_representation=True
            item.save()
        return item
    except Exception:
        if item.file._committed and item.file.name:item.file.storage.delete(item.file.name)
        raise


def word_images(source):
    """Solo medios referidos por relaciones internas, sin resolución de enlaces."""
    from .archives import open_archive,read_entry
    from .docx import parse_xml
    with source.original_file.open("rb") as file, open_archive(file,max_upload=10*1024*1024,max_expanded=50*1024*1024,max_files=1000) as archive:
        references=set()
        for name in archive.namelist():
            if name.startswith("word/") and "/_rels/" in name and name.endswith(".rels"):
                root=parse_xml(read_entry(archive,name,1024*1024))
                for relation in root:
                    target=relation.get("Target","")
                    if relation.get("TargetMode")!="External" and relation.get("Type","").endswith("/image"):
                        if target.startswith("media/") and ".." not in PurePosixPath(target).parts:
                            references.add("word/"+target)
        if len(references)>40:raise ValidationError("El Word tiene más de 40 imágenes. Carga por separado las que necesitas.")
        for name in sorted(references):
            yield name,read_entry(archive,name,5*1024*1024)


def verify_attachments(draft, *, content=None):
    content=content or draft.content
    manifest=content.get("visual_assets",{})
    attachments={item.resource_key:item for item in draft.visual_attachments.select_related("asset")}
    if set(manifest)!=set(attachments):raise ValidationError("Las imágenes deben coincidir con los recursos vinculados y revisados.")
    for key,metadata in manifest.items():
        item=attachments[key];asset=item.asset
        if (asset.source_id!=draft.source_id or item.sha256!=asset.sha256 or metadata["sha256"]!=asset.sha256
                or metadata["width"]!=asset.width or metadata["height"]!=asset.height):
            raise ValidationError("Una imagen cambió o no está autorizada para esta fuente.")
        with asset.file.open("rb") as stream:data=stream.read(512*1024+1)
        if hashlib.sha256(data).hexdigest()!=asset.sha256:raise ValidationError("El archivo visual no coincide con su hash.")
    return attachments


def manifest_for(assets):
    return {key:{"sha256":asset.sha256,"width":asset.width,"height":asset.height,"mime_type":"image/png"} for key,asset in assets.items()}


def resolve_content_assets(draft,content):
    from copy import deepcopy
    from adaptations.visual_schemas import visuals_in_item,leaves
    content=deepcopy(content)
    if content.get("schema_version")!=2:return content,{}
    visuals=[visual for item in content["items"] for visual in visuals_in_item(item)]
    if content.get("worked_example_visual"):visuals.append(content["worked_example_visual"])
    keys={leaf["resource_key"] for visual in visuals for leaf in leaves(visual) if leaf["kind"]=="image"}
    attached={item.resource_key:item.asset for item in draft.visual_attachments.select_related("asset")}
    candidates={"img_"+asset.pk.hex:asset for asset in draft.source.visual_candidates.all()}
    pool={**candidates,**attached}
    if not keys<=set(pool):raise ValidationError("Selecciona una imagen autorizada de este material.")
    assets={key:pool[key] for key in keys}
    manifest=manifest_for(assets)
    for key,value in content.get("visual_assets",{}).items():
        if key in keys and value!=manifest[key]:raise ValidationError("El manifiesto visual no coincide con los recursos.")
    content["visual_assets"]=manifest
    return content,assets


def sync_attachments(draft,assets):
    draft.visual_attachments.exclude(resource_key__in=assets).delete()
    for key,asset in assets.items():
        item,_=AdaptationVisualAttachment.objects.get_or_create(adaptation=draft,resource_key=key,
            defaults={"asset":asset,"sha256":asset.sha256})
        if item.asset_id!=asset.pk:
            item.asset=asset;item.sha256=asset.sha256;item.save()
