from django.shortcuts import render, redirect, get_object_or_404
from django.db.models import Q
from .forms import ProfileForm, SurveyForm, BookForm, BookReviewForm
from .models import Book
from account.views import check_access

def survey_view(request):
    if request.method == 'POST':
        form = SurveyForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('survey')
    else:
        form = SurveyForm()
    context = {'form': form, 'form_title': 'Опрос'}
    return render(request, 'formapp/form_generic.html', context)

@check_access
def profile_view(request):
    form = ProfileForm()
    context = {'form': form, 'form_title': 'Профиль'}
    return render(request, 'formapp/profile.html', context)

@check_access
def book_create_view(request):
    if request.method == 'POST':
        form = BookForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('book_table')
    else:
        form = BookForm()
    context = {'form': form, 'form_title': 'Добавить книгу','page_icon':'fa-solid fa-square-plus'}
    return render(request, 'formapp/form_generic.html', context)

@check_access
def book_review_create_view(request):
    if request.method == 'POST':
        form = BookReviewForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('book_review_create')
    else:
        form = BookReviewForm()
    context = {'form': form, 'form_title': 'Добавить отзыв'}
    return render(request, 'formapp/form_generic.html', context)

@check_access
def book_update_view(request, pk):
    book_instance = get_object_or_404(Book, pk=pk)
    if request.method == 'POST':
        form = BookForm(request.POST, instance=book_instance)
        if form.is_valid():
            form.save()
            return redirect('book_table')
    else:
        form = BookForm(instance=book_instance)
    context = {
        'form': form,
        'form_title': f'Редактирование: {book_instance.name}'
    }
    return render(request, 'formapp/form_generic.html', context)

@check_access
def book_delete_view(request, pk):
    book = get_object_or_404(Book, pk=pk)
    book.delete()
    return redirect('book_table')


@check_access
def book_table_view(request):
    model = Book
    table_fields = ['name', 'description']
    search_fields = ['id', 'name', 'description']
    table_icons = {'name':'fa-solid fa-book', 'description':'fa-solid fa-message'}
    table_actions = [
        {
            'icon': 'fa-solid fa-trash',
            'title': 'Удалить',
            'confirm': True,
            'message': 'Вы уверены?',
            'url_name': 'book_delete'
        },
        {
            'icon': 'fa-solid fa-pen-to-square',
            'url_name': 'book_edit'
        }
    ]

    queryset = model.objects.all()
    search_query = request.GET.get('q', '')
    sort_by = request.GET.get('sort', 'id')
    sort_dir = request.GET.get('dir', 'asc')

    if search_query:
        q_objects = Q()
        for field in search_fields:
            q_objects |= Q(**{f'{field}__icontains': search_query})
        queryset = queryset.filter(q_objects)

    if sort_dir == 'desc':
        sort_by = f'-{sort_by}'
    queryset = queryset.order_by(sort_by)

    context = {
        'queryset': queryset,
        'model_fields': [model._meta.get_field(name) for name in table_fields],
        'table_icons': table_icons,
        'table_actions': table_actions,
        'search_query': search_query,
        'sort_by': request.GET.get('sort', 'id'),
        'sort_dir': sort_dir,
        'page_title': 'Список книг',
        'page_icon':'fa-solid fa-list',
        'add_url_name': 'book_create',
        'edit_url_name': 'book_edit',
    }
    return render(request, 'formapp/table_generic.html', context)
