from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import StudentProfile, User

class LoginSerializer(TokenObtainPairSerializer):
    def validate(self, attrs):
        result = super().validate(attrs)
        result["role"] = self.user.role
        return result

class StudentSerializer(serializers.ModelSerializer):
    year_level = serializers.IntegerField(min_value=1, max_value=10)

    class Meta:
        model = StudentProfile
        fields = ("student_id", "program", "year_level")

class ProfileSerializer(serializers.ModelSerializer):
    student_profile = StudentSerializer(read_only=True)
    program = serializers.CharField(write_only=True, required=False, max_length=150)
    year_level = serializers.IntegerField(write_only=True, required=False, min_value=1, max_value=10)

    class Meta:
        model = User
        fields = ("id", "username", "first_name", "last_name", "email", "contact_number",
                  "role", "student_profile", "program", "year_level")
        read_only_fields = ("id", "username", "role")

    @transaction.atomic
    def update(self, instance, validated_data):
        student_values = {key: validated_data.pop(key) for key in ("program", "year_level") if key in validated_data}
        if student_values:
            if instance.role != User.Role.STUDENT:
                raise serializers.ValidationError("Only students have an academic profile.")
            StudentProfile.objects.filter(user=instance).update(**student_values)
        return super().update(instance, validated_data)

class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, trim_whitespace=False, max_length=128)
    student_profile = StudentSerializer()
    first_name = serializers.CharField(max_length=150)
    last_name = serializers.CharField(max_length=150)

    class Meta:
        model = User
        fields = ("username", "password", "email", "first_name", "last_name", "contact_number", "student_profile")

    def validate(self, attrs):
        validate_password(attrs["password"], User(**{k: attrs[k] for k in ("username", "email", "first_name", "last_name")}))
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        profile = validated_data.pop("student_profile")
        user = User.objects.create_user(role=User.Role.STUDENT, **validated_data)
        StudentProfile.objects.create(user=user, **profile)
        return user

class RefreshInput(serializers.Serializer):
    refresh = serializers.CharField()
