from django.shortcuts import render, get_object_or_404, redirect
from django.http import HttpResponse, Http404
from django.core.mail import send_mail, EmailMultiAlternatives
from django.template.loader import render_to_string
from django.conf import settings
from django.contrib import messages
from django.templatetags.static import static
from django.utils import timezone
from django.views.decorators.http import require_POST
import logging
from account.models import MCPAPIKey
from account.views import check_admin_access
from .models import Item, Comment, HomePageSEO, MCPUploadTicket, build_unique_humanurl
from .forms import ItemForm, CommentForm, FeedbackForm, HomePageSEOForm, MCPImageUploadForm
from mcp_server.images import ImageUploadError, upload_ticket_image

logger = logging.getLogger(__name__)


def homepage_seo_context(request, seo_settings):
    if seo_settings is None:
        return {}

    site_url = request.build_absolute_uri('/')
    title = seo_settings.seo_title or 'LeonidMew'
    description = seo_settings.seo_description
    og_image = request.build_absolute_uri(seo_settings.og_image.url) if seo_settings.og_image else ''
    page_url = seo_settings.canonical_url or request.build_absolute_uri(request.path)
    structured_data = {
        '@context': 'https://schema.org',
        '@type': 'CollectionPage',
        'name': title,
        'url': page_url,
        'inLanguage': 'ru-RU',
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
        'title': seo_settings.seo_title,
        'description': description,
        'keywords': seo_settings.seo_keywords,
        'robots': seo_settings.robots,
        'canonical_url': seo_settings.canonical_url,
        'og_title': seo_settings.og_title or title,
        'og_description': seo_settings.og_description or description,
        'og_image': og_image,
        'og_image_alt': seo_settings.og_title or title,
        'og_type': 'website',
        'twitter_card': 'summary_large_image' if og_image else 'summary',
        'structured_data': structured_data,
    }


def item_list(request):
    items = Item.objects.all()
    if not request.user.is_authenticated:
        items = items.filter(is_deleted=False)
    seo_settings = HomePageSEO.objects.first()
    context = {'items': items, 'seo': homepage_seo_context(request, seo_settings)}
    return render(request, 'aboard/item_list.html', context)


@check_admin_access
def mcp_api_key_manage(request):
    raw_key = None
    if request.method == 'POST':
        raw_key, api_key = MCPAPIKey.issue_for_user(request.user)
        messages.success(request, 'Новый MCP-ключ создан. Прежний ключ больше не действует.')
    else:
        api_key = MCPAPIKey.objects.filter(user=request.user).first()
    return render(request, 'aboard/mcp_api_key.html', {
        'api_key': api_key,
        'raw_key': raw_key,
        'page': {'title': 'Ключ MCP API'},
    })


@check_admin_access
def mcp_image_upload(request, ticket_id):
    ticket = get_object_or_404(MCPUploadTicket, pk=ticket_id, user=request.user)
    image = getattr(ticket, 'image', None)
    if ticket.used_at is not None:
        return render(request, 'aboard/mcp_image_upload.html', {
            'ticket': ticket,
            'image': image,
            'page': {'title': 'Изображение загружено'},
        }, status=200 if request.method == 'GET' else 409)
    if ticket.is_expired:
        return render(request, 'aboard/mcp_image_upload.html', {
            'ticket': ticket,
            'page': {'title': 'Тикет истёк'},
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
                messages.success(request, 'Изображение подготовлено для веба и сохранено. Тикет использован.')
                return redirect('mcp_image_upload', ticket_id=ticket.pk)
    else:
        form = MCPImageUploadForm()
    return render(request, 'aboard/mcp_image_upload.html', {
        'ticket': ticket,
        'form': form,
        'page': {'title': 'Загрузка изображения MCP'},
    })


@check_admin_access
def homepage_seo_edit(request):
    seo_settings = HomePageSEO.objects.first()
    if request.method == 'POST':
        form = HomePageSEOForm(request.POST, request.FILES, instance=seo_settings)
        if form.is_valid():
            form.save()
            messages.success(request, 'SEO главной страницы сохранено.')
            return redirect('item_list')
    else:
        form = HomePageSEOForm(instance=seo_settings)
    context = {
        'form': form,
        'form_title': 'SEO главной страницы',
        'page': {'title': 'SEO главной страницы'},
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
            return redirect('item_list')
    else:
        form = ItemForm()
    context = {'form': form, 'form_title': 'Добавить элемент', 'page_title': 'Добавить элемент'}
    return render(request, 'aboard/item_form.html', context)


@check_admin_access
def item_edit(request, pk):
    item = get_object_or_404(Item, pk=pk)
    original_humanurl = item.humanurl
    original_title = item.title
    if request.method == 'POST':
        form = ItemForm(request.POST, request.FILES, instance=item)
        if form.is_valid():
            item = form.save(commit=False)
            if not original_humanurl and not item.humanurl:
                item.humanurl = build_unique_humanurl(original_title, exclude_pk=item.pk)
            md_file = form.cleaned_data.get('md_file')
            if md_file:
                item.text = md_file.read().decode('utf-8')
            item.save()
            return redirect('item_list')
    else:
        form = ItemForm(instance=item)
    context = {'form': form, 'form_title': f'Редактирование: {item.title}', 'page_title': 'Редактирование'}
    return render(request, 'aboard/item_form.html', context)


@check_admin_access
def item_delete(request, pk):
    item = get_object_or_404(Item, pk=pk)
    if request.method == 'POST':
        if not item.is_deleted:
            item.is_deleted = True
            item.deleted_at = timezone.now()
            item.save(update_fields=['is_deleted', 'deleted_at'])
        messages.success(request, f'Материал «{item.title}» помечен как удалённый.')
        return redirect('item_list')
    context = {
        'item': item,
        'page': {'title': f'Удаление: {item.title}'},
    }
    return render(request, 'aboard/item_confirm_delete.html', context)


@check_admin_access
@require_POST
def item_restore(request, pk):
    item = get_object_or_404(Item, pk=pk)
    if item.is_deleted:
        item.is_deleted = False
        item.deleted_at = None
        item.save(update_fields=['is_deleted', 'deleted_at'])
    messages.success(request, f'Материал «{item.title}» восстановлен.')
    return redirect('item_list')


@check_admin_access
def item_download_text(request, pk):
    item = get_object_or_404(Item, pk=pk)
    filename = f"{item.pk}_{item.title}.md"
    response = HttpResponse(item.text, content_type='text/markdown')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response


def item_detail_legacy(request, pk):
    item = get_object_or_404(Item, pk=pk)
    if item.is_deleted and not request.user.is_authenticated:
        raise Http404('Материал удалён.')
    return redirect(item, permanent=True)


def item_detail(request, humanurl):
    item = Item.objects.filter(humanurl=humanurl).first()
    if item is None:
        item = next(
            (candidate for candidate in Item.objects.filter(humanurl__isnull=True) if candidate.url_slug == humanurl),
            None,
        )
    if item is None:
        raise Http404('Материал не найден.')
    if item.is_deleted and not request.user.is_authenticated:
        raise Http404('Материал удалён.')
    comments = item.comments.filter(is_approved=True)
    if request.method == 'POST':
        comment_form = CommentForm(request.POST)
        if comment_form.is_valid():
            comment = comment_form.save(commit=False)
            comment.item = item
            if not comment.author_name:
                comment.author_name = 'Аноним'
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
                'Новый комментарий на модерацию',
                f'Новый комментарий от {comment.author_name} ({comment.author_email or "без email"}) к элементу: {item.title}',
                settings.DEFAULT_FROM_EMAIL,
                [settings.MODERATOR_EMAIL],
                reply_to=[comment.author_email] if comment.author_email else None,
            )
            email_msg.attach_alternative(html_message, 'text/html')
            email_msg.send(fail_silently=True)
            comment_form = CommentForm()
            return redirect(f'{request.path}?submitted=1')
    else:
        comment_form = CommentForm()
    site_url = request.build_absolute_uri('/')
    page_url = item.canonical_url or request.build_absolute_uri(request.path)
    og_image = request.build_absolute_uri(item.og_image.url) if item.og_image else (request.build_absolute_uri(item.cover.url) if item.cover else '')
    og_title = item.og_title or item.title
    og_description = item.og_description or item.description
    article_data = {
        '@type': 'Article',
        'headline': item.seo_title or item.title,
        'description': item.seo_description or item.description,
        'datePublished': item.created_at.isoformat(),
        'inLanguage': 'ru-RU',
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
    if item.seo_keywords:
        article_data['keywords'] = item.seo_keywords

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
                        'name': 'Главная',
                        'item': site_url,
                    },
                    {
                        '@type': 'ListItem',
                        'position': 2,
                        'name': item.title,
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
        'page': {'title': item.title},
        'seo': {
            'title': item.seo_title,
            'description': item.seo_description,
            'keywords': item.seo_keywords,
            'robots': item.robots,
            'canonical_url': item.canonical_url,
            'og_title': og_title,
            'og_description': og_description,
            'og_image': og_image,
            'og_image_alt': og_title,
            'og_type': 'article',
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
                    'Ваш комментарий одобрен',
                    f'Здравствуйте, {comment.author_name}! Ваш комментарий к элементу «{comment.item.title}» прошел модерацию.',
                    settings.DEFAULT_FROM_EMAIL,
                    [comment.author_email],
                    fail_silently=True,
                    html_message=html_message,
                )
            messages.success(request, 'Комментарий одобрен.')
        elif action == 'delete':
            comment.delete()
            messages.success(request, 'Комментарий удалён.')
        return redirect('comment_moderation')
    context = {'pending_comments': pending_comments}
    return render(request, 'aboard/comment_moderation.html', context)


def feedback(request):
    if request.method == 'POST':
        form = FeedbackForm(request.POST)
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
                'Новое сообщение обратной связи',
                f'От: {name} ({email})\n\n{message}',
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
                    'form_title': 'Обратная связь',
                    'page_title': 'Обратная связь',
                    'mail_error': True,
                    'moderator_email': settings.MODERATOR_EMAIL,
                }
                return render(request, 'aboard/feedback.html', context)
            return redirect(f'{request.path}?submitted=1')
    else:
        form = FeedbackForm()
    context = {'form': form, 'form_title': 'Обратная связь', 'page_title': 'Обратная связь'}
    return render(request, 'aboard/feedback.html', context)
