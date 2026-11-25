from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.views import LoginView
from django.views.generic import CreateView, FormView
from django.urls import reverse_lazy
from django.contrib.auth import views as auth_views
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone
from django.utils.translation import gettext as _
from .forms import CustomUserCreationForm, LoginForm, CustomPasswordResetForm, CustomSetPasswordForm
from .models import CustomUser

from functools import wraps
from django.contrib.auth.decorators import login_required

def check_access(view_func):
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_staff:
            messages.error(request, _('У вас нет доступа к этой странице.'))
            return redirect('login')
        return view_func(request, *args, **kwargs)
    return login_required(_wrapped_view, login_url='login')

def check_admin_access(view_func):
    """Декоратор: доступ только для суперпользователей (admin)."""
    @user_passes_test(lambda u: u.is_superuser, login_url='login')
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        return view_func(request, *args, **kwargs)
    return _wrapped_view

class RegisterView(CreateView):
    form_class = CustomUserCreationForm
    template_name = 'account/register.html'
    success_url = reverse_lazy('login')

    def form_valid(self, form):
        user = form.save(commit=False)
        user.confirmation_token_created_at = timezone.now()
        user.save()

        current_site = self.request.get_host()
        scheme = self.request.scheme
        activation_link = f"{scheme}://{current_site}/account/activate/{user.confirmation_token}/"

        send_mail(
            _('Активируйте ваш аккаунт'),
            _('Пожалуйста, перейдите по следующей ссылке, чтобы активировать свой аккаунт: %(link)s') % {'link': activation_link},
            settings.DEFAULT_FROM_EMAIL,
            [user.email],
            fail_silently=False,
        )
        return redirect('login')

from django.contrib import messages
from datetime import timedelta

def activate_account(request, token):
    user = get_object_or_404(CustomUser, confirmation_token=token)
    
    token_creation_time = user.confirmation_token_created_at
    if token_creation_time < timezone.now() - timedelta(hours=24):
        # Handle expired token, maybe redirect to a specific error page
        return redirect('register')

    if user:
        user.is_active = True
        user.email_confirmed = True
        user.confirmation_token = None
        user.confirmation_token_created_at = None
        user.save()
        messages.success(request, _('Ваш аккаунт успешно активирован! Теперь вы можете войти.'))
        return redirect('login')
    return redirect('register')

class CustomLoginView(LoginView):
    form_class = LoginForm
    template_name = 'account/login.html'
    next_page = reverse_lazy('item_list')

def logout_view(request):
    logout(request)
    return redirect('item_list')

class CustomPasswordResetView(auth_views.PasswordResetView):
    template_name = 'account/password_reset.html'
    email_template_name = 'account/password_reset_email.html'
    success_url = reverse_lazy('password_reset_done')
    form_class = CustomPasswordResetForm


class CustomPasswordResetDoneView(auth_views.PasswordResetDoneView):
    template_name = 'account/password_reset_done.html'

class CustomPasswordResetConfirmView(auth_views.PasswordResetConfirmView):
    template_name = 'account/password_reset_confirm.html'
    success_url = reverse_lazy('password_reset_complete')
    form_class = CustomSetPasswordForm

class CustomPasswordResetCompleteView(auth_views.PasswordResetCompleteView):
    template_name = 'account/password_reset_complete.html'
