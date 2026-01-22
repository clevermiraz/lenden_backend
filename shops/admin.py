from django.contrib import admin
from .models import Shop


@admin.register(Shop)
class ShopAdmin(admin.ModelAdmin):
    list_display = ['name', 'owner', 'phone_number', 'created_at']
    list_filter = ['created_at']
    search_fields = ['name', 'phone_number', 'address', 'owner__username']
