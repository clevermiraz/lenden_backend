from rest_framework import serializers
from accounts.models import Customer


class CustomerSerializer(serializers.ModelSerializer):
    """Customer serializer"""
    shop_name = serializers.CharField(source='shop.name', read_only=True)
    phone = serializers.CharField(source='phone_number')
    balance = serializers.SerializerMethodField()
    
    class Meta:
        model = Customer
        fields = ['id', 'shop', 'shop_name', 'phone', 'phone_number', 'name', 'balance', 'created_at', 'updated_at']
        read_only_fields = ['id', 'shop', 'shop_name', 'phone_number', 'created_at', 'updated_at']
    
    def get_balance(self, obj):
        # Calculate balance from confirmed transactions
        from transactions.models import CreditEntry, PaymentEntry
        from django.db.models import Sum
        
        credits = CreditEntry.objects.filter(customer=obj, status='confirmed').aggregate(Sum('amount'))['amount__sum'] or 0
        payments = PaymentEntry.objects.filter(customer=obj, status='confirmed').aggregate(Sum('amount'))['amount__sum'] or 0
        return float(credits - payments)


class CustomerCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating customer"""
    class Meta:
        model = Customer
        fields = ['phone_number', 'name']
    
    def validate_phone_number(self, value):
        # Basic phone number validation
        if not value or len(value) < 10:
            raise serializers.ValidationError('Invalid phone number.')
        return value
