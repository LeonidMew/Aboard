from django import forms
from django.conf import settings
from .models import Item, Comment, HomePageSEO, transliterate_to_humanurl


ENGLISH_FIELD_NAMES = (
    'is_published_en', 'title_en', 'humanurl_en', 'description_en', 'text_en',
    'seo_title_en', 'seo_description_en', 'seo_keywords_en', 'canonical_en',
    'og_title_en', 'og_description_en',
)
HOME_ENGLISH_FIELD_NAMES = ENGLISH_FIELD_NAMES[5:]
from formapp.formsCustom import CustomModelForm


class ItemForm(CustomModelForm):
    SEO_FIELD_NAMES = (
        'seo_title', 'seo_description', 'seo_keywords', 'canonical_url',
        'robots', 'og_title', 'og_description', 'og_image',
    )
    TRANSLATION_FIELD_NAMES = ENGLISH_FIELD_NAMES

    humanurl = forms.CharField(
        label='ЧПУ (адрес страницы)',
        max_length=255,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'адрес-страницы'}),
        help_text='Оставьте пустым, чтобы использовать заголовок. Русский текст автоматически транслитерируется.',
    )

    humanurl_en = forms.CharField(
        label='ЧПУ английской версии',
        max_length=255,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'english-page-url'}),
        help_text='Оставьте пустым, чтобы использовать английский заголовок.',
    )

    md_file = forms.FileField(
        label='Загрузить .md файл',
        required=False,
        widget=forms.FileInput(attrs={'class': 'form-control', 'accept': '.md'}),
        help_text='Загрузите файл .md, чтобы заполнить поле "Текст"'
    )

    class Meta:
        model = Item
        fields = [
            'title', 'humanurl', 'description', 'cover', 'text', 'show_toc', 'md_file',
            'seo_title', 'seo_description', 'seo_keywords', 'canonical_url',
            'robots', 'og_title', 'og_description', 'og_image',
            *ENGLISH_FIELD_NAMES,
        ]
        icons = {
            'title': 'fa-solid fa-heading',
            'humanurl': 'fa-solid fa-link',
            'description': 'fa-solid fa-align-left',
            'cover': 'fa-solid fa-image',
            'text': 'fa-solid fa-file-lines',
            'show_toc': 'fa-solid fa-list',
            'md_file': 'fa-solid fa-file-import',
            'seo_title': 'fa-solid fa-magnifying-glass',
            'seo_description': 'fa-solid fa-align-left',
            'seo_keywords': 'fa-solid fa-tags',
            'canonical_url': 'fa-solid fa-link',
            'robots': 'fa-solid fa-robot',
            'og_title': 'fa-solid fa-share-nodes',
            'og_description': 'fa-solid fa-align-left',
            'og_image': 'fa-solid fa-image',
            'is_published_en': 'fa-solid fa-language',
            'title_en': 'fa-solid fa-heading',
            'humanurl_en': 'fa-solid fa-link',
            'description_en': 'fa-solid fa-align-left',
            'text_en': 'fa-solid fa-file-lines',
            'seo_title_en': 'fa-solid fa-magnifying-glass',
            'seo_description_en': 'fa-solid fa-align-left',
            'seo_keywords_en': 'fa-solid fa-tags',
            'canonical_en': 'fa-solid fa-link',
            'og_title_en': 'fa-solid fa-share-nodes',
            'og_description_en': 'fa-solid fa-align-left',
        }
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Введите заголовок'}),
            'description': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Введите описание'}),
            'cover': forms.FileInput(attrs={'class': 'form-control'}),
            'text': forms.Textarea(attrs={'class': 'form-control', 'rows': 8, 'placeholder': 'Введите текст'}),
            'seo_title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Заголовок для поисковых систем'}),
            'seo_description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'seo_keywords': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'слово, фраза, ключевые слова'}),
            'canonical_url': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://example.com/page/'}),
            'og_title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Заголовок при публикации ссылки'}),
            'og_description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'og_image': forms.ClearableFileInput(attrs={'class': 'form-control', 'accept': 'image/*'}),
            'title_en': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'English title'}),
            'description_en': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'English description'}),
            'text_en': forms.Textarea(attrs={'class': 'form-control', 'rows': 8, 'placeholder': 'English Markdown text'}),
            'seo_title_en': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'English search title'}),
            'seo_description_en': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'seo_keywords_en': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'keyword, phrase'}),
            'canonical_en': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://example.com/en/page/'}),
            'og_title_en': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'English social sharing title'}),
            'og_description_en': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }

    def main_fields(self):
        excluded = set(self.SEO_FIELD_NAMES) | set(self.TRANSLATION_FIELD_NAMES)
        return [self[name] for name in self.fields if name not in excluded]

    def seo_fields(self):
        return [self[name] for name in self.SEO_FIELD_NAMES]

    def translation_fields(self):
        return [self[name] for name in self.TRANSLATION_FIELD_NAMES]

    def has_seo_errors(self):
        return any(self[name].errors for name in self.SEO_FIELD_NAMES)

    def has_translation_errors(self):
        return any(self[name].errors for name in self.TRANSLATION_FIELD_NAMES)

    def clean_humanurl(self):
        value = self.cleaned_data.get('humanurl')
        if not value:
            return None
        humanurl = transliterate_to_humanurl(value)
        other_items = Item.objects.exclude(pk=self.instance.pk).only('humanurl', 'title')
        if any(item.url_slug == humanurl for item in other_items):
            raise forms.ValidationError('Такой адрес уже используется другим материалом.')
        return humanurl

    def clean_humanurl_en(self):
        value = self.cleaned_data.get('humanurl_en')
        if not value:
            return None
        humanurl = transliterate_to_humanurl(value)
        other_items = Item.objects.exclude(pk=self.instance.pk).only('humanurl_en', 'title_en')
        if any(item.url_slug_en == humanurl for item in other_items):
            raise forms.ValidationError('Такой английский адрес уже используется другим материалом.')
        return humanurl

    def clean_md_file(self):
        f = self.cleaned_data.get('md_file')
        if f:
            if not f.name.endswith('.md'):
                raise forms.ValidationError('Можно загружать только файлы с расширением .md')
        return f


class HomePageSEOForm(CustomModelForm):
    TRANSLATION_FIELD_NAMES = HOME_ENGLISH_FIELD_NAMES

    class Meta:
        model = HomePageSEO
        fields = [
            'seo_title', 'seo_description', 'seo_keywords', 'canonical_url',
            'robots', 'og_title', 'og_description', 'og_image',
            *HOME_ENGLISH_FIELD_NAMES,
        ]
        icons = {
            'seo_title': 'fa-solid fa-magnifying-glass',
            'seo_description': 'fa-solid fa-align-left',
            'seo_keywords': 'fa-solid fa-tags',
            'canonical_url': 'fa-solid fa-link',
            'robots': 'fa-solid fa-robot',
            'og_title': 'fa-solid fa-share-nodes',
            'og_description': 'fa-solid fa-align-left',
            'og_image': 'fa-solid fa-image',
            'seo_title_en': 'fa-solid fa-magnifying-glass',
            'seo_description_en': 'fa-solid fa-align-left',
            'seo_keywords_en': 'fa-solid fa-tags',
            'canonical_en': 'fa-solid fa-link',
            'og_title_en': 'fa-solid fa-share-nodes',
            'og_description_en': 'fa-solid fa-align-left',
        }
        widgets = {
            'seo_title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Заголовок главной для поисковых систем'}),
            'seo_description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'seo_keywords': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'слово, фраза, ключевые слова'}),
            'canonical_url': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://example.com/'}),
            'og_title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Заголовок при публикации ссылки'}),
            'og_description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'og_image': forms.ClearableFileInput(attrs={'class': 'form-control', 'accept': 'image/*'}),
            'seo_title_en': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'English homepage search title'}),
            'seo_description_en': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'seo_keywords_en': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'keyword, phrase'}),
            'canonical_en': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://example.com/en/'}),
            'og_title_en': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'English social sharing title'}),
            'og_description_en': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }

    def main_fields(self):
        return [self[name] for name in self.fields if name not in self.TRANSLATION_FIELD_NAMES]

    def translation_fields(self):
        return [self[name] for name in self.TRANSLATION_FIELD_NAMES]

    def has_translation_errors(self):
        return any(self[name].errors for name in self.TRANSLATION_FIELD_NAMES)


class MCPImageUploadForm(forms.Form):
    title = forms.CharField(
        label='Заголовок изображения',
        max_length=255,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Например: Схема работы сервиса'}),
        help_text='Из заголовка формируются ЧПУ файла и начальный alt-текст.',
    )
    image = forms.FileField(
        label='Файл изображения',
        widget=forms.FileInput(attrs={'class': 'form-control', 'accept': '.jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp'}),
        help_text='JPEG, PNG или WebP без анимации. Изображение будет подготовлено для веба и сохранено как WebP.',
    )

    def clean_title(self):
        return self.cleaned_data['title'].strip()

    def clean_image(self):
        uploaded = self.cleaned_data['image']
        extension = uploaded.name.rsplit('.', 1)[-1].lower() if '.' in uploaded.name else ''
        if extension not in {'jpg', 'jpeg', 'png', 'webp'}:
            raise forms.ValidationError('Разрешены только файлы .jpg, .jpeg, .png и .webp.')
        if uploaded.size > settings.MCP_IMAGE_MAX_UPLOAD_BYTES:
            raise forms.ValidationError('Размер файла превышает 20 MiB.')
        return uploaded


class CommentForm(CustomModelForm):
    author_name = forms.CharField(
        label='Имя',
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ваше имя (необязательно)'}),
    )
    author_email = forms.EmailField(
        label='EMail',
        required=False,
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Ваш email (необязательно)'}),
    )

    class Meta:
        model = Comment
        fields = ['author_name', 'author_email', 'text']
        icons = {'author_name': 'fa-solid fa-user', 'author_email': 'fa-solid fa-envelope', 'text': 'fa-solid fa-message'}
        widgets = {
            'text': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Текст комментария', 'maxlength': 4096}),
        }

    def __init__(self, *args, **kwargs):
        language = kwargs.pop('language', 'ru')
        super().__init__(*args, **kwargs)
        self.fields['author_name'].required = False
        self.fields['author_email'].required = False
        self.fields['author_name'].widget.attrs.pop('required', None)
        self.fields['author_email'].widget.attrs.pop('required', None)
        if language == 'en':
            self.fields['author_name'].label = 'Name'
            self.fields['author_name'].widget.attrs['placeholder'] = 'Your name (optional)'
            self.fields['author_email'].widget.attrs['placeholder'] = 'Your email (optional)'
            self.fields['text'].label = 'Comment'
            self.fields['text'].widget.attrs['placeholder'] = 'Your comment'


class FeedbackForm(forms.Form):
    name = forms.CharField(
        label='Имя',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ваше имя'}),
    )
    email = forms.EmailField(
        label='Email',
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Ваш email'}),
    )
    message = forms.CharField(
        label='Сообщение',
        max_length=4096,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 6, 'placeholder': 'Текст сообщения', 'maxlength': 4096}),
    )

    def __init__(self, *args, **kwargs):
        language = kwargs.pop('language', 'ru')
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            field.widget_name = field.widget.__class__.__name__
            field.icon = {'name': 'fa-solid fa-user', 'email': 'fa-solid fa-envelope', 'message': 'fa-solid fa-paper-plane'}.get(name, '')
            field.subheader = None
        if language == 'en':
            self.fields['name'].label = 'Name'
            self.fields['name'].widget.attrs['placeholder'] = 'Your name'
            self.fields['email'].widget.attrs['placeholder'] = 'Your email'
            self.fields['message'].label = 'Message'
            self.fields['message'].widget.attrs['placeholder'] = 'Your message'
