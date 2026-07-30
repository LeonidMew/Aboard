from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm, PasswordResetForm, SetPasswordForm
from .models import CustomUser
from formapp.formsCustom import CustomModelForm

class CustomUserCreationForm(UserCreationForm):
    class Meta:
        model = CustomUser
        fields = ('email',)

    def __init__(self, *args, **kwargs):
        super(CustomUserCreationForm, self).__init__(*args, **kwargs)
        self.fields['email'].label = 'Электронная почта'
        self.fields['password1'].label = 'Пароль'
        self.fields['password2'].label = 'Повторите пароль'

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


class LoginForm(AuthenticationForm):
    username = forms.EmailField(widget=forms.EmailInput(attrs={'autofocus': True}))
    def __init__(self, *args, **kwargs):
        super(LoginForm, self).__init__(*args, **kwargs)
        self.error_messages['invalid_login'] = 'Пожалуйста, введите правильный email и пароль. Обратите внимание, что пароль может быть чувствительным к регистру.'

        self.fields['username'].label = 'Электронная почта'
        self.fields['password'].label = 'Пароль'

        for name, field in self.fields.items():
            field.widget.attrs.update({'class': 'form-control'})
            
            # Get the model field to get its true type, not the form field's type
            #model_field = self._meta.model._meta.get_field(name)
            #field.testprop = model_field.__class__.__name__
            field.widget_name = field.widget.__class__.__name__
    
    def clean_username(self):
      return self.cleaned_data['username'].lower()




class CustomPasswordResetForm(PasswordResetForm):
    def __init__(self, *args, **kwargs):
        super(CustomPasswordResetForm, self).__init__(*args, **kwargs)
        self.fields['email'].label = "Электронная почта"
        #self.fields['email'].widget.attrs.update({'class': 'form-control'})
        for name, field in self.fields.items():
            field.widget.attrs.update({'class': 'form-control'})
            field.widget_name = field.widget.__class__.__name__

    def clean_email(self):
        return self.cleaned_data['email'].lower()

class CustomSetPasswordForm(SetPasswordForm):
    def __init__(self, *args, **kwargs):
        super(CustomSetPasswordForm, self).__init__(*args, **kwargs)
        self.fields['new_password1'].label = "Новый пароль"
        self.fields['new_password2'].label = "Подтверждение нового пароля"
        #self.fields['new_password1'].widget.attrs.update({'class': 'form-control'})
        #self.fields['new_password2'].widget.attrs.update({'class': 'form-control'})

        for name, field in self.fields.items():
            field.widget.attrs.update({'class': 'form-control'})
            field.widget_name = field.widget.__class__.__name__