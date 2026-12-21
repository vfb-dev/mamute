from django.db import models
from django.conf import settings

# Create your models here.
class UserProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )

    clerk_id = models.CharField(max_length=255, unique=True)
    name = models.CharField(max_length=255)
    image = models.URLField(max_length=2048, blank=True, null=True)

    def __str__(self):
        return self.name