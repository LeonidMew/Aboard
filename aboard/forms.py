from django import forms
from .models import Item, Comment
from formapp.formsCustom import CustomModelForm


class ItemForm(CustomModelForm):
    md_file = forms.FileField(
        label='Загрузить .md файл',
        required=False,
        widget=forms.FileInput(attrs={'class': 'form-control', 'accept': '.md'}),
        help_text='Загрузите файл .md, чтобы заполнить поле "Текст"'
    )

    class Meta:
        model = Item
        fields = ['title', 'description', 'cover', 'text', 'show_toc']
        icons = {'title': 'fa-solid fa-heading', 'description': 'fa-solid fa-align-left', 'cover': 'fa-solid fa-image', 'text': 'fa-solid fa-file-lines', 'show_toc': 'fa-solid fa-list', 'md_file': 'fa-solid fa-file-import'}
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Введите заголовок'}),
            'description': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Введите описание'}),
            'cover': forms.FileInput(attrs={'class': 'form-control'}),
            'text': forms.Textarea(attrs={'class': 'form-control', 'rows': 8, 'placeholder': 'Введите текст'}),
        }

    def clean_md_file(self):
        f = self.cleaned_data.get('md_file')
        if f:
            if not f.name.endswith('.md'):
                raise forms.ValidationError('Можно загружать только файлы с расширением .md')
        return f


class CommentForm(CustomModelForm):
    class Meta:
        model = Comment
        fields = ['author_name', 'author_email', 'text']
        icons = {'author_name': 'fa-solid fa-user', 'author_email': 'fa-solid fa-envelope', 'text': 'fa-solid fa-message'}
        widgets = {
            'author_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ваше имя'}),
            'author_email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Ваш email'}),
            'text': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Текст комментария', 'maxlength': 4096}),
        }
