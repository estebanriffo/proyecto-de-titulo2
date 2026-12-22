from uuid import uuid4

from django.conf import settings
from django.db import models
from django.db.models.functions import Lower


class Course(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="owned_courses")
    name = models.CharField("Nombre", max_length=100)
    description = models.CharField("Descripción", max_length=300, blank=True)
    is_active = models.BooleanField(default=True)
    revision = models.PositiveIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name", "id"]
        constraints = [
            models.UniqueConstraint(Lower("name"), "owner", condition=models.Q(is_active=True), name="courses_owner_active_name"),
            models.CheckConstraint(condition=models.Q(revision__gte=1), name="courses_revision_positive"),
            models.CheckConstraint(condition=models.Q(name__regex=r"^\S(?:.*\S)?$"), name="courses_name_trimmed"),
        ]

    def __str__(self):
        return self.name


class CourseMembership(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="memberships")
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="course_memberships")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["course", "student"], name="courses_unique_membership")]


class CourseActivityAssignment(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="activity_assignments")
    activity = models.ForeignKey("activities.Activity", on_delete=models.PROTECT, related_name="course_assignments")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["course", "activity"], name="courses_unique_activity")]
