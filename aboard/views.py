from io import BytesIO
import os

from django.shortcuts import render, get_object_or_404, redirect
from django.http import FileResponse, Http404
from django.core.mail import send_mail, EmailMultiAlternatives
from django.template.loader import render_to_string
from django.conf import settings
from django.contrib import messages
from django.templatetags.static import static
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST
import logging
from account.models import MCPAPIKey
from account.views import check_admin_access
from .models import Item, Comment, HomePageSEO, MCPUploadTicket, build_unique_humanurl, build_unique_humanurl_en
from .forms import ItemForm, CommentForm, FeedbackForm, HomePageSEOForm, MCPImageUploadForm
from .images import CoverImageError, cover_srcset, generate_cover_variants
from mcp_server.images import ImageUploadError, upload_ticket_image

logger = logging.getLogger(__name__)


def hreflang_links(request, ru_path, en_path=None):
    links = [{'language': 'ru', 'url': request.build_absolute_uri(ru_path)}]
    if en_path:
        links.append({'language': 'en', 'url': request.build_absolute_uri(en_path)})
    links.append({'language': 'x-default', 'url': request.build_absolute_uri(ru_path)})
    return links


def localize_cover_alt(item, language):
    english = language == 'en'
    item.display_cover_alt = (item.cover_alt_en if english else item.cover_alt) or (item.title_en if english else item.title)
    item.cover_srcset = cover_srcset(item.cover)


def localize_item(item, language):
    english = language == 'en'
    item.display_title = item.title_en if english else item.title
    item.display_description = item.description_en if english else item.description
    item.display_text = item.text_en if english else item.text
    localize_cover_alt(item, language)
    item.display_url = item.get_absolute_url_en() if english else item.get_absolute_url()
    return item


def set_item_language_urls(request, item):
    has_english = item.is_published_en and not item.is_deleted
    en_path = item.get_absolute_url_en() if has_english else reverse('en:item_list')
    request.language_urls = {'ru': item.get_absolute_url(), 'en': en_path}
    request.english_suggestion_url = en_path
    return has_english


def homepage_seo_context(request, seo_settings):
    language = request.site_language
    english = language == 'en'
    home_path = reverse('en:item_list' if english else 'item_list')
    ru_path = reverse('item_list')
    en_path = reverse('en:item_list')
    site_url = request.build_absolute_uri(home_path)
    title = (seo_settings.seo_title_en if english else seo_settings.seo_title) if seo_settings else ''
    description = (seo_settings.seo_description_en if english else seo_settings.seo_description) if seo_settings else ''
    keywords = (seo_settings.seo_keywords_en if english else seo_settings.seo_keywords) if seo_settings else ''
    og_title = (seo_settings.og_title_en if english else seo_settings.og_title) if seo_settings else ''
    og_description = (seo_settings.og_description_en if english else seo_settings.og_description) if seo_settings else ''
    canonical = (seo_settings.canonical_en if english else seo_settings.canonical_url) if seo_settings else ''
    og_image = request.build_absolute_uri(seo_settings.og_image.url) if seo_settings and seo_settings.og_image else ''
    page_url = canonical or request.build_absolute_uri(request.path)
    display_title = title or 'LeonidMew'
    structured_data = {
        '@context': 'https://schema.org',
        '@type': 'CollectionPage',
        'name': display_title,
        'url': page_url,
        'inLanguage': language,
        'isPartOf': {
            '@type': 'WebSite',
            'name': 'LeonidMew',
            'url': site_url,
        },
    }
    if description:
        structured_data['description'] = description
    if og_image:
        structured_data['image'] = [og_image]

    return {
        'title': title,
        'description': description,
        'keywords': keywords,
        'robots': seo_settings.robots if seo_settings else '',
        'canonical_url': page_url,
        'hreflang': hreflang_links(request, ru_path, en_path),
        'og_title': og_title or display_title,
        'og_description': og_description or description,
        'og_image': og_image,
        'og_image_alt': og_title or display_title,
        'og_type': 'website',
        'og_locale': 'en_US' if english else 'ru_RU',
        'og_locale_alternate': 'ru_RU' if english else 'en_US',
        'twitter_card': 'summary_large_image' if og_image else 'summary',
        'structured_data': structured_data,
    }


def item_list(request):
    language = request.site_language
    items = Item.objects.all()
    if language == 'en':
        items = items.filter(is_published_en=True)
    if not request.user.is_authenticated:
        items = items.filter(is_deleted=False)
    items = [localize_item(item, language) for item in items]
    seo_settings = HomePageSEO.objects.first()
    context = {
        'items': items,
        'page_title': _('Публикации'),
        'seo': homepage_seo_context(request, seo_settings),
    }
    return render(request, 'aboard/item_list.html', context)


@check_admin_access
def mcp_api_key_manage(request):
    raw_key = None
    if request.method == 'POST':
        raw_key, api_key = MCPAPIKey.issue_for_user(request.user)
        messages.success(request, _('Новый MCP-ключ создан. Прежний ключ больше не действует.'))
    else:
        api_key = MCPAPIKey.objects.filter(user=request.user).first()
    return render(request, 'aboard/mcp_api_key.html', {
        'api_key': api_key,
        'raw_key': raw_key,
        'page': {'title': _('Ключ MCP API')},
    })


@check_admin_access
def mcp_image_upload(request, ticket_id):
    ticket = get_object_or_404(MCPUploadTicket, pk=ticket_id, user=request.user)
    image = getattr(ticket, 'image', None)
    if ticket.used_at is not None:
        return render(request, 'aboard/mcp_image_upload.html', {
            'ticket': ticket,
            'image': image,
            'page': {'title': _('Изображение загружено')},
        }, status=200 if request.method == 'GET' else 409)
    if ticket.is_expired:
        return render(request, 'aboard/mcp_image_upload.html', {
            'ticket': ticket,
            'page': {'title': _('Тикет истёк')},
        }, status=410)

    if request.method == 'POST':
        form = MCPImageUploadForm(request.POST, request.FILES)
        if form.is_valid():
            uploaded = form.cleaned_data['image']
            try:
                upload_ticket_image(
                    ticket.pk,
                    request.user,
                    uploaded.read(),
                    form.cleaned_data['title'],
                    uploaded.name,
                )
            except ImageUploadError as exc:
                form.add_error('image', exc.message)
            else:
                messages.success(request, _('Изображение подготовлено для веба и сохранено. Тикет использован.'))
                return redirect('mcp_image_upload', ticket_id=ticket.pk)
    else:
        form = MCPImageUploadForm()
    return render(request, 'aboard/mcp_image_upload.html', {
        'ticket': ticket,
        'form': form,
        'page': {'title': _('Загрузка изображения MCP')},
    })


@check_admin_access
def scale_images(request):
    items = list(Item.objects.exclude(cover='').filter(cover__isnull=False).order_by('pk').only('title', 'cover'))
    results = None
    if request.method == 'POST':
        results = {'processed': 0, 'files': 0, 'small': 0, 'errors': []}
        for item in items:
            try:
                widths = generate_cover_variants(item.cover)
            except (CoverImageError, OSError) as exc:
                results['errors'].append({'item': item, 'message': str(exc)})
                continue
            results['processed'] += 1
            results['files'] += len(widths)
            if widths == ['original']:
                results['small'] += 1
    return render(request, 'aboard/scale_images.html', {
        'cover_count': len(items),
        'results': results,
        'page': {'title': _('Масштабирование обложек')},
    })


@check_admin_access
def homepage_seo_edit(request):
    seo_settings = HomePageSEO.objects.first()
    if request.method == 'POST':
        form = HomePageSEOForm(request.POST, request.FILES, instance=seo_settings)
        if form.is_valid():
            form.save()
            messages.success(request, _('SEO главной страницы сохранено.'))
            return redirect('en:item_list' if request.site_language == 'en' else 'item_list')
    else:
        form = HomePageSEOForm(instance=seo_settings)
    context = {
        'form': form,
        'form_title': _('SEO главной страницы'),
        'page': {'title': _('SEO главной страницы')},
    }
    return render(request, 'formapp/form_generic.html', context)


@check_admin_access
def item_create(request):
    if request.method == 'POST':
        form = ItemForm(request.POST, request.FILES)
        if form.is_valid():
            item = form.save(commit=False)
            md_file = form.cleaned_data.get('md_file')
            if md_file:
                item.text = md_file.read().decode('utf-8')
            item.save()
            return redirect('en:item_list' if request.site_language == 'en' else 'item_list')
    else:
        form = ItemForm()
    localize_cover_alt(form.instance, request.site_language)
    context = {'form': form, 'form_title': _('Добавить элемент'), 'page_title': _('Добавить элемент')}
    return render(request, 'aboard/item_form.html', context)


@check_admin_access
def item_edit(request, pk):
    item = get_object_or_404(Item, pk=pk)
    original_humanurl = item.humanurl
    original_title = item.title
    original_humanurl_en = item.humanurl_en
    original_title_en = item.title_en
    if request.method == 'POST':
        form = ItemForm(request.POST, request.FILES, instance=item)
        if form.is_valid():
            item = form.save(commit=False)
            if not original_humanurl and not item.humanurl:
                item.humanurl = build_unique_humanurl(original_title, exclude_pk=item.pk)
            if not original_humanurl_en and not item.humanurl_en and original_title_en:
                item.humanurl_en = build_unique_humanurl_en(original_title_en, exclude_pk=item.pk)
            md_file = form.cleaned_data.get('md_file')
            if md_file:
                item.text = md_file.read().decode('utf-8')
            item.save()
            return redirect('en:item_list' if request.site_language == 'en' else 'item_list')
    else:
        form = ItemForm(instance=item)
    localize_cover_alt(form.instance, request.site_language)
    context = {
        'form': form,
        'form_title': _('Редактирование: %(title)s') % {'title': item.title},
        'page_title': _('Редактирование'),
    }
    return render(request, 'aboard/item_form.html', context)


@check_admin_access
def item_delete(request, pk):
    item = get_object_or_404(Item, pk=pk)
    localize_item(item, request.site_language)
    if request.method == 'POST':
        if not item.is_deleted:
            item.is_deleted = True
            item.deleted_at = timezone.now()
            item.save(update_fields=['is_deleted', 'deleted_at'])
        messages.success(request, _('Материал «%(title)s» помечен как удалённый.') % {'title': item.title})
        return redirect('en:item_list' if request.site_language == 'en' else 'item_list')
    context = {
        'item': item,
        'page': {'title': _('Удаление: %(title)s') % {'title': item.title}},
    }
    return render(request, 'aboard/item_confirm_delete.html', context)


@check_admin_access
@require_POST
def item_restore(request, pk):
    item = get_object_or_404(Item, pk=pk)
    if item.is_deleted:
        item.is_deleted = False
        item.deleted_at = None
        item.created_at = timezone.now()
        item.save(update_fields=['is_deleted', 'deleted_at', 'created_at'])
    messages.success(request, _('Материал «%(title)s» восстановлен.') % {'title': item.title})
    return redirect('en:item_list' if request.site_language == 'en' else 'item_list')


@check_admin_access
def item_download_text(request, pk, language='ru'):
    item = get_object_or_404(Item, pk=pk)
    english = language == 'en'
    if english and not item.text_en:
        raise Http404
    title = item.title_en if english else item.title
    text = item.text_en if english else item.text
    return FileResponse(
        BytesIO(text.encode('utf-8')),
        as_attachment=True,
        filename=f'{item.pk}-{language}-{title}.md',
        content_type='text/markdown; charset=utf-8',
    )


@check_admin_access
def item_download_cover(request, pk):
    item = get_object_or_404(Item, pk=pk)
    if not item.cover:
        raise Http404
    extension = os.path.splitext(item.cover.name)[1]
    return FileResponse(
        item.cover.open('rb'),
        as_attachment=True,
        filename=f'{item.pk}-image-{item.title}{extension}',
        content_type='application/octet-stream',
    )


def item_detail_legacy(request, pk):
    item = get_object_or_404(Item, pk=pk)
    if item.is_deleted and not request.user.is_authenticated:
        raise Http404(_('Материал удалён.'))
    if request.site_language == 'en':
        if not item.is_published_en:
            raise Http404(_('Английская версия не опубликована.'))
        return redirect(item.get_absolute_url_en(), permanent=True)
    return redirect(item, permanent=True)


def item_detail(request, humanurl):
    language = request.site_language
    english = language == 'en'
    if english:
        item = Item.objects.filter(humanurl_en=humanurl, is_published_en=True).first()
        if item is None:
            item = next(
                (
                    candidate
                    for candidate in Item.objects.filter(humanurl_en__isnull=True, is_published_en=True)
                    if candidate.url_slug_en == humanurl
                ),
                None,
            )
    else:
        item = Item.objects.filter(humanurl=humanurl).first()
        if item is None:
            item = next(
                (candidate for candidate in Item.objects.filter(humanurl__isnull=True) if candidate.url_slug == humanurl),
                None,
            )
    if item is None:
        raise Http404(_('Материал не найден.'))
    if item.is_deleted and not request.user.is_authenticated:
        raise Http404(_('Материал удалён.'))
    localize_item(item, language)
    has_english = set_item_language_urls(request, item)
    comments = item.comments.filter(is_approved=True)
    if request.method == 'POST':
        comment_form = CommentForm(request.POST, language=language)
        if comment_form.is_valid():
            comment = comment_form.save(commit=False)
            comment.item = item
            if not comment.author_name:
                comment.author_name = _('Аноним')
            comment.save()
            site_url = request.build_absolute_uri('/')[:-1]
            moderation_url = request.build_absolute_uri('/aboard/moderation/')
            item_url = request.build_absolute_uri(item.get_absolute_url())
            html_message = render_to_string('aboard/emails/comment_new.html', {
                'comment': comment,
                'item': item,
                'item_url': item_url,
                'moderation_url': moderation_url,
                'site_url': site_url,
            })
            email_msg = EmailMultiAlternatives(
                _('Новый комментарий на модерацию'),
                _('Новый комментарий от %(author)s (%(email)s) к элементу: %(title)s') % {
                    'author': comment.author_name,
                    'email': comment.author_email or _('без email'),
                    'title': item.title,
                },
                settings.DEFAULT_FROM_EMAIL,
                [settings.MODERATOR_EMAIL],
                reply_to=[comment.author_email] if comment.author_email else None,
            )
            email_msg.attach_alternative(html_message, 'text/html')
            email_msg.send(fail_silently=True)
            comment_form = CommentForm(language=language)
            return redirect(f'{request.path}?submitted=1')
    else:
        comment_form = CommentForm(language=language)
    home_path = reverse('en:item_list' if english else 'item_list')
    site_url = request.build_absolute_uri(home_path)
    if english:
        canonical = item.canonical_en
        seo_title = item.seo_title_en
        seo_description = item.seo_description_en
        seo_keywords = item.seo_keywords_en
        og_title = item.og_title_en or item.title_en
        og_description = item.og_description_en or item.description_en
    else:
        canonical = item.canonical_url
        seo_title = item.seo_title
        seo_description = item.seo_description
        seo_keywords = item.seo_keywords
        og_title = item.og_title or item.title
        og_description = item.og_description or item.description
    page_url = canonical or request.build_absolute_uri(request.path)
    og_image = request.build_absolute_uri(item.og_image.url) if item.og_image else (request.build_absolute_uri(item.cover.url) if item.cover else '')
    og_image_alt = og_title if item.og_image else item.display_cover_alt
    article_data = {
        '@type': 'Article',
        'headline': seo_title or item.display_title,
        'description': seo_description or item.display_description,
        'datePublished': item.created_at.isoformat(),
        'inLanguage': language,
        'mainEntityOfPage': {
            '@type': 'WebPage',
            '@id': page_url,
        },
        'author': {
            '@type': 'Person',
            'name': 'LeonidMew',
            'url': site_url,
        },
        'publisher': {
            '@type': 'Organization',
            'name': 'LeonidMew',
            'logo': {
                '@type': 'ImageObject',
                'url': request.build_absolute_uri(static('aboard/i/favicon.png')),
            },
        },
    }
    if og_image:
        article_data['image'] = [og_image]
    if seo_keywords:
        article_data['keywords'] = seo_keywords

    structured_data = {
        '@context': 'https://schema.org',
        '@graph': [
            article_data,
            {
                '@type': 'BreadcrumbList',
                'itemListElement': [
                    {
                        '@type': 'ListItem',
                        'position': 1,
                        'name': _('Главная'),
                        'item': site_url,
                    },
                    {
                        '@type': 'ListItem',
                        'position': 2,
                        'name': item.display_title,
                        'item': page_url,
                    },
                ],
            },
        ],
    }
    context = {
        'item': item,
        'comments': comments,
        'comment_form': comment_form,
        'page': {'title': item.display_title},
        'seo': {
            'title': seo_title,
            'description': seo_description or item.display_description,
            'keywords': seo_keywords,
            'robots': item.robots,
            'canonical_url': page_url,
            'hreflang': hreflang_links(request, item.get_absolute_url(), item.get_absolute_url_en() if has_english else None),
            'og_title': og_title,
            'og_description': og_description,
            'og_image': og_image,
            'og_image_alt': og_image_alt,
            'og_type': 'article',
            'og_locale': 'en_US' if english else 'ru_RU',
            'og_locale_alternate': ('ru_RU' if english else 'en_US') if has_english else '',
            'og_published_time': item.created_at.isoformat(),
            'twitter_card': 'summary_large_image' if og_image else 'summary',
            'structured_data': structured_data,
        },
    }
    return render(request, 'aboard/item_detail.html', context)


@check_admin_access
def comment_moderation(request):
    pending_comments = Comment.objects.filter(is_approved=False).order_by('-created_at')
    if request.method == 'POST':
        comment_id = request.POST.get('comment_id')
        action = request.POST.get('action')
        comment = get_object_or_404(Comment, pk=comment_id)
        if action == 'approve':
            comment.is_approved = True
            comment.save()
            if comment.author_email:
                site_url = request.build_absolute_uri('/')[:-1]
                item_url = request.build_absolute_uri(comment.item.get_absolute_url())
                html_message = render_to_string('aboard/emails/comment_approved.html', {
                    'comment': comment,
                    'item_url': item_url,
                    'site_url': site_url,
                })
                send_mail(
                    _('Ваш комментарий одобрен'),
                    _('Здравствуйте, %(author)s! Ваш комментарий к элементу «%(title)s» прошел модерацию.') % {
                        'author': comment.author_name,
                        'title': comment.item.title,
                    },
                    settings.DEFAULT_FROM_EMAIL,
                    [comment.author_email],
                    fail_silently=True,
                    html_message=html_message,
                )
            messages.success(request, _('Комментарий одобрен.'))
        elif action == 'delete':
            comment.delete()
            messages.success(request, _('Комментарий удалён.'))
        return redirect('en:comment_moderation' if request.site_language == 'en' else 'comment_moderation')
    for comment in pending_comments:
        language = 'en' if request.site_language == 'en' and comment.item.is_published_en else 'ru'
        localize_item(comment.item, language)
    context = {'pending_comments': pending_comments}
    return render(request, 'aboard/comment_moderation.html', context)


def feedback(request):
    language = request.site_language
    if request.method == 'POST':
        form = FeedbackForm(request.POST, language=language)
        if form.is_valid():
            name = form.cleaned_data['name']
            email = form.cleaned_data['email']
            message = form.cleaned_data['message']
            site_url = request.build_absolute_uri('/')[:-1]
            html_message = render_to_string('aboard/emails/feedback.html', {
                'name': name,
                'email': email,
                'message': message,
                'site_url': site_url,
            })
            email_msg = EmailMultiAlternatives(
                _('Новое сообщение обратной связи'),
                _('От: %(name)s (%(email)s)\n\n%(message)s') % {'name': name, 'email': email, 'message': message},
                settings.DEFAULT_FROM_EMAIL,
                [settings.MODERATOR_EMAIL],
                reply_to=[email],
            )
            email_msg.attach_alternative(html_message, 'text/html')
            try:
                email_msg.send(fail_silently=False)
            except Exception:
                logger.exception('Не удалось отправить письмо обратной связи')
                context = {
                    'form': form,
                    'form_title': _('Обратная связь'),
                    'page_title': _('Обратная связь'),
                    'mail_error': True,
                    'moderator_email': settings.MODERATOR_EMAIL,
                }
                return render(request, 'aboard/feedback.html', context)
            return redirect(f'{request.path}?submitted=1')
    else:
        form = FeedbackForm(language=language)
    context = {
        'form': form,
        'form_title': _('Обратная связь'),
        'page_title': _('Обратная связь'),
    }
    return render(request, 'aboard/feedback.html', context)
