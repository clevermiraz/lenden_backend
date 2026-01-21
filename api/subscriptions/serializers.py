from rest_framework import serializers
from accounts.models import Subscription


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
