from django.urls import path
from .views import profile_view, survey_view, book_create_view, book_review_create_view, book_table_view, book_update_view, book_delete_view

urlpatterns = [
    path('profile/', profile_view, name='profile'),
    path('survey/', survey_view, name='survey'),
    path('books/add/', book_create_view, name='book_create'),
    path('books/<int:pk>/edit/', book_update_view, name='book_edit'),
    path('books/<int:pk>/delete/', book_delete_view, name='book_delete'),
    path('reviews/add/', book_review_create_view, name='book_review_create'),
    path('books/', book_table_view, name='book_table'),
]
