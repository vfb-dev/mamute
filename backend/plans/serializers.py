
from rest_framework import serializers
from .models import Plan


class RoutineSerializer(serializers.Serializer):
    name = serializers.CharField()
    sets = serializers.IntegerField(required=False)
    reps = serializers.IntegerField(required=False)
    duration = serializers.CharField(required=False)
    description = serializers.CharField(required=False)
    exercises = serializers.ListField(
        child=serializers.CharField(),
        required=False,
    )


class WorkoutDaySerializer(serializers.Serializer):
    day = serializers.CharField()
    routines = RoutineSerializer(many=True)


class WorkoutPlanSerializer(serializers.Serializer):
    schedule = serializers.ListField(
        child=serializers.CharField()
    )
    exercises = WorkoutDaySerializer(many=True)


class MealSerializer(serializers.Serializer):
    name = serializers.CharField()
    foods = serializers.ListField(
        child=serializers.CharField()
    )


class DietPlanSerializer(serializers.Serializer):
    daily_calories = serializers.IntegerField(
        source="dailyCalories", allow_null=True
    )
    meals = MealSerializer(many=True)


class PlanSerializer(serializers.ModelSerializer):
    workout_plan = WorkoutPlanSerializer()
    diet_plan = DietPlanSerializer()

    class Meta:
        model = Plan
        fields = [
            "id",
            "user",
            "name",
            "workout_plan",
            "diet_plan",
            "is_active",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "user",
            "created_at",
            "updated_at",
        ]