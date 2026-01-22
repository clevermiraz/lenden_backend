from rest_framework import serializers
from django.contrib.auth.models import User
from accounts.models import Notification, Customer, Subscription, ShopOwner, CustomerUser


class UserSerializer(serializers.ModelSerializer):
    """User serializer"""
    phone = serializers.SerializerMethodField()
    userType = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = ['id', 'phone', 'email', 'first_name', 'last_name', 'userType', 'date_joined']
        read_only_fields = ['id', 'date_joined']
    
    def get_phone(self, obj):
        """Get phone number from profile model"""
        if hasattr(obj, 'shop_owner') and obj.shop_owner.phone_number:
            return obj.shop_owner.phone_number
        elif hasattr(obj, 'customer_user') and obj.customer_user.phone_number:
            return obj.customer_user.phone_number
        # Fallback to username (which should be phone_number)
        return obj.username
    
    def get_userType(self, obj):
        """Get user type from profile model"""
        if hasattr(obj, 'shop_owner'):
            return 'shop_owner'
        elif hasattr(obj, 'customer_user'):
            return 'customer'
        return None


class UserRegistrationSerializer(serializers.ModelSerializer):
    """Serializer for user registration - mainly for response representation"""
    phone = serializers.CharField(source='phone_number', read_only=True)
    
    class Meta:
        model = User
        fields = ['id', 'phone', 'email', 'first_name', 'last_name', 'date_joined']
        read_only_fields = ['id', 'date_joined']


class UserLoginSerializer(serializers.Serializer):
    """Serializer for user login - mainly for response representation"""
    pass  # Validation handled in view


class NotificationSerializer(serializers.ModelSerializer):
    """Notification serializer"""
    class Meta:
        model = Notification
        fields = ['id', 'notification_type', 'title', 'message', 'is_read', 'created_at']
        read_only_fields = ['id', 'created_at']


class CustomerSerializer(serializers.ModelSerializer):
    """Customer serializer"""
    shop_name = serializers.CharField(source='shop.name', read_only=True)
    phone = serializers.CharField(source='phone_number', read_only=True)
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
    """Serializer for creating customer - mainly for response representation"""
    phone = serializers.CharField(source='phone_number', read_only=True)
    
    class Meta:
        model = Customer
        fields = ['id', 'phone', 'phone_number', 'name', 'created_at', 'updated_at']
        read_only_fields = ['id', 'phone_number', 'created_at', 'updated_at']


class SubscriptionSerializer(serializers.ModelSerializer):
    """Subscription serializer"""
    is_active = serializers.BooleanField(read_only=True)
    days_remaining = serializers.IntegerField(read_only=True)
    
    class Meta:
        model = Subscription
        fields = [
            'id', 'status', 'trial_start_date', 'trial_end_date',
            'subscription_start_date', 'subscription_end_date',
            'is_active', 'days_remaining', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'trial_start_date', 'trial_end_date',
            'subscription_start_date', 'subscription_end_date',
            'created_at', 'updated_at'
        ]
