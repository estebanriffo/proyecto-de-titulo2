from django.core.exceptions import ValidationError
from django.db.models import FileField
from django.db.models.fields.files import FieldFile


class OriginalSourceFile(FieldFile):
    def open(self, mode="rb"):
        if mode not in {"r", "rb", "rt"}:
            raise ValidationError("Los originales solo se abren en modo de lectura.")
        return super().open(mode)

    open.alters_data = True

    def save(self, name, content, save=True):
        if (
            not getattr(self.instance, "_writing_original", False)
            or not self.instance._state.adding
            or self._committed
        ):
            raise ValidationError("El original se guarda únicamente al crear la fuente.")
        return super().save(name, content, save=save)

    save.alters_data = True

    def delete(self, save=True):
        raise ValidationError("El original es inmutable y no puede borrarse desde el campo.")

    delete.alters_data = True


class OriginalSourceFileField(FileField):
    attr_class = OriginalSourceFile


class RepresentationFile(OriginalSourceFile):
    def save(self, name, content, save=True):
        if not getattr(self.instance, "_writing_representation", False) or (self._committed and self.name):
            raise ValidationError("El PDF solo puede guardarse mediante el preparador.")
        return FieldFile.save(self, name, content, save=save)


class RepresentationFileField(FileField):
    attr_class = RepresentationFile
