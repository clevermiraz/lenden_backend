from django.contrib import admin
from .models import Shop


@admin.register(Shop)
class ShopAdmin(admin.ModelAdmin):
    list_display = ['name', 'owner', 'shop_type', 'created_at']
    list_filter = ['shop_type', 'created_at']
    search_fields = ['name', 'owner__phone_number']
