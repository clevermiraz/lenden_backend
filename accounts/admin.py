from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, Customer, Subscription, Notification


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ['phone_number', 'email', 'username', 'is_staff', 'is_active', 'date_joined']
    list_filter = ['is_staff', 'is_superuser', 'is_active']
    search_fields = ['phone_number', 'email', 'username']
    ordering = ['-date_joined']
    
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Phone Number', {'fields': ('phone_number',)}),
    )


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ['name', 'phone_number', 'shop', 'user', 'created_at']
    list_filter = ['shop', 'created_at']
    search_fields = ['name', 'phone_number', 'shop__name']
    raw_id_fields = ['shop', 'user']


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ['user', 'status', 'trial_start_date', 'trial_end_date', 'is_active', 'days_remaining']
    list_filter = ['status', 'trial_start_date']
    search_fields = ['user__phone_number']
    readonly_fields = ['is_active', 'days_remaining']


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ['user', 'title', 'notification_type', 'is_read', 'created_at']
    list_filter = ['notification_type', 'is_read', 'created_at']
    search_fields = ['user__phone_number', 'title', 'message']
    readonly_fields = ['created_at']
