from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from django.utils import timezone
from .base import TimeStampedModel

class RoleChoices(models.TextChoices):
    SUPERADMIN = 'SUPERADMIN', 'Superadmin'
    ADMIN = 'ADMIN', 'Admin'
    RFQ_TRACKER = 'RFQ_TRACKER', 'RFQ Tracker'
    SALES_REP = 'SALES_REP', 'Sales Rep'

class AccessLevelChoices(models.TextChoices):
    EDIT = 'EDIT', 'Edit'
    VIEW = 'VIEW', 'View'

class UserManager(BaseUserManager):
    def create_user(self, username, password=None, **extra_fields):
        if not username:
            raise ValueError('The Username field must be set')
        user = self.model(username=username, **extra_fields)
        if password:
            user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, username, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('role', RoleChoices.SUPERADMIN)
        extra_fields.setdefault('access_level', AccessLevelChoices.EDIT)

        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser must have is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser must have is_superuser=True.')

        return self.create_user(username, password, **extra_fields)

class User(AbstractBaseUser, PermissionsMixin, TimeStampedModel):
    username = models.CharField(max_length=150, unique=True)
    name = models.CharField(max_length=255, blank=True)
    role = models.CharField(
        max_length=50,
        choices=RoleChoices.choices,
        default=RoleChoices.RFQ_TRACKER
    )
    access_level = models.CharField(
        max_length=10,
        choices=AccessLevelChoices.choices,
        default=AccessLevelChoices.EDIT,
    )
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    date_joined = models.DateTimeField(default=timezone.now)

    objects = UserManager()

    USERNAME_FIELD = 'username'
    REQUIRED_FIELDS = []

    class Meta:
        indexes = [
            models.Index(fields=['role', '-date_joined'], name='user_role_joined_idx'),
            models.Index(fields=['role', 'is_active'], name='user_role_active_idx'),
        ]

    @property
    def can_edit(self) -> bool:
        return self.access_level == AccessLevelChoices.EDIT

    def __str__(self):
        return f"{self.username} ({self.role} - {self.access_level})"

