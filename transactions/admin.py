from django.contrib import admin
from .models import CreditEntry, PaymentEntry


@admin.register(CreditEntry)
class CreditEntryAdmin(admin.ModelAdmin):
    list_display = ['customer', 'amount', 'date', 'status', 'created_at']
    list_filter = ['status', 'date', 'created_at']
    search_fields = ['customer__name', 'customer__phone_number', 'description']
    readonly_fields = ['created_at', 'updated_at', 'confirmed_at']


@admin.register(PaymentEntry)
class PaymentEntryAdmin(admin.ModelAdmin):
    list_display = ['customer', 'amount', 'payment_method', 'date', 'status', 'created_at']
    list_filter = ['status', 'payment_method', 'date', 'created_at']
    search_fields = ['customer__name', 'customer__phone_number']
    readonly_fields = ['created_at', 'updated_at', 'confirmed_at']
