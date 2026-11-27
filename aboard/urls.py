from django.urls import path, re_path
from .views import (
    item_list, item_create, item_edit, item_delete, item_restore, item_detail, item_detail_legacy,
    item_download_text, item_download_cover,
    comment_moderation, feedback, homepage_seo_edit, mcp_api_key_manage, mcp_image_upload, scale_images,
)

urlpatterns = [
    path('', item_list, name='item_list'),
    path('add/', item_create, name='item_create'),
    path('seo/edit/', homepage_seo_edit, name='homepage_seo_edit'),
    path('scale-images/', scale_images, name='scale_images'),
    path('mcp-key/', mcp_api_key_manage, name='mcp_api_key_manage'),
    path('mcp-image/<uuid:ticket_id>/', mcp_image_upload, name='mcp_image_upload'),
    path('moderation/', comment_moderation, name='comment_moderation'),
    path('feedback/', feedback, name='feedback'),
    path('<int:pk>/edit/', item_edit, name='item_edit'),
    path('<int:pk>/delete/', item_delete, name='item_delete'),
    path('<int:pk>/restore/', item_restore, name='item_restore'),
    path('<int:pk>/download/', item_download_text, name='item_download_text'),
    path('<int:pk>/download/en/', item_download_text, {'language': 'en'}, name='item_download_text_en'),
    path('<int:pk>/download/cover/', item_download_cover, name='item_download_cover'),
    path('<int:pk>/', item_detail_legacy, name='item_detail_legacy'),
    re_path(r'^(?!aboard/$)(?P<humanurl>[-a-zA-Z0-9_]+)/$', item_detail, name='item_detail'),
]
