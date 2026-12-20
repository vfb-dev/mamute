from rest_framework import serializers
from .models import UserProfile


class UserProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserProfile
        fields = [
            "id",
            "clerk_id",
            "name",
            "image",
        ]
        read_only_fields = ["id", "clerk_id"]
