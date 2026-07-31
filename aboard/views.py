from django.shortcuts import render, get_object_or_404, redirect
from django.http import HttpResponse
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.conf import settings
from django.contrib import messages
from account.views import check_admin_access
from .models import Item, Comment
from .forms import ItemForm, CommentForm, FeedbackForm


def item_list(request):
    items = Item.objects.all()
    context = {'items': items}
    return render(request, 'aboard/item_list.html', context)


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
    if request.method == 'POST':
        form = ItemForm(request.POST, request.FILES, instance=item)
        if form.is_valid():
            item = form.save(commit=False)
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
def item_download_text(request, pk):
    item = get_object_or_404(Item, pk=pk)
    filename = f"{item.pk}_{item.title}.md"
    response = HttpResponse(item.text, content_type='text/markdown')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response


def item_detail(request, pk):
    item = get_object_or_404(Item, pk=pk)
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
            item_url = request.build_absolute_uri(f'/aboard/{item.pk}/')
            html_message = render_to_string('aboard/emails/comment_new.html', {
                'comment': comment,
                'item': item,
                'item_url': item_url,
                'moderation_url': moderation_url,
                'site_url': site_url,
            })
            send_mail(
                'Новый комментарий на модерацию',
                f'Новый комментарий от {comment.author_name} ({comment.author_email or "без email"}) к элементу: {item.title}',
                settings.DEFAULT_FROM_EMAIL,
                [settings.MODERATOR_EMAIL],
                fail_silently=True,
                html_message=html_message,
            )
            comment_form = CommentForm()
            return redirect(f'{request.path}?submitted=1')
    else:
        comment_form = CommentForm()
    context = {
        'item': item,
        'comments': comments,
        'comment_form': comment_form,
        'page': {'title': item.title},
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
                item_url = request.build_absolute_uri(f'/aboard/{comment.item.pk}/')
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
            send_mail(
                'Новое сообщение обратной связи',
                f'От: {name} ({email})\n\n{message}',
                settings.DEFAULT_FROM_EMAIL,
                [settings.MODERATOR_EMAIL],
                fail_silently=True,
                html_message=html_message,
            )
            return redirect(f'{request.path}?submitted=1')
    else:
        form = FeedbackForm()
    context = {'form': form, 'form_title': 'Обратная связь', 'page_title': 'Обратная связь'}
    return render(request, 'aboard/feedback.html', context)
