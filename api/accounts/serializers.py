from rest_framework import serializers
from accounts.models import User, Notification, Customer, Subscription


class UserSerializer(serializers.ModelSerializer):
    """User serializer"""
    phone = serializers.CharField(source='phone_number')
    
    class Meta:
        model = User
        fields = ['id', 'phone', 'email', 'first_name', 'last_name', 'date_joined']
        read_only_fields = ['id', 'date_joined']


class UserRegistrationSerializer(serializers.ModelSerializer):
    """Serializer for user registration"""
    password = serializers.CharField(write_only=True, min_length=6)
    phone = serializers.CharField(source='phone_number', write_only=True)
    
    class Meta:
        model = User
        fields = ['phone', 'password', 'first_name', 'last_name']
    
    def create(self, validated_data):
        password = validated_data.pop('password')
        phone_number = validated_data.pop('phone_number')
        user = User.objects.create_user(phone_number=phone_number, password=password, **validated_data)
        return user


class UserLoginSerializer(serializers.Serializer):
    """Serializer for user login"""
    phone = serializers.CharField()
    password = serializers.CharField(write_only=True)
    
    def validate(self, attrs):
        phone_number = attrs.get('phone')
        password = attrs.get('password')
        
        if phone_number and password:
            from django.contrib.auth import authenticate
            user = authenticate(username=phone_number, password=password)
            if not user:
                raise serializers.ValidationError('Invalid phone number or password.')
            if not user.is_active:
                raise serializers.ValidationError('User account is disabled.')
            attrs['user'] = user
        else:
            raise serializers.ValidationError('Must include phone and password.')
        
        return attrs


class NotificationSerializer(serializers.ModelSerializer):
    """Notification serializer"""
    class Meta:
        model = Notification
        fields = ['id', 'notification_type', 'title', 'message', 'is_read', 'created_at']
        read_only_fields = ['id', 'created_at']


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
