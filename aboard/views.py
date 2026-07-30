from django.shortcuts import render, get_object_or_404
from account.views import check_admin_access
from .models import Item
from .forms import ItemForm


def item_list(request):
    items = Item.objects.all()
    context = {'items': items}
    return render(request, 'aboard/item_list.html', context)


@check_admin_access
def item_create(request):
    if request.method == 'POST':
        form = ItemForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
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
            form.save()
            return redirect('item_list')
    else:
        form = ItemForm(instance=item)
    context = {'form': form, 'form_title': f'Редактирование: {item.title}', 'page_title': 'Редактирование'}
    return render(request, 'aboard/item_form.html', context)


def item_detail(request, pk):
    item = get_object_or_404(Item, pk=pk)
    context = {'item': item}
    return render(request, 'aboard/item_detail.html', context)
