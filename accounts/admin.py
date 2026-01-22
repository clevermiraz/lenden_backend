from django.contrib import admin
from django.contrib.auth.models import User
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import Customer, Subscription, Notification, ShopOwner, CustomerUser


# Unregister default User admin and register custom one
admin.site.unregister(User)

@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ['username', 'email', 'first_name', 'last_name', 'is_staff', 'is_active', 'date_joined', 'get_user_type']
    list_filter = ['is_staff', 'is_superuser', 'is_active', 'date_joined']
    search_fields = ['username', 'email', 'first_name', 'last_name']
    ordering = ['-date_joined']
    
    def get_user_type(self, obj):
        """Get user type from profile models"""
        if hasattr(obj, 'shop_owner'):
            return 'Shop Owner'
        elif hasattr(obj, 'customer_user'):
            return 'Customer'
        return '-'
    get_user_type.short_description = 'User Type'


@admin.register(ShopOwner)
class ShopOwnerAdmin(admin.ModelAdmin):
    list_display = ['user', 'phone_number', 'created_at']
    list_filter = ['created_at']
    search_fields = ['user__username', 'user__email', 'phone_number']
    raw_id_fields = ['user']


@admin.register(CustomerUser)
class CustomerUserAdmin(admin.ModelAdmin):
    list_display = ['user', 'phone_number', 'created_at']
    list_filter = ['created_at']
    search_fields = ['user__username', 'user__email', 'phone_number']
    raw_id_fields = ['user']


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ['name', 'phone_number', 'shop', 'customer_user', 'created_at']
    list_filter = ['shop', 'created_at']
    search_fields = ['name', 'phone_number', 'shop__name']
    raw_id_fields = ['shop', 'customer_user']


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ['user', 'status', 'trial_start_date', 'trial_end_date', 'is_active', 'days_remaining']
    list_filter = ['status', 'trial_start_date']
    search_fields = ['user__username', 'user__email']
    readonly_fields = ['is_active', 'days_remaining']
    raw_id_fields = ['user']


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ['user', 'title', 'notification_type', 'is_read', 'created_at']
    list_filter = ['notification_type', 'is_read', 'created_at']
    search_fields = ['user__username', 'user__email', 'title', 'message']
    readonly_fields = ['created_at']
    raw_id_fields = ['user']
