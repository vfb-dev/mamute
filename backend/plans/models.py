from django.db import models

from users.models import UserProfile

# Create your models here.
class Plan(models.Model):
    user = models.ForeignKey(
        UserProfile,
        on_delete=models.CASCADE,
        related_name="plans",
    )

    name = models.CharField(max_length=255)

    # Nested workout structure
    workout_plan = models.JSONField(default=dict)

    # Nested diet structure
    diet_plan = models.JSONField(default=dict)

    is_active = models.BooleanField(default=True, db_index=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name