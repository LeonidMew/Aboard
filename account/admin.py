from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .forms import ThrottledAdminAuthenticationForm
from .models import CustomUser

class CustomUserAdmin(UserAdmin):
    model = CustomUser
    # Add the fields you want to see in the admin list view
    list_display = ('email', 'first_name', 'last_name', 'is_staff', 'is_active', 'date_joined')
    # Add filters to the sidebar
    list_filter = ('is_staff', 'is_active', 'email_confirmed')
    # Add search functionality
    search_fields = ('email', 'first_name', 'last_name')
    # Default ordering
    ordering = ('email',)

    # Define custom fieldsets to avoid the 'username' field error
    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        ('Personal info', {'fields': ('first_name', 'last_name')}),
        ('Permissions', {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Important dates', {'fields': ('last_login', 'date_joined')}),
        ('Email Confirmation', {'fields': ('email_confirmed',)}),
    )
    # Define custom add_fieldsets for the user creation page
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'password', 'password2'),
        }),
    )


# Register the CustomUser model with the custom admin class
admin.site.register(CustomUser, CustomUserAdmin)
admin.site.login_form = ThrottledAdminAuthenticationForm
