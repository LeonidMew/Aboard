from django import forms
from .models import Item
from formapp.formsCustom import CustomModelForm


class ItemForm(CustomModelForm):
    class Meta:
        model = Item
        fields = ['title', 'description', 'cover', 'text']
        icons = {'title': 'fa-solid fa-heading', 'description': 'fa-solid fa-align-left', 'cover': 'fa-solid fa-image', 'text': 'fa-solid fa-file-lines'}
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Введите заголовок'}),
            'description': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Введите описание'}),
            'cover': forms.FileInput(attrs={'class': 'form-control'}),
            'text': forms.Textarea(attrs={'class': 'form-control', 'rows': 8, 'placeholder': 'Введите текст'}),
        }
