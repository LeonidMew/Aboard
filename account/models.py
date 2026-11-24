from django.conf import settings
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models, transaction
from django.utils import timezone
from datetime import timedelta
import hashlib
import hmac
import secrets
import uuid

class CustomUserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError('The Email field must be set')
        email = self.normalize_email(email).lower()
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)

        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser must have is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser must have is_superuser=True.')

        return self.create_user(email, password, **extra_fields)

class CustomUser(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField(unique=True)
    first_name = models.CharField(max_length=30, blank=True)
    last_name = models.CharField(max_length=30, blank=True)
    is_active = models.BooleanField(default=False)
    is_staff = models.BooleanField(default=False)
    date_joined = models.DateTimeField(default=timezone.now)
    email_confirmed = models.BooleanField(default=False)
    confirmation_token = models.UUIDField(default=uuid.uuid4, editable=False, null=True)
    confirmation_token_created_at = models.DateTimeField(null=True, blank=True)

    objects = CustomUserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []

    def __str__(self):
        return self.email


class LoginAttempt(models.Model):
    key = models.CharField(max_length=64, unique=True)
    failures = models.PositiveIntegerField(default=0)
    window_started_at = models.DateTimeField(default=timezone.now)
    blocked_until = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = 'Попытка входа'
        verbose_name_plural = 'Попытки входа'

    @staticmethod
    def make_key(scope, value):
        return hmac.new(
            settings.SECRET_KEY.encode('utf-8'),
            f'{scope}:{value}'.encode('utf-8'),
            hashlib.sha256,
        ).hexdigest()

    @classmethod
    def blocked_until_for(cls, keys):
        return cls.objects.filter(
            key__in=keys,
            blocked_until__gt=timezone.now(),
        ).order_by('-blocked_until').values_list('blocked_until', flat=True).first()

    @classmethod
    def record_failure(cls, key, max_attempts, window_seconds, lockout_seconds):
        now = timezone.now()
        with transaction.atomic():
            attempt, created = cls.objects.select_for_update().get_or_create(
                key=key,
                defaults={'window_started_at': now},
            )
            window_expired = attempt.window_started_at <= now - timedelta(seconds=window_seconds)
            block_expired = attempt.blocked_until is not None and attempt.blocked_until <= now
            if not created and (window_expired or block_expired):
                attempt.failures = 0
                attempt.window_started_at = now
                attempt.blocked_until = None

            attempt.failures += 1
            if attempt.failures >= max_attempts:
                attempt.blocked_until = now + timedelta(seconds=lockout_seconds)
            attempt.save(update_fields=['failures', 'window_started_at', 'blocked_until'])
        return attempt.blocked_until

    @classmethod
    def reset(cls, keys):
        cls.objects.filter(key__in=keys).delete()


class MCPAPIKey(models.Model):
    user = models.OneToOneField(
        CustomUser,
        on_delete=models.CASCADE,
        related_name='mcp_api_key',
        verbose_name='Администратор',
    )
    prefix = models.CharField('Публичный идентификатор', max_length=12, unique=True)
    key_hash = models.CharField('SHA-256 ключа', max_length=64, unique=True)
    created_at = models.DateTimeField('Создан', auto_now_add=True)
    updated_at = models.DateTimeField('Обновлён', auto_now=True)
    last_used_at = models.DateTimeField('Последнее использование', blank=True, null=True)

    class Meta:
        verbose_name = 'Ключ MCP API'
        verbose_name_plural = 'Ключи MCP API'

    @staticmethod
    def hash_key(raw_key):
        return hashlib.sha256(raw_key.encode('utf-8')).hexdigest()

    @classmethod
    def issue_for_user(cls, user):
        if not user.is_active or not user.is_superuser:
            raise ValueError('Ключ MCP доступен только активному суперпользователю.')
        prefix = secrets.token_hex(6)
        raw_key = f'aboard_mcp_{prefix}_{secrets.token_urlsafe(32)}'
        key, _ = cls.objects.update_or_create(
            user=user,
            defaults={'prefix': prefix, 'key_hash': cls.hash_key(raw_key)},
        )
        return raw_key, key

    @classmethod
    def authenticate(cls, raw_key):
        if not raw_key:
            return None
        parts = raw_key.split('_', 3)
        if len(parts) != 4 or parts[:2] != ['aboard', 'mcp']:
            return None
        key = cls.objects.select_related('user').filter(prefix=parts[2]).first()
        if key is None or not hmac.compare_digest(key.key_hash, cls.hash_key(raw_key)):
            return None
        if not key.user.is_active or not key.user.is_superuser:
            return None
        key.last_used_at = timezone.now()
        key.save(update_fields=['last_used_at'])
        return key

    def __str__(self):
        return f'{self.user.email}: {self.prefix}'
