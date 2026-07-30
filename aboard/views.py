from django.shortcuts import render, get_object_or_404, redirect
from django.core.mail import send_mail
from django.conf import settings
from django.contrib import messages
from account.views import check_admin_access
from .models import Item, Comment
from .forms import ItemForm, CommentForm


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


def item_detail(request, pk):
    item = get_object_or_404(Item, pk=pk)
    comments = item.comments.filter(is_approved=True)
    if request.method == 'POST':
        comment_form = CommentForm(request.POST)
        if comment_form.is_valid():
            comment = comment_form.save(commit=False)
            comment.item = item
            comment.save()
            send_mail(
                'Новый комментарий на модерацию',
                f'Новый комментарий от {comment.author_name} ({comment.author_email})\n'
                f'К элементу: {item.title}\n\n'
                f'Текст: {comment.text}\n\n'
                f'Ссылка на модерацию: {request.build_absolute_uri("/aboard/moderation/")}',
                settings.DEFAULT_FROM_EMAIL,
                [settings.MODERATOR_EMAIL],
                fail_silently=True,
            )
            messages.success(request, 'Комментарий отправлен на модерацию.')
            return redirect('item_detail', pk=pk)
    else:
        comment_form = CommentForm()
    context = {'item': item, 'comments': comments, 'comment_form': comment_form}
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
            send_mail(
                'Ваш комментарий одобрен',
                f'Здравствуйте, {comment.author_name}!\n\n'
                f'Ваш комментарий к элементу «{comment.item.title}» прошел модерацию и опубликован.\n\n'
                f'Текст комментария: {comment.text}',
                settings.DEFAULT_FROM_EMAIL,
                [comment.author_email],
                fail_silently=True,
            )
            messages.success(request, 'Комментарий одобрен.')
        elif action == 'delete':
            comment.delete()
            messages.success(request, 'Комментарий удалён.')
        return redirect('comment_moderation')
    context = {'pending_comments': pending_comments}
    return render(request, 'aboard/comment_moderation.html', context)
