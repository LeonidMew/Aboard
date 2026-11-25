from django import forms
from django.conf import settings
from django.contrib.admin.forms import AdminAuthenticationForm
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm, PasswordResetForm, SetPasswordForm
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from .models import CustomUser, LoginAttempt
from formapp.formsCustom import CustomModelForm
import math

class CustomUserCreationForm(UserCreationForm):
    class Meta:
        model = CustomUser
        fields = ('email',)

    def __init__(self, *args, **kwargs):
        super(CustomUserCreationForm, self).__init__(*args, **kwargs)
        self.fields['email'].label = _('Электронная почта')
        self.fields['password1'].label = _('Пароль')
        self.fields['password2'].label = _('Повторите пароль')

        for name, field in self.fields.items():
            field.widget.attrs.update({'class': 'form-control'})

            # Get the model field to get its true type, not the form field's type
            #model_field = self._meta.model._meta.get_field(name)
            #field.testprop = model_field.__class__.__name__
            field.widget_name = field.widget.__class__.__name__

            sublabels = getattr(self.Meta, 'sublabels', None)
            if sublabels:
                field.subheader = sublabels.get(name)
            else:
                field.subheader = None

    def clean_email(self):
        return self.cleaned_data['email'].lower()


class LoginThrottleMixin:
    def clean(self):
        username = self.cleaned_data.get('username')
        password = self.cleaned_data.get('password')
        if not username or not password:
            return super().clean()

        username = username.lower()
        ip_address = self.request.META.get('REMOTE_ADDR', '') if self.request else ''
        attempts = (
            (LoginAttempt.make_key('account-ip', f'{username}:{ip_address}'), settings.LOGIN_IP_ATTEMPT_LIMIT),
            (LoginAttempt.make_key('account', username), settings.LOGIN_ACCOUNT_ATTEMPT_LIMIT),
        )
        keys = [key for key, _ in attempts]
        blocked_until = LoginAttempt.blocked_until_for(keys)
        if blocked_until is not None:
            self.raise_lockout_error(blocked_until)

        try:
            cleaned_data = super().clean()
        except forms.ValidationError:
            for key, limit in attempts:
                LoginAttempt.record_failure(
                    key,
                    limit,
                    settings.LOGIN_ATTEMPT_WINDOW_SECONDS,
                    settings.LOGIN_LOCKOUT_SECONDS,
                )
            raise

        LoginAttempt.reset(keys)
        return cleaned_data

    def raise_lockout_error(self, blocked_until):
        remaining_seconds = (blocked_until - timezone.now()).total_seconds()
        remaining_minutes = max(1, math.ceil(remaining_seconds / 60))
        raise forms.ValidationError(
            _('Слишком много неудачных попыток входа. Повторите через %(minutes)s мин.') % {'minutes': remaining_minutes},
            code='login_throttled',
        )


class LoginForm(LoginThrottleMixin, AuthenticationForm):
    username = forms.EmailField(widget=forms.EmailInput(attrs={'autofocus': True}))
    def __init__(self, *args, **kwargs):
        super(LoginForm, self).__init__(*args, **kwargs)
        self.error_messages['invalid_login'] = _('Пожалуйста, введите правильный email и пароль. Обратите внимание, что пароль может быть чувствительным к регистру.')

        self.fields['username'].label = _('Электронная почта')
        self.fields['password'].label = _('Пароль')

        for name, field in self.fields.items():
            field.widget.attrs.update({'class': 'form-control'})
            
            # Get the model field to get its true type, not the form field's type
            #model_field = self._meta.model._meta.get_field(name)
            #field.testprop = model_field.__class__.__name__
            field.widget_name = field.widget.__class__.__name__
    
    def clean_username(self):
      return self.cleaned_data['username'].lower()


class ThrottledAdminAuthenticationForm(LoginThrottleMixin, AdminAuthenticationForm):
    pass


class CustomPasswordResetForm(PasswordResetForm):
    def __init__(self, *args, **kwargs):
        super(CustomPasswordResetForm, self).__init__(*args, **kwargs)
        self.fields['email'].label = _('Электронная почта')
        #self.fields['email'].widget.attrs.update({'class': 'form-control'})
        for name, field in self.fields.items():
            field.widget.attrs.update({'class': 'form-control'})
            field.widget_name = field.widget.__class__.__name__

    def clean_email(self):
        return self.cleaned_data['email'].lower()

class CustomSetPasswordForm(SetPasswordForm):
    def __init__(self, *args, **kwargs):
        super(CustomSetPasswordForm, self).__init__(*args, **kwargs)
        self.fields['new_password1'].label = _('Новый пароль')
        self.fields['new_password2'].label = _('Подтверждение нового пароля')
        #self.fields['new_password1'].widget.attrs.update({'class': 'form-control'})
        #self.fields['new_password2'].widget.attrs.update({'class': 'form-control'})

        for name, field in self.fields.items():
            field.widget.attrs.update({'class': 'form-control'})
            field.widget_name = field.widget.__class__.__name__