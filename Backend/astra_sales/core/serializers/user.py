from rest_framework import serializers
from core.models.user import User, AccessLevelChoices

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'name', 'role', 'access_level', 'is_active', 'date_joined']
        read_only_fields = ['id', 'is_active', 'date_joined']

class UserCreateSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)
    access_level = serializers.ChoiceField(choices=AccessLevelChoices.choices, required=False)

    class Meta:
        model = User
        fields = ['username', 'password', 'name', 'role', 'access_level']

    def validate_username(self, value):
        return value.strip().lower() if value else value

class UserUpdateSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=False)
    access_level = serializers.ChoiceField(choices=AccessLevelChoices.choices, required=False)

    class Meta:
        model = User
        fields = ['username', 'name', 'role', 'is_active', 'access_level', 'password']
        extra_kwargs = {
            'username': {'required': False, 'validators': []},
            'name': {'required': False},
            'role': {'required': False},
            'is_active': {'required': False},
            'access_level': {'required': False},
            'password': {'required': False},
        }

    def validate_username(self, value):
        if not value:
            return value
        value = value.strip().lower()
        query = User.objects.filter(username=value)
        if self.instance:
            query = query.exclude(pk=self.instance.pk)
        if query.exists():
            raise serializers.ValidationError("User with this username already exists.")
        return value


