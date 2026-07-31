from django.urls import path
from .views import item_list, item_create, item_edit, item_detail, item_download_text, comment_moderation, feedback

urlpatterns = [
    path('', item_list, name='item_list'),
    path('add/', item_create, name='item_create'),
    path('moderation/', comment_moderation, name='comment_moderation'),
    path('feedback/', feedback, name='feedback'),
    path('<int:pk>/edit/', item_edit, name='item_edit'),
    path('<int:pk>/download/', item_download_text, name='item_download_text'),
    path('<int:pk>/', item_detail, name='item_detail'),
]
