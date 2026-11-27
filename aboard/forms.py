from django import forms
from django.conf import settings
from django.utils.translation import gettext_lazy as _
from .models import Item, Comment, HomePageSEO, transliterate_to_humanurl
from .images import CoverImageError, validate_cover_upload


ENGLISH_FIELD_NAMES = (
    'is_published_en', 'title_en', 'humanurl_en', 'description_en', 'cover_alt_en', 'text_en',
    'seo_title_en', 'seo_description_en', 'seo_keywords_en', 'canonical_en',
    'og_title_en', 'og_description_en',
)
HOME_ENGLISH_FIELD_NAMES = ENGLISH_FIELD_NAMES[6:]
from formapp.formsCustom import CustomModelForm


class ItemForm(CustomModelForm):
    SEO_FIELD_NAMES = (
        'seo_title', 'seo_description', 'seo_keywords', 'canonical_url',
        'robots', 'og_title', 'og_description', 'og_image',
    )
    TRANSLATION_FIELD_NAMES = ENGLISH_FIELD_NAMES

    humanurl = forms.CharField(
        label=_('ЧПУ (адрес страницы)'),
        max_length=255,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'адрес-страницы'}),
        help_text=_('Оставьте пустым, чтобы использовать заголовок. Русский текст автоматически транслитерируется.'),
    )

    humanurl_en = forms.CharField(
        label=_('ЧПУ английской версии'),
        max_length=255,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'english-page-url'}),
        help_text=_('Оставьте пустым, чтобы использовать английский заголовок.'),
    )

    md_file = forms.FileField(
        label=_('Загрузить .md файл'),
        required=False,
        widget=forms.FileInput(attrs={'class': 'form-control', 'accept': '.md'}),
        help_text=_('Загрузите файл .md, чтобы заполнить поле "Текст"')
    )

    class Meta:
        model = Item
        fields = [
            'title', 'humanurl', 'description', 'cover', 'cover_alt', 'text', 'show_toc', 'md_file',
            'seo_title', 'seo_description', 'seo_keywords', 'canonical_url',
            'robots', 'og_title', 'og_description', 'og_image',
            *ENGLISH_FIELD_NAMES,
        ]
        icons = {
            'title': 'fa-solid fa-heading',
            'humanurl': 'fa-solid fa-link',
            'description': 'fa-solid fa-align-left',
            'cover': 'fa-solid fa-image',
            'cover_alt': 'fa-solid fa-align-left',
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
            'cover_alt_en': 'fa-solid fa-align-left',
            'text_en': 'fa-solid fa-file-lines',
            'seo_title_en': 'fa-solid fa-magnifying-glass',
            'seo_description_en': 'fa-solid fa-align-left',
            'seo_keywords_en': 'fa-solid fa-tags',
            'canonical_en': 'fa-solid fa-link',
            'og_title_en': 'fa-solid fa-share-nodes',
            'og_description_en': 'fa-solid fa-align-left',
        }
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': _('Введите заголовок')}),
            'description': forms.TextInput(attrs={'class': 'form-control', 'placeholder': _('Введите описание')}),
            'cover': forms.FileInput(attrs={'class': 'form-control'}),
            'cover_alt': forms.TextInput(attrs={'class': 'form-control', 'placeholder': _('Описание изображения для скринридеров')}),
            'text': forms.Textarea(attrs={'class': 'form-control', 'rows': 8, 'placeholder': _('Введите текст')}),
            'seo_title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': _('Заголовок для поисковых систем')}),
            'seo_description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'seo_keywords': forms.TextInput(attrs={'class': 'form-control', 'placeholder': _('слово, фраза, ключевые слова')}),
            'canonical_url': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://example.com/page/'}),
            'og_title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': _('Заголовок при публикации ссылки')}),
            'og_description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'og_image': forms.ClearableFileInput(attrs={'class': 'form-control', 'accept': 'image/*'}),
            'title_en': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'English title'}),
            'description_en': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'English description'}),
            'cover_alt_en': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'English cover description'}),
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
            raise forms.ValidationError(_('Такой адрес уже используется другим материалом.'))
        return humanurl

    def clean_humanurl_en(self):
        value = self.cleaned_data.get('humanurl_en')
        if not value:
            return None
        humanurl = transliterate_to_humanurl(value)
        other_items = Item.objects.exclude(pk=self.instance.pk).only('humanurl_en', 'title_en')
        if any(item.url_slug_en == humanurl for item in other_items):
            raise forms.ValidationError(_('Такой английский адрес уже используется другим материалом.'))
        return humanurl

    def clean_cover(self):
        cover = self.cleaned_data.get('cover')
        uploaded = self.files.get('cover')
        if uploaded:
            try:
                validate_cover_upload(uploaded)
            except CoverImageError as exc:
                raise forms.ValidationError(str(exc)) from exc
        return cover

    def clean_md_file(self):
        f = self.cleaned_data.get('md_file')
        if f:
            if not f.name.endswith('.md'):
                raise forms.ValidationError(_('Можно загружать только файлы с расширением .md'))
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
            'seo_title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': _('Заголовок главной для поисковых систем')}),
            'seo_description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'seo_keywords': forms.TextInput(attrs={'class': 'form-control', 'placeholder': _('слово, фраза, ключевые слова')}),
            'canonical_url': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://example.com/'}),
            'og_title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': _('Заголовок при публикации ссылки')}),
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
        label=_('Заголовок изображения'),
        max_length=255,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': _('Например: Схема работы сервиса')}),
        help_text=_('Из заголовка формируются ЧПУ файла и начальный alt-текст.'),
    )
    image = forms.FileField(
        label=_('Файл изображения'),
        widget=forms.FileInput(attrs={'class': 'form-control', 'accept': '.jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp'}),
        help_text=_('JPEG, PNG или WebP без анимации. Изображение будет подготовлено для веба и сохранено как WebP.'),
    )

    def clean_title(self):
        return self.cleaned_data['title'].strip()

    def clean_image(self):
        uploaded = self.cleaned_data['image']
        extension = uploaded.name.rsplit('.', 1)[-1].lower() if '.' in uploaded.name else ''
        if extension not in {'jpg', 'jpeg', 'png', 'webp'}:
            raise forms.ValidationError(_('Разрешены только файлы .jpg, .jpeg, .png и .webp.'))
        if uploaded.size > settings.MCP_IMAGE_MAX_UPLOAD_BYTES:
            raise forms.ValidationError(_('Размер файла превышает 20 MiB.'))
        return uploaded


class CommentForm(CustomModelForm):
    author_name = forms.CharField(
        label=_('Имя'),
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': _('Ваше имя (необязательно)')}),
    )
    author_email = forms.EmailField(
        label='EMail',
        required=False,
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': _('Ваш email (необязательно)')}),
    )

    class Meta:
        model = Comment
        fields = ['author_name', 'author_email', 'text']
        icons = {'author_name': 'fa-solid fa-user', 'author_email': 'fa-solid fa-envelope', 'text': 'fa-solid fa-message'}
        widgets = {
            'text': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': _('Текст комментария'), 'maxlength': 4096}),
        }

    def __init__(self, *args, **kwargs):
        kwargs.pop('language', None)
        super().__init__(*args, **kwargs)
        self.fields['author_name'].required = False
        self.fields['author_email'].required = False
        self.fields['author_name'].widget.attrs.pop('required', None)
        self.fields['author_email'].widget.attrs.pop('required', None)


class FeedbackForm(forms.Form):
    name = forms.CharField(
        label=_('Имя'),
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': _('Ваше имя')}),
    )
    email = forms.EmailField(
        label='Email',
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': _('Ваш email')}),
    )
    message = forms.CharField(
        label=_('Сообщение'),
        max_length=4096,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 6, 'placeholder': _('Текст сообщения'), 'maxlength': 4096}),
    )

    def __init__(self, *args, **kwargs):
        kwargs.pop('language', None)
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            field.widget_name = field.widget.__class__.__name__
            field.icon = {'name': 'fa-solid fa-user', 'email': 'fa-solid fa-envelope', 'message': 'fa-solid fa-paper-plane'}.get(name, '')
            field.subheader = None
