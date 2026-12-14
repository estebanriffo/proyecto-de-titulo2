"""Contrato visual v2. Datos de dibujo, nunca instrucciones ejecutables."""
from typing import Annotated, Literal, Union
from pydantic import Field, TypeAdapter, model_validator
from .schemas import (ContentModel, Element, MatchItem, ClassifyItem, ChooseItem, OrderItem,
    MatchActivity, ClassifyActivity, ChooseActivity, OrderActivity, LocalId, _text)

Description = _text(600)
Color = Annotated[str, Field(pattern=r"^#[0-9A-Fa-f]{6}$")]


class Cell(ContentModel):
    row: Annotated[int, Field(ge=0, le=15)]
    column: Annotated[int, Field(ge=0, le=15)]


class Tokens(ContentModel):
    kind: Literal["tokens"]
    count: Annotated[int, Field(ge=0, le=64)]
    shape: Literal["circle", "square", "triangle"] = "circle"
    layout: Literal["row", "grid", "positions"] = "row"
    rows: Annotated[int, Field(ge=1, le=16)] = 1
    columns: Annotated[int, Field(ge=1, le=16)] = 16
    positions: Annotated[list[Cell], Field(max_length=64)] = []
    fill: Color = "#164F89"
    description: Description

    @model_validator(mode="after")
    def coherent(self):
        if self.layout == "row" and self.count > 16:
            raise ValueError("Una fila admite hasta 16 fichas; usa una cuadrícula.")
        if self.layout == "grid" and self.count > self.rows * self.columns:
            raise ValueError("La cuadrícula no tiene capacidad para esa cantidad.")
        if self.layout == "positions":
            coordinates = {(cell.row, cell.column) for cell in self.positions}
            if len(coordinates) != self.count or len(self.positions) != self.count:
                raise ValueError("Las posiciones deben ser distintas y coincidir con la cantidad.")
            if any(cell.row >= self.rows or cell.column >= self.columns for cell in self.positions):
                raise ValueError("Hay fichas fuera de la cuadrícula.")
        elif self.positions:
            raise ValueError("Solo la disposición explícita admite posiciones.")
        return self


class ImageVisual(ContentModel):
    kind: Literal["image"]
    resource_key: LocalId
    description: Description


FrameVisual = Annotated[Union[Tokens, ImageVisual], Field(discriminator="kind")]


class Frame(ContentModel):
    label: _text(120)
    visual: FrameVisual


class Sequence(ContentModel):
    kind: Literal["sequence"]
    frames: Annotated[list[Frame], Field(min_length=2, max_length=6)]
    description: Description


VisualSpec = Annotated[Union[Tokens, ImageVisual, Sequence], Field(discriminator="kind")]
VISUAL = TypeAdapter(VisualSpec)


class AssetManifest(ContentModel):
    sha256: Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]
    width: Annotated[int, Field(ge=1, le=1024)]
    height: Annotated[int, Field(ge=1, le=1024)]
    mime_type: Literal["image/png"] = "image/png"


class VisualElement(Element):
    visual: VisualSpec | None = None


class VisualMatchItem(MatchItem):
    visual: VisualSpec | None = None
    left: Annotated[list[VisualElement], Field(min_length=2, max_length=6)]
    right: Annotated[list[VisualElement], Field(min_length=2, max_length=6)]


class VisualClassifyItem(ClassifyItem):
    visual: VisualSpec | None = None
    elements: Annotated[list[VisualElement], Field(min_length=1, max_length=12)]
    categories: Annotated[list[VisualElement], Field(min_length=2, max_length=4)]


class VisualChooseItem(ChooseItem):
    visual: VisualSpec | None = None
    options: Annotated[list[VisualElement], Field(min_length=2, max_length=4)]


class VisualOrderItem(OrderItem):
    visual: VisualSpec | None = None
    elements: Annotated[list[VisualElement], Field(min_length=3, max_length=6)]


def visuals_in_item(item):
    if item.get("visual"):
        yield item["visual"]
    for collection in ("left", "right", "elements", "categories", "options"):
        for element in item.get(collection, []):
            if element.get("visual"):
                yield element["visual"]


def leaves(visual):
    if visual["kind"] == "sequence":
        for frame in visual["frames"]:
            yield frame["visual"]
    else:
        yield visual


def budgets(content):
    refs, total = set(), 0
    groups = [[visual for visual in visuals_in_item(item)] for item in content["items"]]
    if content.get("worked_example_visual"):
        groups.append([content["worked_example_visual"]])
    for group in groups:
        count, keys = 0, set()
        for visual in group:
            for leaf in leaves(visual):
                if leaf["kind"] == "tokens":
                    count += leaf["count"]
                else:
                    keys.add(leaf["resource_key"])
        if count > 512:
            raise ValueError("Un ejercicio admite como máximo 512 fichas.")
        if len(keys) * 512 * 1024 > 4 * 1024 * 1024:
            raise ValueError("Reduce las imágenes del ejercicio; supera su presupuesto visual.")
        total += count
        refs.update(keys)
    if total > 2048 or len(refs) > 20:
        raise ValueError("La actividad supera 2.048 fichas o 20 imágenes.")
    if refs != set(content.get("visual_assets", {})):
        raise ValueError("El manifiesto debe contener exactamente las imágenes utilizadas.")


class VisualRoot(ContentModel):
    schema_version: Literal[2]
    worked_example_visual: VisualSpec | None = None
    visual_assets: dict[LocalId, AssetManifest] = {}

    @model_validator(mode="after")
    def check_visuals(self):
        budgets(self.model_dump(mode="json"))
        return self


class VisualMatchActivity(VisualRoot, MatchActivity):
    schema_version: Literal[2]
    items: Annotated[list[VisualMatchItem], Field(min_length=1, max_length=20)]


class VisualClassifyActivity(VisualRoot, ClassifyActivity):
    schema_version: Literal[2]
    items: Annotated[list[VisualClassifyItem], Field(min_length=1, max_length=20)]


class VisualChooseActivity(VisualRoot, ChooseActivity):
    schema_version: Literal[2]
    items: Annotated[list[VisualChooseItem], Field(min_length=1, max_length=20)]


class VisualOrderActivity(VisualRoot, OrderActivity):
    schema_version: Literal[2]
    items: Annotated[list[VisualOrderItem], Field(min_length=1, max_length=20)]


MODELS = dict(zip(("relacionar", "clasificar", "elegir", "ordenar"),
    (VisualMatchActivity, VisualClassifyActivity, VisualChooseActivity, VisualOrderActivity)))
CONTENT = TypeAdapter(Annotated[Union[VisualMatchActivity, VisualClassifyActivity,
    VisualChooseActivity, VisualOrderActivity], Field(discriminator="activity_type")])
